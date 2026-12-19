"""OS-51 locks: the publication module signals each pid it OWNS exactly once, and never after.

`Room.close` (`scripts/os48_lock_support.py:78-81`) is a bounded fallback over NUMBERS -- every
pid left in ``room.pids`` gets `os.kill(pid, SIGKILL)` + `os.waitpid(pid, 0)` under
`contextlib.suppress(OSError)`, with no ownership check -- and nothing in the repo deregisters a
pid.  A pid the test has ALREADY positively reaped is therefore signalled a second time at
teardown.  The second signal normally finds nothing (`ESRCH`, suppressed), but the number is free
from the instant the reap returns: a kernel that has recycled it hands that SIGKILL to whatever
same-user process now holds it.

These locks hold `scripts/test_os51_supervisor_info_publication.py`'s side of that boundary --
the registrations it makes itself (the forked supervisor child, the forked observer) -- with
EVERY process operation stubbed.  `os.fork` is made to fail the test, `os.kill` and `os.waitpid`
are a fake process table (``running -> zombie -> reaped``, plus ``recycled``: the number now
belongs to a STRANGER), and the only real side effect any of it has is `shutil.rmtree` on the
test's own `tempfile.mkdtemp` directory.  No process is spawned, signalled or reaped for real,
and no pid is recycled on the live host -- the recycled identity is a table entry.

The discriminator is `_reap_owned`: a tree WITHOUT the correction has no such helper, and
`_reap_contract` below then falls back to the pre-correction sequence (the baseline `kill_child`
with the registration left in place), while `_Stubbed.contract` names its absence outright.  This
module therefore RUNS against the uncorrected module and fails there at the duplicate-signal
assertion -- it does not error at import and it never skips.
"""
from __future__ import annotations

import os
import signal
import unittest
from unittest import mock

from scripts.os48_cut_harness import kill_child  # noqa: E402
from scripts.os48_lock_support import Room  # noqa: E402
from scripts import test_os51_supervisor_info_publication as publication  # noqa: E402

#: The corrected contract, when the tree under test has it.
_CONTRACT = getattr(publication, "_reap_owned", None)


def _reap_contract(room: Room, pid: int) -> dict:
    """The module's owned-child completion, as the tree under test provides it.

    Without the correction there is no `_reap_owned`, and the sequence the module performed
    then was exactly this: `kill_child` (SIGKILL + a `waitpid` whose return it discards) and the
    registration left standing in ``room.pids`` for `Room.close` to signal again.  Resolving to
    it -- rather than erroring at import -- is what makes these locks a real before/after
    discriminator.
    """
    if _CONTRACT is None:                              # pragma: no cover - the uncorrected tree
        kill_child({"child_pid": pid})
        return {"pid": pid, "status": "reaped", "deregistered": False,
                "detail": "the pre-correction sequence (no `_reap_owned` in this tree)"}
    return _CONTRACT(room, pid)


class FakeProcs:
    """An in-memory process table and a ledger of every process operation attempted on it.

    States: ``running`` (a live child of ours), ``zombie`` (exited, not yet reaped),
    ``reaped`` (the number is FREE), ``recycled`` (the number has been handed to another
    process that is NOT our child).  ``collateral`` records every operation that reached a
    recycled identity -- the damage the correction exists to prevent.
    """

    def __init__(self) -> None:
        self.state: dict[int, str] = {}
        self.events: list[tuple[str, int, int]] = []
        self.collateral: list[tuple[str, int]] = []

    # -- the table ---------------------------------------------------------------------
    def spawn(self, pid: int) -> int:
        self.state[pid] = "running"
        return pid

    def exit(self, pid: int) -> None:
        self.state[pid] = "zombie"

    def recycle(self, pid: int) -> None:
        """Somebody else's process is now that number."""
        self.state[pid] = "recycled"

    # -- the stubs ---------------------------------------------------------------------
    def kill(self, pid: int, sig: int) -> None:
        self.events.append(("kill", pid, sig))
        here = self.state.get(pid, "reaped")
        if here == "recycled":
            self.collateral.append(("kill", pid))      # the signal LANDS, on a stranger
            return
        if here == "reaped":
            raise ProcessLookupError(3, "No such process")
        if sig and here == "running":
            self.state[pid] = "zombie"

    def waitpid(self, pid: int, flags: int) -> tuple[int, int]:
        self.events.append(("waitpid", pid, flags))
        here = self.state.get(pid, "reaped")
        if here in ("reaped", "recycled"):             # not ours (any more)
            if here == "recycled":
                self.collateral.append(("waitpid", pid))
            raise ChildProcessError(10, "No child processes")
        if here == "running":
            if flags & os.WNOHANG:
                return (0, 0)
            self.state[pid] = "zombie"                 # a blocking wait rides the exit out
        self.state[pid] = "reaped"
        return (pid, 0)

    # -- the ledger --------------------------------------------------------------------
    def ops_on(self, pid: int) -> list[tuple[str, int, int]]:
        return [e for e in self.events if e[1] == pid]

    def kills_on(self, pid: int) -> int:
        return sum(1 for op, who, _sig in self.events if who == pid and op == "kill")

    def ops_after_reap(self, pid: int) -> list[tuple[str, int, int]]:
        """Every operation on ``pid`` after the `waitpid` that positively reaped it."""
        ops = self.ops_on(pid)
        for i, (op, _who, flags) in enumerate(ops):
            if op == "waitpid" and not flags & os.WNOHANG:
                return ops[i + 1:]
        return []


class _Stubbed(unittest.TestCase):
    """A `Room` whose process operations are the fake table, and a fork that cannot happen."""

    def setUp(self) -> None:
        self.procs = FakeProcs()
        self.room = Room()                             # a real temp dir; no process anywhere
        for name, repl in (("os.kill", self.procs.kill), ("os.waitpid", self.procs.waitpid),
                           ("os.fork", self._no_fork)):
            patch = mock.patch(name, repl)
            patch.start()
            self.addCleanup(patch.stop)
        # LAST registered, so it runs FIRST: the teardown `Room.close` must itself land on the
        # fake table.  A fake pid reaching the real `os.kill` would signal a live host process.
        self.addCleanup(self._close_once)

    def _no_fork(self) -> int:
        raise AssertionError("these locks are fully stubbed: nothing may fork")

    def contract(self):
        """The corrected contract, or a named failure: a tree in which nothing deregisters a
        positively reaped pid has no contract to hold."""
        self.assertIsNotNone(
            _CONTRACT, "the publication module has no `_reap_owned`: no positive-proof gate "
                       "exists, so every reaped pid stays registered for `Room.close`")
        return _CONTRACT

    def _close_once(self) -> None:
        if self.room is not None:
            room, self.room = self.room, None
            room.close()

    def close_room(self) -> None:
        """Teardown, inside the stubs: `Room.close`'s bounded fallback over what is still
        registered.  `room.sessions` is empty, so no `pty_supervisor` call is reachable; the
        only real effect is `shutil.rmtree` of the test's own temp dir."""
        self._close_once()


class OwnedPidSignalLedgerTests(_Stubbed):
    """What the module SENDS, per number: exactly once, and never after the positive reap."""

    def test_a_positively_reaped_pid_is_never_signalled_again_not_even_recycled(self) -> None:
        """The headline discriminator.

        A fake supervisor child and a fake observer are registered exactly as the module
        registers them (`os48_cut_harness.py:164`, `test_os51_supervisor_info_publication.py`
        `_Boundary.observe`), completed through the module's contract, and THEN their numbers
        are recycled to strangers before teardown.  The corrected module has deregistered them,
        so `Room.close` has nothing to signal; the pre-correction sequence kills both strangers.
        """
        supervisor, observer = self.procs.spawn(90001), self.procs.spawn(90002)
        self.room.pids.extend([supervisor, observer])

        self.assertEqual(_reap_contract(self.room, supervisor)["status"], "reaped")
        self.assertEqual(_reap_contract(self.room, observer)["status"], "reaped")
        self.procs.recycle(supervisor)                 # the numbers are free the instant
        self.procs.recycle(observer)                   # the reap returns -- and reused

        self.close_room()

        for pid, what in ((supervisor, "the supervisor child"), (observer, "the observer")):
            self.assertEqual(
                self.procs.ops_after_reap(pid), [],
                f"{what} ({pid}) was touched again after it had been positively reaped: "
                f"{self.procs.ops_after_reap(pid)}")
            self.assertEqual(self.procs.kills_on(pid), 1, self.procs.ops_on(pid))
        self.assertEqual(self.procs.collateral, [],
                         "a signal reached an identity this process does not own")

    def test_the_pre_correction_sequence_does_kill_the_recycled_identity(self) -> None:
        """The negative control, so the lock above is known to discriminate.

        The OLD path verbatim -- the baseline `kill_child`, registration left in place -- and
        the same recycled number.  Two kills land on it, the second one on the stranger.  This
        holds in every tree; it is the behaviour the corrected contract replaces.
        """
        pid = self.procs.spawn(90010)
        self.room.pids.append(pid)

        kill_child({"child_pid": pid})                 # positively reaps, deregisters nothing
        self.assertIn(pid, self.room.pids)
        self.procs.recycle(pid)

        self.close_room()

        self.assertEqual(self.procs.kills_on(pid), 2, self.procs.ops_on(pid))
        self.assertEqual(self.procs.collateral, [("kill", pid), ("waitpid", pid)],
                         self.procs.events)

    def test_an_outstanding_registration_is_still_signalled_once_by_the_fallback(self) -> None:
        """The fallback is PRESERVED: a child the test never reaped is still `Room.close`'s,
        and it gets exactly one signal -- the correction removes a duplicate, not the net."""
        pid = self.procs.spawn(90020)
        self.room.pids.append(pid)

        self.close_room()

        self.assertEqual(self.procs.ops_on(pid), [("kill", pid, signal.SIGKILL),
                                                  ("waitpid", pid, 0)])
        self.assertEqual(self.procs.state[pid], "reaped")


class OwnedPidProofGateTests(_Stubbed):
    """What the module BELIEVES: a registration leaves the register on positive proof only."""

    def test_a_positive_reap_deregisters_exactly_that_pid(self) -> None:
        keep, reap = self.procs.spawn(90101), self.procs.spawn(90102)
        self.room.pids.extend([keep, reap])

        outcome = self.contract()(self.room, reap)

        self.assertEqual(outcome["status"], "reaped", outcome)
        self.assertTrue(outcome["deregistered"], outcome)
        self.assertEqual(self.room.pids, [keep])       # exactly that number, exactly once

    def test_a_childprocesserror_is_not_proof_and_keeps_the_registration(self) -> None:
        """`ChildProcessError` says "no child answers to this number" -- which is also what a
        number already reaped by somebody else says.  It is a state, not a reap, so the
        registration stays and the bounded fallback still runs over it, exactly once."""
        pid = 90110                                    # never in the table: `waitpid` -> ECHILD
        self.room.pids.append(pid)

        outcome = self.contract()(self.room, pid)

        self.assertEqual(outcome["status"], "unknown", outcome)
        self.assertFalse(outcome["deregistered"], outcome)
        self.assertIn("ChildProcessError", outcome["detail"])
        self.assertEqual(self.room.pids, [pid])
        self.assertEqual(self.procs.ops_on(pid), [("kill", pid, signal.SIGKILL),
                                                  ("waitpid", pid, 0)], self.procs.events)
        mark = len(self.procs.events)

        self.close_room()

        # The bounded fallback runs, exactly once: its `kill` finds nothing (`ESRCH`), which is
        # why its `waitpid` never follows -- `Room.close` suppresses both under one `with`.
        self.assertEqual(self.procs.events[mark:], [("kill", pid, signal.SIGKILL)],
                         self.procs.events[mark:])

    def test_a_zero_return_is_not_proof_and_keeps_the_registration(self) -> None:
        """A `waitpid` that answers ``(0, 0)`` has reported on nothing.  Only the pid itself
        coming back is proof; anything else leaves the number registered."""
        pid = self.procs.spawn(90120)
        self.room.pids.append(pid)

        with mock.patch("os.waitpid", lambda _pid, _flags: (0, 0)):
            outcome = self.contract()(self.room, pid)

        self.assertEqual(outcome["status"], "unknown", outcome)
        self.assertFalse(outcome["deregistered"], outcome)
        self.assertIn("waitpid returned 0", outcome["detail"])
        self.assertEqual(self.room.pids, [pid])
        mark = len(self.procs.events)

        self.close_room()

        self.assertEqual(self.procs.events[mark:], [("kill", pid, signal.SIGKILL),
                                                    ("waitpid", pid, 0)],
                         self.procs.events[mark:])     # the fallback, once, and it completes it
        self.assertEqual(self.procs.state[pid], "reaped")

    def test_the_three_error_paths_each_complete_their_own_child_once(self) -> None:
        """3a (refused before publication), 3b (a held failure record) and 3c (a holder killed
        where it stands) all reach the contract with a pid they own and nothing else: 3a's
        child has already `os._exit(3)`-ed and 3c's has SIGKILLed itself, so both are zombies
        when the contract arrives, and one signal apiece completes them."""
        contract = self.contract()
        before_publication, held_failure, dead_holder = (self.procs.spawn(p)
                                                         for p in (90201, 90202, 90203))
        self.room.pids.extend([before_publication, held_failure, dead_holder])
        self.procs.exit(before_publication)            # `os._exit(3)` on the error path
        self.procs.exit(dead_holder)                   # SIGKILLed itself at the boundary

        for pid in (before_publication, held_failure, dead_holder):
            self.assertEqual(contract(self.room, pid)["status"], "reaped", pid)

        self.assertEqual(self.room.pids, [])
        self.close_room()
        for pid in (before_publication, held_failure, dead_holder):
            self.assertEqual(self.procs.kills_on(pid), 1, self.procs.ops_on(pid))
            self.assertEqual(self.procs.ops_after_reap(pid), [], self.procs.ops_on(pid))


class ObserverCompletionTests(_Stubbed):
    """The observer leaves the register through the same contract, from `_Boundary.report`."""

    def test_report_completes_the_observer_and_deregisters_it(self) -> None:
        """A real `_Boundary` driven over a real pipe with a FAKE observer pid: the report is
        read to EOF and the pid is completed through the module's contract.  `os.fork` is not
        reachable here -- `observe()` is not called, the registration is made directly, exactly
        as `observe()` makes it."""
        read, write = os.pipe()
        os.write(write, b'{"holder_pid": 1, "target_exists": false}')
        os.close(write)

        boundary = publication._Boundary(self.room, "os51mock")
        boundary.pid = self.procs.spawn(90301)
        boundary._fd = read
        self.room.pids.append(boundary.pid)

        seen = boundary.report()

        self.assertFalse(seen["target_exists"], seen)
        self.assertEqual(getattr(boundary, "reaped", {}).get("status"), "reaped",
                         getattr(boundary, "reaped", "no `reaped` outcome recorded at all"))
        self.assertNotIn(boundary.pid, self.room.pids)
        self.procs.recycle(boundary.pid)
        self.close_room()
        self.assertEqual(self.procs.kills_on(boundary.pid), 1,
                         self.procs.ops_on(boundary.pid))
        self.assertEqual(self.procs.collateral, [], self.procs.events)


if __name__ == "__main__":                              # pragma: no cover
    unittest.main()
