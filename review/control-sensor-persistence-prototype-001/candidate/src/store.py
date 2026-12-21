"""Stage 1: one authoritative document, strict durable writes, generation lineage.

Isolated non-authoritative prototype.  Standard library only.  No credentials, no network,
no product import.  Every syscall that can fail durably is reachable through an injectable
hook so a test can fail it deterministically.

Durability model, stated so the tests can prove exactly these claims and nothing more:

  * ``os.replace`` is the VISIBILITY boundary.  Once it returns, the new generation is the
    visible current.  A failure at or after that point therefore does NOT leave the previous
    generation installed, and this module never reverts: it raises ``DurabilityUncertain``.
  * ``fsync(file)`` + ``replace`` is sufficient against a *process* crash.
  * ``fsync(dir)`` is additionally required against an *OS crash or power loss*, because a
    rename is a directory-entry change.
  * On darwin ``fsync`` does not promise the device flushed; ``F_FULLFSYNC`` requests that.
    It is ON by default here, and when it is unavailable or errors the write is recorded as
    durability-uncertain rather than silently accepted.
  * Unlike the product's tolerant directory sync, an OSError on the directory sync is NOT
    swallowed.

Corrections in candidate 002 (findings P-06 and P-07):

  * **Persistent recovery gate.**  A ``state.pending`` marker is written and flushed BEFORE
    any generation write and removed only after every write and directory sync succeeded.
    If a write is interrupted anywhere -- including a failure to persist a halt, and
    including the directory sync of the previous generation -- the marker survives, and
    every later ``read()`` fails closed with ``RecoveryRequired`` until a human reconciles
    it explicitly.  A caller-side exception is NOT the gate; the file is.
  * **Durable identity watermark.**  ``identity.json`` records the channel and the highest
    fence/generation ever installed.  Deleting the state documents therefore no longer
    looks like an uninitialised store: it is ``StateLost``, re-initialisation is refused,
    and the only way forward is an explicit, authorised ``reinitialize_after_loss`` that
    continues ABOVE the watermark, so a fence can never be reused (no fence ABA/replay).
  * **A missing previous of an established store no longer validates silently**: current
    generation > 1 with no previous document is ``LineageBroken``.
  * **An unfulfilled safety transition never disarms the gate** (R-03).  When a halt cannot
    be written -- including a failure before the first ``os.replace``, where an ordinary
    write would have left nothing ambiguous -- the surviving state is the permissive one, so
    the gate stays armed across reopen and across a replacement lease.

Physical limit, stated rather than papered over: if the identity watermark itself is lost
along with the state, no file can prove a store ever existed.  That case cannot be detected
from the filesystem, so initialisation of a bare directory is permitted -- and the caller
must treat a bare directory as unverified provenance.  ``reinitialize_after_loss`` exists
precisely so that loss is never cleared silently when any trace does survive.
"""
from __future__ import annotations

import contextlib
import errno
import fcntl
import hashlib
import json
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

SCHEMA_VERSION = "control-channel/1"


class StoreError(Exception):
    """Base: every refusal is typed and nothing is ever silently repaired."""


class Corrupt(StoreError):
    """Unreadable, malformed or version-incompatible.  Never read as empty."""


class LineageBroken(Corrupt):
    """Generation sequence, digest chain or fence ordering is not a legitimate succession."""


class DurabilityUncertain(StoreError):
    """The new generation may be visible but its durability is not established."""


class RecoveryRequired(StoreError):
    """A durable write was interrupted at an ambiguous point.  Fail closed across restarts:
    no read, and therefore no mutation by any owner or any new lease, until a human
    reconciles the pending marker explicitly (P-06)."""


class StateLost(StoreError):
    """The identity watermark proves this store existed, but its state is gone.  This is a
    loss, never a fresh start, and it is never repaired automatically (P-07)."""


class LockTimeout(StoreError):
    pass


class LockUnavailable(StoreError):
    pass


def digest_of(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class Hooks:
    """Injectable syscall surface.  Defaults are the real calls."""

    def __init__(self, *, full_fsync: bool = True) -> None:
        self.full_fsync = full_fsync
        self.before_replace: Callable[[Path], None] | None = None
        self.after_replace: Callable[[Path], None] | None = None
        self.fsync_file: Callable[[int], None] | None = None
        self.fsync_dir: Callable[[Path], None] | None = None
        self.fullfsync: Callable[[int], None] | None = None
        self.before_prev_write: Callable[[Path], None] | None = None
        self.before_pending_clear: Callable[[Path], None] | None = None
        # The recovery gate and the identity watermark are METADATA writes, not generation
        # writes.  They have their own sync hook so that a test counting generation-document
        # syncs keeps counting exactly those, and the gate cannot be disarmed by accident.
        self.fsync_dir_meta: Callable[[Path], None] | None = None

    # -- file -------------------------------------------------------------
    def do_fsync_file(self, fd: int) -> None:
        if self.fsync_file is not None:
            self.fsync_file(fd)
            return
        os.fsync(fd)

    def do_fullfsync(self, fd: int) -> None:
        """F_FULLFSYNC where available.  An absent constant is 'unavailable', not 'fine'."""
        if self.fullfsync is not None:
            self.fullfsync(fd)
            return
        code = getattr(fcntl, "F_FULLFSYNC", None)
        if code is None:
            raise DurabilityUncertain("FULLFSYNC_UNAVAILABLE")
        fcntl.fcntl(fd, code)

    def do_fsync_dir(self, directory: Path) -> None:
        """Strict: an OSError here halts instead of being swallowed."""
        if self.fsync_dir is not None:
            self.fsync_dir(directory)
            return
        self._real_fsync_dir(directory)

    def do_fsync_dir_meta(self, directory: Path) -> None:
        """Directory sync for the recovery gate and the identity watermark."""
        if self.fsync_dir_meta is not None:
            self.fsync_dir_meta(directory)
            return
        self._real_fsync_dir(directory)

    @staticmethod
    def _real_fsync_dir(directory: Path) -> None:
        fd = os.open(str(directory), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


class FileCriticalSection:
    """flock on a sidecar, finite timeout, per-thread re-entrant depth."""

    def __init__(self, path: Path, *, timeout: float = 2.0, poll: float = 0.005,
                 clock: Any | None = None) -> None:
        self.path = Path(str(path) + ".lock")
        self.timeout = timeout
        self.poll = poll
        self._clock = clock or time
        self._depth = threading.local()
        self._guard = threading.RLock()

    @contextlib.contextmanager
    def locked(self):
        depth = getattr(self._depth, "n", 0)
        if depth:                                   # re-entrant: the heartbeat renews
            self._depth.n = depth + 1               # inside a longer operation
            try:
                yield
            finally:
                self._depth.n -= 1
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.path), os.O_CREAT | os.O_RDWR, 0o600)
        deadline = self._clock.time() + self.timeout
        try:
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK):
                        raise LockUnavailable(f"LOCK_UNAVAILABLE:{exc}") from exc
                    if self._clock.time() >= deadline:
                        raise LockTimeout(f"LOCK_TIMEOUT:{self.path}") from exc
                    time.sleep(self.poll)
            self._depth.n = 1
            with self._guard:
                try:
                    yield
                finally:
                    self._depth.n = 0
        finally:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)


def _read_doc(path: Path) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Corrupt(f"UNREADABLE:{path}:{exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise Corrupt(f"UNREADABLE:{path}:{exc}") from exc
    if not isinstance(raw, dict):
        raise Corrupt(f"MALFORMED:{path}:top-level container")
    if raw.get("schema_version") != SCHEMA_VERSION:
        raise Corrupt(f"INCOMPATIBLE:{path}:{raw.get('schema_version')!r}")
    if not isinstance(raw.get("generation"), int):
        raise Corrupt(f"MALFORMED:{path}:generation")
    return raw


def validate_lineage(current: dict[str, Any], previous: dict[str, Any] | None) -> None:
    """A fence CHANGE is the normal sign of a legitimate takeover, so fence difference is
    never the corruption test.  Lineage is.

    Three recognised relations, and everything else is corruption:

      * no previous AND generation 1       -> the first generation; nothing to chain against.
      * no previous AND generation > 1 AND the document carries an explicit
        ``lineage_root`` reconciliation record -> a deliberately reconciled restart after a
        state loss, which continues above the watermark instead of resetting.
      * prev.generation + 1 == current     -> legitimate successor; digest chain and fence
                                              ordering must both hold.
      * prev.generation == current AND the two documents are identical -> the write was
        interrupted BETWEEN the previous-generation write and the current write.  No new
        generation was installed, the current is still authoritative, and this is a
        recognised interrupted state rather than corruption.

    P-07 correction: "no previous" is only legitimate for generation 1.  An established
    store whose previous document has vanished must NOT validate silently.
    """
    if previous is None:
        if int(current["generation"]) > 1:
            root = current.get("lineage_root") or {}
            if root.get("reason") != "reconciled_state_loss":
                raise LineageBroken(
                    f"PREVIOUS_MISSING_FOR_ESTABLISHED_STORE:{current['generation']}")
        return
    cur_gen, prev_gen = current["generation"], previous["generation"]
    if cur_gen == prev_gen + 1:
        if current.get("prev_digest") != digest_of(previous):
            raise LineageBroken("PREV_DIGEST_MISMATCH")
        if int(current.get("owner", {}).get("fence", 0)) < int(
                previous.get("owner", {}).get("fence", 0)):
            raise LineageBroken("FENCE_REGRESSION")
        return
    if cur_gen == prev_gen and digest_of(current) == digest_of(previous):
        return                       # interrupted between generations; current authoritative
    raise LineageBroken(f"GENERATION_NOT_SUCCESSOR:{prev_gen}->{cur_gen}")


class DurableDocument:
    """The single authoritative document, one diagnostic previous generation, a persistent
    recovery marker and a durable identity watermark."""

    def __init__(self, root: Path, *, hooks: Hooks | None = None,
                 clock: Any | None = None) -> None:
        self.root = Path(root)
        self.current = self.root / "state.json"
        self.previous = self.root / "state.prev.json"
        self.pending = self.root / "state.pending"
        self.identity = self.root / "identity.json"
        self.hooks = hooks or Hooks()
        self.section = FileCriticalSection(self.current, clock=clock)
        self._replaced_in_commit = False
        # IR-003: minted by validate_recovery once the citation has been checked against the
        # marker and against the document on disk.  Only that object clears a safety gate.
        self._recovery_receipt: Any = None

    # -- recovery gate -----------------------------------------------------
    def pending_marker(self) -> dict[str, Any] | None:
        """The persistent gate.  Present means: a durable write was interrupted."""
        try:
            text = self.pending.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise RecoveryRequired(f"PENDING_UNREADABLE:{exc}") from exc
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"note": "unparsable pending marker"}      # still a gate, never ignored

    def _write_pending(self, info: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.pending), os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
        try:
            os.write(fd, json.dumps(info, sort_keys=True).encode("utf-8"))
            self.hooks.do_fsync_file(fd)
        finally:
            os.close(fd)
        self.hooks.do_fsync_dir_meta(self.root)

    def _clear_pending(self) -> None:
        if self.hooks.before_pending_clear is not None:
            self.hooks.before_pending_clear(self.pending)
        self.pending.unlink(missing_ok=True)
        try:
            self.hooks.do_fsync_dir_meta(self.root)
        except OSError as exc:
            raise DurabilityUncertain(f"PENDING_CLEAR_SYNC_FAILED:{exc}") from exc

    SAFETY_DECISIONS = ("verified_outcome", "accept_and_remain_halted")
    ORDINARY_DECISIONS = ("accept_current_state",) + SAFETY_DECISIONS

    def reconcile_pending(self, *, reconciliation: dict[str, Any],
                          authenticated_by: str | None = None) -> dict[str, Any]:
        """Clear the recovery gate ONLY on an explicit, authenticated human reconciliation.

        No elapsed time, no retry, no successful later write and no new lease clears it.

        R-03 correction.  ``accept_current_state`` is exactly the laundering the review
        named: for an UNFULFILLED SAFETY TRANSITION the state that survives is the
        permissive one, so accepting it would let a reopened store carry on as if the halt
        had never been attempted.  A safety marker therefore admits only two decisions:

          * ``verified_outcome`` -- the operator cites the exact generation, fence and
            document digest the marker names and states the channel state actually observed;
            the gate clears only if those match the marker.
          * ``accept_and_remain_halted`` -- the ambiguity is accepted and the channel is
            left halted; the caller is told, through the returned marker, that it must
            durably commit the halted state before any further work.

        The safe state is committed by the caller BEFORE the gate is cleared (see
        ``Channel.reconcile_recovery``); this method never writes a generation itself.
        """
        marker = self.validate_recovery(reconciliation, authenticated_by=authenticated_by)
        self.clear_gate(receipt=self._recovery_receipt)
        return marker

    def validate_recovery(self, reconciliation: dict[str, Any], *,
                          authenticated_by: str | None = None) -> dict[str, Any]:
        """Every check ``reconcile_pending`` makes, WITHOUT clearing the gate, so a caller
        can durably commit the safe state first and clear the gate only afterwards."""
        marker = self.pending_marker()
        if marker is None:
            raise StoreError("NO_PENDING_MARKER")
        for field in ("decided_by", "decision", "evidence"):
            if not reconciliation.get(field):
                raise RecoveryRequired(f"RECONCILIATION_INCOMPLETE:{field}")
        if not authenticated_by:
            raise RecoveryRequired(
                "RECOVERY_NOT_AUTHENTICATED:an unauthenticated caller cannot clear the gate")
        decision = reconciliation["decision"]
        safety = bool(marker.get("safety_transition"))
        if decision not in (self.SAFETY_DECISIONS if safety else self.ORDINARY_DECISIONS):
            if safety and decision == "accept_current_state":
                raise RecoveryRequired(
                    "SAFETY_GATE_NOT_LAUNDERABLE:an unfulfilled safety transition cannot be "
                    "cleared by accepting the state that survived it")
            raise RecoveryRequired(f"RECONCILIATION_REFUSED:{decision}")
        if decision == "verified_outcome":
            ev = reconciliation["evidence"]
            if not isinstance(ev, dict):
                raise RecoveryRequired("RECOVERY_EVIDENCE_NOT_A_RECORD")
            for field in ("generation", "fence", "marker_digest", "observed_channel_state"):
                if ev.get(field) in (None, "", [], {}):
                    raise RecoveryRequired(f"RECOVERY_EVIDENCE_INCOMPLETE:{field}")
            if int(ev["generation"]) != int(marker.get("target_generation", -1)):
                raise RecoveryRequired(
                    f"RECOVERY_GENERATION_MISMATCH:{ev['generation']}!="
                    f"{marker.get('target_generation')}")
            if int(ev["fence"]) != int(marker.get("fence", -1)):
                raise RecoveryRequired(
                    f"RECOVERY_FENCE_MISMATCH:{ev['fence']}!={marker.get('fence')}")
            if ev["marker_digest"] != marker.get("marker_digest"):
                raise RecoveryRequired("RECOVERY_MARKER_DIGEST_MISMATCH")
            if safety and ev["observed_channel_state"] != marker.get("channel_state"):
                raise RecoveryRequired(
                    f"RECOVERY_STATE_NOT_THE_SAFE_ONE:{ev['observed_channel_state']}!="
                    f"{marker.get('channel_state')}")
            # IR-003: the operator's citation is a CLAIM.  Check it against the document that
            # is actually on disk, so "verified" means verified rather than asserted.
            actual = self.read_unverified_current()
            if actual is None:
                raise RecoveryRequired("RECOVERY_NO_DOCUMENT_TO_VERIFY")
            if int(actual.get("generation", -1)) != int(ev["generation"]):
                raise RecoveryRequired(
                    f"RECOVERY_GENERATION_NOT_ON_DISK:{actual.get('generation')}!="
                    f"{ev['generation']}")
            if int(actual.get("owner", {}).get("fence", -1)) != int(ev["fence"]):
                raise RecoveryRequired(
                    f"RECOVERY_FENCE_NOT_ON_DISK:"
                    f"{actual.get('owner', {}).get('fence')}!={ev['fence']}")
            if digest_of(actual) != marker.get("marker_digest"):
                raise RecoveryRequired(
                    "RECOVERY_DOCUMENT_IS_NOT_THE_MARKED_ONE:the write the gate is about is "
                    "not the document on disk")
            if actual.get("channel_state") != ev["observed_channel_state"]:
                raise RecoveryRequired(
                    f"RECOVERY_STATE_NOT_ON_DISK:{actual.get('channel_state')}!="
                    f"{ev['observed_channel_state']}")
            self._recovery_receipt = object()
        elif decision == "accept_and_remain_halted":
            self._recovery_receipt = object()
        return marker

    def read_unverified_current(self) -> dict[str, Any] | None:
        """The raw current document, bypassing the recovery gate.  Diagnostic and recovery
        use only: a caller must NOT treat this as authority."""
        return _read_doc(self.current)

    def clear_gate(self, *, receipt: Any = None) -> None:
        """Clear the gate after the safe state has been durably committed.

        IR-003: candidate 004 left this reachable with no argument at all, so a lower-level
        caller could disarm a SAFETY gate without any authentication or verification.  A
        safety marker now requires the receipt that ``validate_recovery`` issues, which is
        minted only after the operator's citation has been checked against the marker AND
        against the document actually on disk.
        """
        marker = self.pending_marker()
        if marker is not None and marker.get("safety_transition"):
            if receipt is None or receipt is not self._recovery_receipt:
                raise RecoveryRequired(
                    "SAFETY_GATE_NEEDS_VERIFIED_RECOVERY:a safety gate cannot be cleared "
                    "without a verified recovery receipt")
        self._recovery_receipt = None
        self._clear_pending()

    # -- identity watermark ------------------------------------------------
    def read_identity(self) -> dict[str, Any] | None:
        try:
            text = self.identity.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise Corrupt(f"IDENTITY_UNREADABLE:{exc}") from exc
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as exc:
            raise Corrupt(f"IDENTITY_UNREADABLE:{exc}") from exc
        if not isinstance(raw, dict) or "high_fence" not in raw:
            raise Corrupt("IDENTITY_MALFORMED")
        return raw

    @staticmethod
    def history_digest_of(requests: dict[str, Any]) -> str:
        """R-04: a canonical digest of EVERY recorded request and effect, unresolved ones
        included.  Dropping an unresolved effect to make a terminal-only reconciliation look
        complete therefore changes this digest and is detected."""
        canon = {}
        for rid, rec in sorted((requests or {}).items()):
            canon[str(rid)] = {
                "source_review_id": int(rec.get("source_review_id", 0)),
                "state": rec.get("state"),
                "effects": {str(eid): {"outcome": eff.get("outcome"),
                                       "attempt_id": eff.get("attempt_id"),
                                       "marked_attempt_id": eff.get("marked_attempt_id"),
                                       "canonical_key": eff.get("canonical_key"),
                                       "conflict_seen": bool(eff.get("conflict_seen"))}
                            for eid, eff in sorted((rec.get("effects") or {}).items())},
            }
        return digest_of(canon)

    def _bump_identity(self, doc: dict[str, Any]) -> None:
        """Monotonic watermark.  Never decreases, so a fence can never be reused.

        R-04: it also records how many requests the store held and a digest of their
        identities and effect outcomes, so a later reconciliation that omits or substitutes
        history can be refused instead of being taken at face value.
        """
        existing = self.read_identity() or {}
        fence = int(doc.get("owner", {}).get("fence", 0))
        requests = doc.get("requests") or {}
        info = {
            "channel": doc.get("channel", existing.get("channel")),
            "high_fence": max(int(existing.get("high_fence", 0)), fence),
            "high_generation": max(int(existing.get("high_generation", 0)),
                                   int(doc.get("generation", 0))),
            "first_seen_at": existing.get("first_seen_at", doc.get("boot_at", 0.0)),
            "request_count": len(requests),
            "history_digest": self.history_digest_of(requests),
        }
        self.root.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.identity), os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
        try:
            os.write(fd, json.dumps(info, sort_keys=True).encode("utf-8"))
            self.hooks.do_fsync_file(fd)
        finally:
            os.close(fd)
        self.hooks.do_fsync_dir_meta(self.root)

    # -- reads -------------------------------------------------------------
    def read(self) -> dict[str, Any] | None:
        """Read and validate.  Fails closed; never promotes the previous generation."""
        marker = self.pending_marker()
        if marker is not None:
            raise RecoveryRequired(f"INTERRUPTED_DURABLE_WRITE:{marker}")
        cur = _read_doc(self.current)
        prev = _read_doc(self.previous)
        identity = self.read_identity()
        if cur is None:
            if prev is not None:
                raise Corrupt("CURRENT_MISSING_WITH_PREVIOUS_PRESENT")
            if identity is not None:
                raise StateLost(f"STATE_LOST_IDENTITY_PRESENT:{identity}")
            return None                              # uninitialised, provenance unverified
        validate_lineage(cur, prev)
        if identity is not None:
            if int(cur["generation"]) < int(identity.get("high_generation", 0)):
                raise LineageBroken(
                    f"GENERATION_BELOW_WATERMARK:{cur['generation']}<"
                    f"{identity['high_generation']}")
            if int(cur.get("owner", {}).get("fence", 0)) < int(identity["high_fence"]):
                raise LineageBroken(
                    f"FENCE_BELOW_WATERMARK:{cur['owner']['fence']}<{identity['high_fence']}")
        return cur

    def read_raw_previous(self) -> dict[str, Any] | None:
        """Diagnostic only.  Callers must not treat this as authority."""
        return _read_doc(self.previous)

    # -- writes ------------------------------------------------------------
    def _atomic_write(self, target: Path, payload: dict[str, Any]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=self.root, prefix=f".{target.name}.", delete=False)
        tmp = Path(handle.name)
        try:
            with handle:
                json.dump(payload, handle, sort_keys=True, ensure_ascii=False, allow_nan=False)
                handle.flush()
                self.hooks.do_fsync_file(handle.fileno())
                if self.hooks.full_fsync:
                    self.hooks.do_fullfsync(handle.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise                                    # pre-replace: previous still installed
        if self.hooks.before_replace is not None:
            try:
                self.hooks.before_replace(target)
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise                                # still pre-replace
        os.replace(tmp, target)                      # <- VISIBILITY BOUNDARY
        self._replaced_in_commit = True              # from here on, ambiguity is possible
        if self.hooks.after_replace is not None:
            self.hooks.after_replace(target)         # may raise: visible, not durable
        try:
            self.hooks.do_fsync_dir(self.root)
        except OSError as exc:                       # strict, unlike the tolerant product helper
            raise DurabilityUncertain(f"DIR_SYNC_FAILED:{exc}") from exc

    def commit(self, payload: dict[str, Any], *, previous: dict[str, Any] | None,
               start_generation: int | None = None,
               safety_transition: bool = False) -> dict[str, Any]:
        """Install one new generation.  Caller already holds the critical section.

        The pending marker brackets the whole operation, so an interruption anywhere inside
        it -- including the previous-generation directory sync, and including a halt that
        cannot be persisted -- leaves a durable gate behind (P-06).
        """
        doc = dict(payload)
        doc["schema_version"] = SCHEMA_VERSION
        if previous is not None:
            doc["generation"] = previous["generation"] + 1
        else:
            # start_generation is used only by the reconciled state-loss restart, so that a
            # generation is never reused either (P-07).
            doc["generation"] = int(start_generation) if start_generation else 1
        doc["prev_digest"] = digest_of(previous) if previous else ""
        self._write_pending({
            "target_generation": doc["generation"],
            "fence": int(doc.get("owner", {}).get("fence", 0)),
            "channel_state": doc.get("channel_state"),
            "safety_transition": bool(safety_transition),
            # R-03: the exact write this gate is about, so a reconciliation has to cite the
            # generation, fence and document digest it claims to have verified, rather than
            # asserting "the current state looks fine".
            "marker_digest": digest_of(doc),
            "prev_digest": doc["prev_digest"],
        })
        self._replaced_in_commit = False
        try:
            if previous is not None:
                if self.hooks.before_prev_write is not None:
                    self.hooks.before_prev_write(self.previous)
                self._atomic_write(self.previous, previous)
            self._atomic_write(self.current, doc)
            self._bump_identity(doc)
        except BaseException:
            # A failure BEFORE any replace installed nothing, so for an ordinary write there
            # is nothing ambiguous to gate: the previous generation is intact and the gate is
            # disarmed.  From the first replace onward the outcome is ambiguous and the gate
            # STAYS armed (P-06).
            #
            # R-03 correction: a SAFETY TRANSITION is different in kind.  If a halt could not
            # be written, the state that survives is the permissive one, and clearing the
            # gate would let a reopened store -- or a brand-new lease -- carry on as if
            # nothing had happened.  An unfulfilled safety transition therefore keeps the
            # gate armed even before the first replace, and only an explicit human
            # reconciliation can clear it.
            if not self._replaced_in_commit and not safety_transition:
                with contextlib.suppress(Exception):
                    self._clear_pending()
            raise
        self._clear_pending()
        return doc
