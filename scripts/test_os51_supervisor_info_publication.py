"""OS-51 locks: the OS-48 cut harness publishes a COMPLETE record, or nothing at all.

Main CI run 41474604544 (push of `bd49055`, job "tests (langgraph absent, py3.12)") failed with
one error and nothing else:

    File "scripts/os48_cut_harness.py", line 146, in supervisor_child
      info = json.loads(info_path.read_text())
    json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)

`supervisor_child`'s readiness condition was the PATHNAME (`info_path.exists()`), while the
forked child published with `Path.write_text`, which creates the pathname at its `open(..., 'w')`
and fills it afterwards.  Between those two steps the record exists and is empty, so the parent
could become ready on a record that was not yet there and read zero bytes.

These locks hold the contract that makes the pathname mean the record: they drive the REAL
`supervisor_child` -- a real `os.fork`, the real production spawn, the real `wait_for` and the
real `json.loads` -- and hold the REAL write primitive open at exactly the step where the
pathname appears, by an acknowledged marker and a go file.  Nothing is forged: the file is
created by the primitive's own `open`, with the content the helper itself passed, and no reader
is mocked away.  The seam keys on the FINAL pathname, so it engages a direct write to it and a
staged `<final>.tmp.<pid>` write identically, and the same module therefore runs against the
pre-fix and the post-fix helper unchanged.

Every pid this module forks itself -- the supervisor child and the boundary's observer -- is
completed through `_reap_owned`, the one exactly-once contract: SIGKILL, a blocking
`os.waitpid`, and deregistration from ``room.pids`` only on the positive reap.  Nothing then
signals that number again, at teardown or anywhere else; anything NOT positively reaped stays
registered for `Room.close`'s bounded fallback.  `scripts/test_os51_cleanup_ownership.py` locks
that contract against a fully stubbed process table.
"""
from __future__ import annotations

import contextlib
import json
import os
import signal
import time
import unittest
from pathlib import Path
from typing import Callable

from scripts.os48_cut_harness import Pause, supervisor_child, wait_for  # noqa: E402
from scripts.os48_lock_support import Room  # noqa: E402


def _reap_owned(room: Room, pid: int) -> dict:
    """Complete ONE direct child of this process and deregister it only on POSITIVE PROOF.

    `Room.close` (`scripts/os48_lock_support.py:78-81`) is a bounded fallback over NUMBERS: it
    SIGKILLs every pid still registered in ``room.pids``, with no ownership check, and nothing
    in the repo ever deregisters one.  A pid this module has already positively reaped is
    therefore signalled a second time at teardown; normally that is an `ESRCH` the fallback
    suppresses, but the number is free the instant the reap returns, so a kernel that has
    recycled it hands our SIGKILL to a stranger.

    The contract here closes that window for the registrations this module OWNS: SIGKILL
    (discarded by an already-exited child) and then a BLOCKING `os.waitpid(pid, 0)`, and the
    registration is dropped only when `waitpid` RETURNS THAT PID -- the one outcome that proves
    the number no longer denotes anything.  `pid_alive` (`kill(pid, 0)`, true for a zombie),
    `_pid_presence` "absent" (a darwin zombie answers "absent") and a suppressed
    `ChildProcessError` are all states, not proof, and never deregister: the pid stays in
    ``room.pids`` so the bounded fallback still applies, and the outcome is RETURNED so the
    caller can assert on it instead of discarding it.

    `kill_child` (`scripts/os48_cut_harness.py:174-179`) performs the same two syscalls but
    discards `waitpid`'s return, so it cannot distinguish a positive reap from a suppressed
    `ChildProcessError`; it is left exactly as it is for its own callers (and
    `scripts/test_os51_cleanup_ownership.py` drives it as the pre-correction control).
    """
    outcome = {"pid": pid, "status": "unknown", "deregistered": False, "detail": ""}
    with contextlib.suppress(OSError):
        os.kill(pid, signal.SIGKILL)
    try:
        done, status = os.waitpid(pid, 0)
    except OSError as exc:                             # ChildProcessError, EINTR, ...: no proof
        outcome["detail"] = repr(exc)
        return outcome
    if done != pid:                                    # a non-answer is not an answer
        outcome["detail"] = f"waitpid returned {done!r}"
        return outcome
    outcome["status"] = "reaped"
    outcome["detail"] = f"wait status {status}"
    if pid in room.pids:
        room.pids.remove(pid)                          # exactly this number, exactly once
        outcome["deregistered"] = True
    return outcome


def _publish_atomically(path: Path, text: str) -> None:
    """The locks' OWN barrier files (the marker, the go file) are published completely or not
    at all -- through `os`, never through the primitive under test.  A marker that could itself
    be observed empty would make the observation below meaningless."""
    tmp = f"{path}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, text.encode("utf-8"))
    finally:
        os.close(fd)
    os.replace(tmp, path)


def _hold_the_publisher(prefix: str, marker: Path, go: Path, *, payload: str | None = None,
                        die: bool = False) -> None:
    """Installed IN THE CHILD by `install(pause, sup_pid)`, before the production spawn: hold the
    helper's real write primitive at the step where it creates the pathname.

    ``prefix`` is the FINAL pathname.  A publisher that writes the final pathname directly and
    one that stages `<final>.tmp.<pid>` in the same directory both match it, so one seam
    engages both without knowing which is installed.  ``payload`` replaces the content the
    helper passed (a CORRUPT but complete record); ``die`` kills the holder where it stands.
    """
    real = Path.write_text

    def seam(self, data, *args, **kwargs):
        if not str(self).startswith(prefix):
            return real(self, data, *args, **kwargs)
        text = data if payload is None else payload
        with open(self, "w", encoding="utf-8") as handle:   # the pathname appears HERE
            _publish_atomically(marker, json.dumps({"pid": os.getpid(), "holding": str(self)}))
            if die:                                          # pragma: no cover - the child
                os.kill(os.getpid(), signal.SIGKILL)
            while not go.exists():
                time.sleep(0.01)
            handle.write(text)
        return len(text)

    Path.write_text = seam


class _Boundary:
    """One held publication, seen from the parent: the child's seam, and a forked OBSERVER that
    snapshots the final pathname while the writer is frozen on it.

    The observer is a process, not a thread: `supervisor_child` calls `os.fork` and that fork
    must stay a single-threaded one.  Its snapshot is timing-free -- the writer is blocked, so
    the state it reports is stable, and the branch it takes is on that state and never on a
    deadline.
    """

    def __init__(self, room: Room, run_id: str, *, target: str = "info",
                 payload: str | None = None, die: bool = False,
                 then: Callable[[], None] | None = None) -> None:
        self.room = room
        self.info_path = room.path / f"info.{run_id}.json"
        self.error_path = room.path / f"child_error.{run_id}.txt"
        self.target = self.error_path if target == "error" else self.info_path
        self.marker = room.path / f"os51.held.{run_id}"
        self.go = room.path / f"os51.go.{run_id}"
        self.read_done = room.path / f"os51.read-done.{run_id}"
        self.payload = payload
        self.die = die
        self.then = then
        self.pid = -1
        self._fd = -1
        self.reaped: dict = {}                         # `report`'s positive-proof outcome

    def install(self, pause: Pause, sup: int) -> None:
        _hold_the_publisher(str(self.target), self.marker, self.go, payload=self.payload,
                            die=self.die)
        if self.then is not None:
            self.then()

    def observe(self) -> None:
        read, write = os.pipe()
        pid = os.fork()
        if pid == 0:                                   # pragma: no cover - the observer
            os.close(read)
            report: dict = {}
            try:
                wait_for(self.marker.exists, seconds=30,
                         what="the publisher held at its write boundary")
                held = json.loads(self.marker.read_text())
                report = {"holder_pid": int(held["pid"]), "holding": held["holding"],
                          "target_exists": self.target.exists(),
                          "target_text": self.target.read_text() if self.target.exists() else None}
            except BaseException as exc:  # noqa: BLE001
                report["error"] = repr(exc)
            with contextlib.suppress(OSError):
                os.write(write, json.dumps(report).encode())
            os.close(write)
            # A pathname that is ALREADY visible is one the real reader is free to act on, so
            # let it finish its read before releasing the writer: the pre-fix run then shows
            # the helper's own behaviour on its own record, never a manufactured one.
            if report.get("target_exists"):
                with contextlib.suppress(AssertionError):
                    wait_for(self.read_done.exists, seconds=25, what="the parent's read")
            with contextlib.suppress(OSError):
                _publish_atomically(self.go, "go")
            os._exit(0)
        os.close(write)
        self.pid = pid
        self.room.pids.append(pid)                     # completed by `report` (see `_reap_owned`)
        self._fd = read

    def release(self) -> None:
        """Always run (a `finally`): tell the observer the parent is done reading and release
        the writer itself, so no barrier can outlive the assertion that failed."""
        with contextlib.suppress(OSError):
            _publish_atomically(self.read_done, "1")
        with contextlib.suppress(OSError):
            _publish_atomically(self.go, "go")

    def report(self) -> dict:
        """The observer's snapshot, and the observer's own completion.

        The read runs to EOF FIRST, so the report is already in hand; `release` has published
        the go file before any caller reaches here, so the observer has no work left that the
        reap could cut short.  The reap itself is the module's exactly-once contract -- the
        observer is a direct child of this process, so its registration is deregistered on
        positive proof and never signalled again (`self.reaped` carries the outcome for the
        caller to assert)."""
        chunks = b""
        while True:
            chunk = os.read(self._fd, 65536)
            if not chunk:
                break
            chunks += chunk
        os.close(self._fd)
        self.reaped = _reap_owned(self.room, self.pid)
        return json.loads(chunks or b"{}")


class SupervisorRecordPublicationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.room = Room()
        self.addCleanup(self.room.close)

    def _track(self, info: dict) -> None:
        """The pty the CHILD spawned lives outside the parent's `Room`; kill it like the other
        cut suites do (`_CutCase._track`).

        These are GRANDCHILDREN: this process cannot `waitpid` them, so no positive reap --
        and therefore no deregistration -- is available for them, and `_reap_owned` does not
        apply.  They are not registered in ``room.pids`` either, so the kill below is the only
        signal any path of this module sends them; the inherited best-effort shape is left
        exactly as the other cut suites have it."""
        for key in ("leader_pid", "agent_pid"):
            with contextlib.suppress(KeyError, TypeError, ValueError):
                self.addCleanup(self._kill, int(info[key]))

    @staticmethod
    def _kill(pid: int) -> None:
        with contextlib.suppress(OSError):
            os.kill(pid, signal.SIGKILL)

    def _reap(self, pid: int) -> None:
        """Complete a child THIS process forked, exactly once, and HOLD the proof.

        `wait_dead` is a watcher's wait, not a parent's: it returns as soon as
        `_pid_presence(pid)` answers "absent", and on darwin a ZOMBIE answers "absent" too
        (`kevent(EVFILT_PROC)` -> ESRCH).  A child that exits between its `waitpid(WNOHANG)`
        probe and that presence probe is therefore left unreaped, and `pid_alive`
        (`kill(pid, 0)`) is true for a zombie -- a race that surfaces under load.  These pids
        are DIRECT children of the test process, so no probing is needed at all: `_reap_owned`
        SIGKILLs (discarded by an already exited pid) and then blocks in `os.waitpid(pid, 0)`.

        A positive reap is the strongest statement available about the number -- strictly
        stronger than `pid_alive(pid) is False`, which only says that no process answers to it
        at the instant it is asked -- so it REPLACES the liveness probes the six locks used to
        make, and the number is not touched again by anything, here or in `Room.close`.  An
        unknown outcome keeps the registration (the bounded fallback still applies) and fails
        HERE, visibly, instead of passing in silence.
        """
        outcome = _reap_owned(self.room, pid)
        self.assertEqual(outcome["status"], "reaped", outcome)
        self.assertTrue(outcome["deregistered"], outcome)
        self.assertNotIn(pid, self.room.pids)

    def _staged(self, run_id: str) -> list[str]:
        return sorted(p.name for p in self.room.path.glob(f"info.{run_id}.json.tmp*"))

    # -- 1. the deterministic incomplete-write window -----------------------------------
    def test_the_record_pathname_appears_only_with_the_complete_record_on_it(self) -> None:
        """The real child is frozen inside the real publication primitive with the record
        incomplete, while the real parent watches the final pathname.

        Pre-fix: `Path.write_text` has already created `info.<run>.json`, so the parent becomes
        ready on an empty record -- `JSONDecodeError: Expecting value: line 1 column 1 (char 0)`,
        the main-CI error, raised by the helper's own `json.loads`.  Post-fix: the final
        pathname does not exist while the write is incomplete, and once released the parent
        receives exactly the record the child wrote, field for field.
        """
        boundary = _Boundary(self.room, "os51a")
        boundary.observe()
        try:
            info = supervisor_child(self.room, run_id="os51a", cut="os51a",
                                    install=boundary.install)
        finally:
            boundary.release()
            seen = boundary.report()
        self._track(info)
        self.assertIsNone(seen.get("error"), seen)
        self.assertTrue(seen["holding"].startswith(str(boundary.info_path)), seen)
        self.assertFalse(
            seen["target_exists"],
            "the helper exposed info.<run>.json while the record was still incomplete; a "
            f"reader whose readiness condition is that pathname reads {seen['target_text']!r}")
        self.assertEqual(json.loads(boundary.info_path.read_text()),
                         {k: v for k, v in info.items() if k != "child_pid"})
        self.assertEqual(self._staged("os51a"), [])
        self.assertEqual(boundary.reaped.get("status"), "reaped", boundary.reaped)
        self.assertNotIn(boundary.pid, self.room.pids)
        self._reap(int(info["child_pid"]))

    # -- 2. the ordinary successful publication ------------------------------------------
    def test_an_unseamed_child_publishes_its_complete_metadata(self) -> None:
        """The default path every existing caller takes: no seam, a complete record, and the
        dict the parent returns is the record on disk plus the child's pid."""
        info = supervisor_child(self.room, run_id="os51b", cut="os51b",
                                install=lambda pause, sup: None)
        self._track(info)
        for key in ("supervisor_pid", "leader_pid", "agent_pid", "session_id", "incarnation",
                    "fence", "fence_nonce", "capture", "sentinel", "art", "run_id",
                    "control_fd", "child_pid"):
            self.assertIn(key, info)
        self.assertEqual(info["run_id"], "os51b")
        self.assertEqual(json.loads((self.room.path / "info.os51b.json").read_text()),
                         {k: v for k, v in info.items() if k != "child_pid"})
        self.assertEqual(self._staged("os51b"), [])
        self._reap(int(info["child_pid"]))

    # -- 3a. a child that fails before publication ----------------------------------------
    def test_a_child_that_fails_before_publication_is_refused_with_its_error(self) -> None:
        """`install` refuses before the spawn: the parent names the failure with the child's
        own error text -- not success, not an unbounded wait -- and the child is reaped."""
        def install(pause: Pause, sup: int) -> None:
            raise RuntimeError("OS51 refused before publication")

        with self.assertRaises(AssertionError) as caught:
            supervisor_child(self.room, run_id="os51c", cut="os51c", install=install)
        message = str(caught.exception)
        self.assertIn("the supervisor child failed:", message)
        self.assertIn("OS51 refused before publication", message)
        self.assertFalse((self.room.path / "info.os51c.json").exists())
        self.assertEqual(len(self.room.pids), 1, self.room.pids)
        self._reap(self.room.pids[-1])

    # -- 3b. the FAILURE record is a publication too ---------------------------------------
    def test_a_held_failure_record_is_refused_only_with_its_complete_text(self) -> None:
        """The error marker is read for its CONTENT (`supervisor_child` puts it in the refusal),
        and it is also half of the readiness condition.  Held at its write boundary, the
        pre-fix helper becomes ready on an empty marker and refuses with no reason in it; the
        fixed helper refuses only once the whole reason is on the pathname."""
        def refuse() -> None:
            raise RuntimeError("OS51 refused after the seam was installed")

        boundary = _Boundary(self.room, "os51d", target="error", then=refuse)
        boundary.observe()
        try:
            with self.assertRaises(AssertionError) as caught:
                supervisor_child(self.room, run_id="os51d", cut="os51d",
                                 install=boundary.install)
        finally:
            boundary.release()
            seen = boundary.report()
        self.assertIsNone(seen.get("error"), seen)
        self.assertFalse(
            seen["target_exists"],
            "the helper exposed child_error.<run>.txt while it was still incomplete; the "
            f"refusal it feeds reads {seen['target_text']!r}")
        message = str(caught.exception)
        self.assertIn("the supervisor child failed:", message)
        self.assertIn("OS51 refused after the seam was installed", message)
        self.assertFalse((self.room.path / "info.os51d.json").exists())
        self.assertEqual(boundary.reaped.get("status"), "reaped", boundary.reaped)
        self.assertNotIn(boundary.pid, self.room.pids)  # the observer left the register first
        self._reap(self.room.pids[-1])

    # -- 3c. a child that dies holding the boundary ----------------------------------------
    def test_a_child_that_dies_holding_the_boundary_is_refused_within_the_bounded_wait(self) -> None:
        """The holder is SIGKILLed where it stands, with its write incomplete.  Nothing is ever
        accepted as the record: the fixed helper refuses by its OWN bounded `wait_for`, the
        staging file is never at the final pathname, and the dead child is reaped.  Pre-fix the
        final pathname was already there, so the helper accepted it and read zero bytes."""
        boundary = _Boundary(self.room, "os51e", die=True)
        started = time.time()
        with self.assertRaises(AssertionError) as caught:
            supervisor_child(self.room, run_id="os51e", cut="os51e", install=boundary.install)
        elapsed = time.time() - started
        self.assertIn("timed out waiting for the supervisor child's info", str(caught.exception))
        self.assertLess(elapsed, 60, elapsed)
        self.assertFalse(boundary.info_path.exists())
        self.assertFalse(boundary.error_path.exists())
        self.assertNotIn("info.os51e.json", self._staged("os51e"))
        holder = int(json.loads(boundary.marker.read_text())["pid"])
        self.assertEqual(holder, self.room.pids[-1])   # the holder IS the forked child itself
        self._reap(holder)

    # -- 5. a complete record that is not a record ------------------------------------------
    def test_a_complete_but_malformed_record_is_never_accepted(self) -> None:
        """Corruption is not the race: a FINAL record that is whole but is not JSON must stay
        an error.  No retry, no default and no silence may turn it into a record."""
        boundary = _Boundary(self.room, "os51f", payload="{ this is not a record")
        _publish_atomically(boundary.go, "go")          # only the CONTENT is wrong, not the timing
        with self.assertRaises(json.JSONDecodeError):
            supervisor_child(self.room, run_id="os51f", cut="os51f", install=boundary.install)
        self.assertEqual(boundary.info_path.read_text(), "{ this is not a record")
        self.assertEqual(self._staged("os51f"), [])
        self.assertEqual(len(self.room.pids), 1, self.room.pids)
        self._reap(self.room.pids[-1])


if __name__ == "__main__":                              # pragma: no cover
    unittest.main()
