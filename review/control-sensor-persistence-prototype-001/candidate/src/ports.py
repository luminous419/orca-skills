"""Fake effect port, observation log, and a LEGACY poller modelled as an unfenced component.

Nothing here touches a network, a credential, a real repository or a real scheduler.  The
"external system" is an in-memory table.  Deterministic barriers let a test pause an actor
at exactly the two distinct stale-owner positions the review named.

Candidate 002 (P-09): the legacy stop proof no longer accepts a label or a caller's word.

  * ``cancel()`` cancels the job and nothing else.  "Monitor only" is a SEPARATE observed
    fact, set by ``set_monitor_only()``, because in the real system cancelling a job and a
    session going read-only are different events.
  * quiet intervals are DERIVED from observed ticks and the clock, never supplied by the
    caller.
  * queued callbacks and in-flight work both block the proof, and a tick seen after
    cancellation (a stale poll) invalidates it.

Stage 4 -- real migration, activation or restart -- remains out of scope.  This models the
boundary of the proof; it cannot and does not verify that a real Coordinator has stopped.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class FakeExternal:
    """In-memory stand-in for the external system.  Counts every call."""

    def __init__(self) -> None:
        self.artifacts: list[dict[str, Any]] = []
        self.calls: list[dict[str, Any]] = []
        self.delayed: list[dict[str, Any]] = []
        self.reject_next: str | None = None
        # The contract the adapter claims.  "no_deferred_completion" is the only one the
        # ledger recognises; anything else decides nothing (R-02).
        self.reject_contract_id: str = "no_deferred_completion"
        self.incomplete_next: bool = False
        self.asked: list[dict[str, Any]] = []
        # IR-002: when set, the UNTRUSTED probe reports this instead of the truth.
        self.lie_next: list[dict[str, Any]] | None = None
        self.lock = threading.Lock()

    # a call that "lands" only after `reveal_after` probes: the delayed-completion case
    def submit(self, kind: str, target: dict[str, Any], artifact: dict[str, Any], *,
               reveal_after: int = 0, duplicate: bool = False) -> str:
        with self.lock:
            self.calls.append({"kind": kind, "target": dict(target)})
            if self.reject_next is not None:
                contract = self.reject_next
                self.reject_next = None
                exc = DefinitiveRejection(contract)
                exc.contract_id = self.reject_contract_id
                exc.attempt_id = artifact.get("attempt_id")
                raise exc
            stamped = dict(artifact)
            stamped.setdefault("kind", kind)
            for key, value in target.items():
                stamped.setdefault(key, value)
            for key, value in (artifact.get("preconditions") or {}).items():
                stamped.setdefault(key, value)
            if reveal_after:
                self.delayed.append({"countdown": reveal_after, "artifact": stamped})
            else:
                self.artifacts.append(dict(stamped))
                if duplicate:
                    dup = dict(stamped); dup["id"] = stamped["id"] + "-dup"
                    self.artifacts.append(dup)
            return artifact["id"]

    def _advance_delayed(self) -> None:
        """One observation advances a delayed submission by exactly one tick, whichever
        surface made the observation.  Revelation is a property of the external system, not
        of who happened to look at it."""
        still: list[dict[str, Any]] = []
        for pending in self.delayed:
            pending["countdown"] -= 1
            if pending["countdown"] <= 0:
                self.artifacts.append(pending["artifact"])
            else:
                still.append(pending)
        self.delayed = still

    def authoritative_listing(self, marker: str) -> list[dict[str, Any]]:
        """What the external system ACTUALLY holds (IR-002).

        This is the fixture's authoritative record, written by ``submit`` and not reachable
        through the adapter's reporting surface.  ``probe`` below is the UNTRUSTED view of
        the same system and may lie about contents or completeness; the trusted observer
        reads this instead, so an adapter that misreports cannot confirm anything.
        """
        with self.lock:
            self._advance_delayed()
            return [dict(a) for a in self.artifacts if a.get("marker") == marker]

    def probe(self, marker: str) -> dict[str, Any]:
        """One listing.  Advances delayed submissions by exactly one tick.

        R-02/G-2 correction: this adapter NO LONGER TAKES AN ATTEMPT ID.  Candidate 003
        passed the committed attempt in and the adapter handed the same value back, so the
        ledger was comparing itself against its own question.  The attempt now travels
        outward only -- stamped into the artifact at creation -- and a listing returns it as
        observed content or not at all.

        This adapter is UNTRUSTED.  It returns raw content and self-asserted bookkeeping; it
        cannot attest to anything, which is why a separate trusted observer exists.
        """
        with self.lock:
            self.asked.append({"marker": marker})
            self._advance_delayed()
            found = [a for a in self.artifacts if a.get("marker") == marker]
            # IR-002: an untrusted adapter may misreport.  These switches let a test make it
            # lie about contents or completeness; the trusted observer must be unaffected.
            if self.lie_next is not None:
                found = [dict(a) for a in self.lie_next]
                self.lie_next = None
            complete = not self.incomplete_next
            self.incomplete_next = False
            return {"complete": complete, "marker": marker,
                    "cursor": "END" if complete else "TRUNCATED",
                    "self_asserted_source": "fake_external.probe",
                    "observed_at": len(self.calls),
                    "found": [dict(a) for a in found]}

    @property
    def call_count(self) -> int:
        return len(self.calls)

    @property
    def probe_inputs(self) -> list[dict[str, Any]]:
        """What the prober actually asked for, so a test can assert that no attempt id was
        ever SENT to the adapter (the structural half of R-02)."""
        return list(self.asked)


class TrustedObserver:
    """An independently trusted observation source (FIXTURE).

    It reads the same in-memory table the adapter writes, but it is a DIFFERENT component
    with its own identity, and it attests to exactly what it saw: the marker it listed, the
    artifacts it found, whether the listing terminated, and when.  The submit adapter cannot
    produce that attestation, so an adapter that fabricates or echoes content still cannot
    make the ledger confirm anything.

    The "secret" is a fixture token, not a key.  Nothing is signed, no credential is read,
    and this models only the BEHAVIOUR an authenticated observation channel would need; it
    is not a cryptographic or host-level guarantee.
    """

    def __init__(self, external: "FakeExternal", *, observer_id: str = "trusted_observer_1",
                 secret: str = "fixture-observer-token", truncate: bool = False) -> None:
        self.external = external
        self.observer_id = observer_id
        self.secret = secret
        self.truncate = truncate
        self.observations = 0

    def observe(self, marker: str) -> dict[str, Any]:
        """IR-002: read the AUTHORITATIVE record directly.

        Candidate 004's observer called the adapter's own ``probe`` and attested to whatever
        came back, so a dishonest adapter's contents were laundered into a trusted-looking
        attestation.  It now reads the authoritative listing instead; the adapter's reporting
        surface cannot influence what is attested.  ``truncate`` remains so a test can model a
        genuinely incomplete OBSERVATION, which must also never confirm.
        """
        import channel as ch
        self.observations += 1
        found = self.external.authoritative_listing(marker)
        complete = not self.truncate
        if self.truncate and found:
            found = found[:-1]
        observation = {
            "observer_id": self.observer_id,
            "marker": marker,
            "found": found,
            "complete": complete,
            "cursor": "END" if complete else "TRUNCATED",
            "observed_at": self.observations,
        }
        observation["attestation"] = ch.attestation_for(observation, self.secret)
        return {"observation": observation}


class DefinitiveRejection(Exception):
    """A downstream rejection whose contract claims to exclude deferred completion.

    R-02: this is the ADAPTER's claim, not proof.  It carries the contract id and the exact
    attempt it refers to so the ledger can bind it, and the ledger still requires an
    independently observed, complete listing before it treats the effect as terminal.
    """

    contract_id: str | None = None
    attempt_id: str | None = None


class Barrier:
    """A named pause point a test can open on demand."""

    def __init__(self) -> None:
        self.reached = threading.Event()
        self.release = threading.Event()

    def wait(self) -> None:
        self.reached.set()
        self.release.wait(timeout=5.0)

    def open(self) -> None:
        self.release.set()


class ObservationLog:
    """Append-only, NON-authoritative.  A torn final line is skipped, not repaired.

    It can never authorise or complete anything: entries carry only a classification drawn
    from the observation vocabulary, and "completed" is deliberately not in it.
    """

    CLASSES = {"observed", "pending_classification", "not_a_request", "request_candidate"}

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def append(self, event: dict[str, Any]) -> None:
        assert event["classification"] in self.CLASSES, "observations cannot be completed"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
            handle.flush()

    def read(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        out: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue                     # torn tail: legible partial line, skipped
        return out

    def cursor(self) -> set[tuple[str, int]]:
        return {(e["kind"], int(e["id"])) for e in self.read()}


class LegacyPoller:
    """The current session-only poller, modelled honestly: it NEVER reads the new store.

    No flag inside state.json can stop it.  The only stop proof is external and manual.
    """

    JOB_ID = "c6859b7d"

    def __init__(self, *, clock: Any | None = None, interval: float = 60.0) -> None:
        self.cancelled = False
        self.session_ended = False
        self.monitor_only = False
        self.admissions: list[str] = []
        self.in_flight: list[str] = []
        self.queued_callbacks = 0
        self.ticks_observed_after_cancel = 0
        self.clock = clock
        self.interval = interval
        self.last_tick_at: float | None = None

    def _now(self) -> float | None:
        return self.clock.time() if self.clock is not None else None

    def tick(self, request_id: str | None = None, *, store_state: Any = None) -> str:
        """store_state is accepted and deliberately IGNORED, which is the whole point."""
        self.last_tick_at = self._now()
        if self.cancelled:
            self.ticks_observed_after_cancel += 1
        if self.monitor_only or self.session_ended:
            return "observed_only"
        if request_id is None:
            return "idle"
        self.admissions.append(request_id)
        self.in_flight.append(request_id)
        return "admitted"

    def finish(self, request_id: str) -> None:
        if request_id in self.in_flight:
            self.in_flight.remove(request_id)

    def cancel(self) -> None:
        """Cancels the scheduled job.  It does NOT make the session monitor-only: that is a
        separate observed fact and claiming it here was finding P-09."""
        self.cancelled = True

    def set_monitor_only(self, observed: bool = True) -> None:
        self.monitor_only = observed

    def job_list(self) -> list[str]:
        return [] if self.cancelled else [self.JOB_ID]

    def observed_quiet_intervals(self) -> int | None:
        """Derived, not asserted.  ``None`` means "unknown", which is never proof."""
        if self.clock is None:
            return None
        if self.last_tick_at is None:
            return None
        elapsed = self.clock.time() - self.last_tick_at
        return int(elapsed // self.interval) if elapsed >= 0 else 0

    def stop_proof(self, *, required_intervals: int, uncertain_effects: int,
                   quiet_intervals_observed: int | None = None) -> dict[str, Any]:
        """Every part required, and each part must be OBSERVED rather than asserted.

        ``quiet_intervals_observed`` is accepted only as a cross-check: if the caller's claim
        disagrees with what the poller actually observed, the proof fails.  A caller cannot
        supply the quiet window it wishes it had.
        """
        derived = self.observed_quiet_intervals()
        claim_consistent = (quiet_intervals_observed is None
                            or derived is None
                            or quiet_intervals_observed <= derived)
        parts = {
            "protocol_quiescent": (not self.in_flight
                                   and self.queued_callbacks == 0
                                   and uncertain_effects == 0),
            "job_cancelled_and_absent": self.cancelled and self.JOB_ID not in self.job_list(),
            "no_tick_for_window": derived is not None and derived >= required_intervals,
            "no_stale_poll_after_cancel": self.ticks_observed_after_cancel == 0,
            "session_ended_or_monitor_only": self.session_ended or self.monitor_only,
            "claimed_window_consistent_with_observation": claim_consistent,
        }
        return {"parts": parts, "proven": all(parts.values()),
                "derived_quiet_intervals": derived,
                "note": "models the proof boundary; cannot verify a real Coordinator stopped"}
