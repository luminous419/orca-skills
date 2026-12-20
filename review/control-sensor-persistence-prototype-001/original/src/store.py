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

      * no previous                    -> nothing to chain against.
      * prev.generation + 1 == current -> legitimate successor; digest chain and fence
                                          ordering must both hold.
      * prev.generation == current AND the two documents are identical -> the write was
        interrupted BETWEEN the previous-generation write and the current write.  No new
        generation was installed, the current is still authoritative, and this is a
        recognised interrupted state rather than corruption.
    """
    if previous is None:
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
    """The single authoritative document plus one diagnostic previous generation."""

    def __init__(self, root: Path, *, hooks: Hooks | None = None,
                 clock: Any | None = None) -> None:
        self.root = Path(root)
        self.current = self.root / "state.json"
        self.previous = self.root / "state.prev.json"
        self.hooks = hooks or Hooks()
        self.section = FileCriticalSection(self.current, clock=clock)

    # -- reads -------------------------------------------------------------
    def read(self) -> dict[str, Any] | None:
        """Read and validate.  Fails closed; never promotes the previous generation."""
        cur = _read_doc(self.current)
        prev = _read_doc(self.previous)
        if cur is None:
            if prev is not None:
                raise Corrupt("CURRENT_MISSING_WITH_PREVIOUS_PRESENT")
            return None                              # uninitialised
        validate_lineage(cur, prev)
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
        if self.hooks.after_replace is not None:
            self.hooks.after_replace(target)         # may raise: visible, not durable
        try:
            self.hooks.do_fsync_dir(self.root)
        except OSError as exc:                       # strict, unlike the tolerant product helper
            raise DurabilityUncertain(f"DIR_SYNC_FAILED:{exc}") from exc

    def commit(self, payload: dict[str, Any], *, previous: dict[str, Any] | None) -> dict[str, Any]:
        """Install one new generation.  Caller already holds the critical section."""
        doc = dict(payload)
        doc["schema_version"] = SCHEMA_VERSION
        doc["generation"] = (previous["generation"] + 1) if previous else 1
        doc["prev_digest"] = digest_of(previous) if previous else ""
        if previous is not None:
            if self.hooks.before_prev_write is not None:
                self.hooks.before_prev_write(self.previous)
            self._atomic_write(self.previous, previous)
        self._atomic_write(self.current, doc)
        return doc
