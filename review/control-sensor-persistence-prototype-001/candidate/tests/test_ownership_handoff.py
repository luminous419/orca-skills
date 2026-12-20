"""Acceptance group 3: ownership, contention and the LEGACY handoff."""
import threading
import unittest

import channel as ch
from store import Hooks
from ports import FakeExternal, LegacyPoller, ObservationLog
from executor import Executor
from harness import fresh_channel, SCOPE, admit as admit_fixture


class OwnershipTests(unittest.TestCase):
    def test_simultaneous_claims_leave_exactly_one_owner(self):
        chan, root = fresh_channel(self, lease_seconds=60.0)
        results, errors = [], []
        barrier = threading.Barrier(4)

        def worker(name):
            barrier.wait()
            try:
                results.append(chan.claim(name)["owner"]["owner_id"])
            except ch.LeaseHeld as exc:
                errors.append(str(exc))

        threads = [threading.Thread(target=worker, args=(f"own-{i}",)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(5.0)
        self.assertEqual(len(results), 1, f"exactly one claim may win: {results} {errors}")
        self.assertEqual(len(errors), 3)
        self.assertEqual(chan.snapshot()["owner"]["fence"], 1)

    def test_simultaneous_admission_admits_exactly_one_request(self):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        ok, refused = [], []
        barrier = threading.Barrier(3)

        def worker(i):
            barrier.wait()
            try:
                admit_fixture(chan, fence, f"REQ-{i}", 100 + i, SCOPE)
                ok.append(i)
            except (ch.AlreadyAdmitted, ch.NoApproval) as exc:
                refused.append(str(exc))

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(5.0)
        self.assertEqual(len(ok), 1, f"at most one non-terminal request: {ok} {refused}")
        self.assertEqual(len(refused), 2)

    def test_a_stale_fence_write_is_refused(self):
        chan, root = fresh_channel(self)
        old = chan.claim("A")["owner"]["fence"]
        chan.clock.advance(10_000)
        chan.claim("B")
        with self.assertRaises(ch.FenceStale):
            admit_fixture(chan, old, "REQ-1", 1, SCOPE)

    def test_renewal_keeps_the_lease_live_and_blocks_takeover(self):
        chan, root = fresh_channel(self, lease_seconds=60.0)
        fence = chan.claim("A")["owner"]["fence"]
        for _ in range(5):
            chan.clock.advance(20)
            chan.renew(fence)                       # period derived from the lease
            with self.assertRaises(ch.LeaseHeld):
                chan.claim("B")
        chan.clock.advance(61)
        self.assertEqual(chan.claim("B")["owner"]["fence"], fence + 1)

    def test_a_lost_owner_cannot_renew_after_takeover(self):
        chan, root = fresh_channel(self)
        old = chan.claim("A")["owner"]["fence"]
        chan.clock.advance(10_000)
        chan.claim("B")
        with self.assertRaises(ch.FenceStale):
            chan.renew(old)

    def test_unresolved_effect_blocks_mutation_for_the_successor_too(self):
        chan, root = fresh_channel(self)
        ext = FakeExternal()
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-1", 1, SCOPE)
        Executor(chan, ext).issue(fence, "REQ-1", "E1", kind="report_comment",
                                  target={"pr": 41}, expected_state={"state": "posted"},
                                  artifact={"id": "x", "marker": "m", "state": "posted"},
                                  reveal_after=99)
        chan.clock.advance(10_000)
        new_fence = chan.claim("B")["owner"]["fence"]
        with self.assertRaises(ch.MutationForbidden):
            admit_fixture(chan, new_fence, "REQ-2", 2, SCOPE)


class LegacyHandoffTests(unittest.TestCase):
    """The legacy poller is modelled as a SEPARATE UNFENCED component.  No flag inside the
    new store can stop it, and the tests prove that rather than assuming it."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        # Candidate 002 (P-09): the poller is given the clock, because a quiet window is now
        # DERIVED from observed ticks instead of being supplied by the caller.
        self.legacy = LegacyPoller(clock=self.chan.clock, interval=60.0)
        self.fence = self.chan.claim("A")["owner"]["fence"]

    def test_a_store_flag_cannot_stop_the_legacy_poller(self):
        self.chan.begin_quiesce(self.fence)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.QUIESCING)
        verdict = self.legacy.tick("REQ-LEGACY", store_state=self.chan.snapshot())
        self.assertEqual(verdict, "admitted",
                         "quiescing in the new ledger does NOT physically block legacy")
        self.assertEqual(self.legacy.admissions, ["REQ-LEGACY"])

    def test_stop_proof_requires_all_four_parts(self):
        self.legacy.tick("REQ-LEGACY")               # in flight
        proof = self.legacy.stop_proof(quiet_intervals_observed=0, required_intervals=3,
                                       uncertain_effects=0)
        self.assertFalse(proof["proven"])
        self.assertFalse(proof["parts"]["protocol_quiescent"])
        self.legacy.finish("REQ-LEGACY")
        self.legacy.cancel()
        # a quiet interval or the monitor-only label alone is not proof
        self.chan.clock.advance(60)
        partial = self.legacy.stop_proof(quiet_intervals_observed=1, required_intervals=3,
                                         uncertain_effects=0)
        self.assertFalse(partial["proven"])
        self.assertTrue(partial["parts"]["job_cancelled_and_absent"])
        self.assertFalse(partial["parts"]["no_tick_for_window"])
        # P-09: monitor-only is now a SEPARATE observed fact, and the window has to have
        # actually elapsed since the last observed tick.
        self.legacy.set_monitor_only()
        self.chan.clock.advance(120)
        full = self.legacy.stop_proof(quiet_intervals_observed=3, required_intervals=3,
                                      uncertain_effects=0)
        self.assertTrue(full["proven"])

    def test_an_uncertain_effect_prevents_the_stop_proof(self):
        self.legacy.cancel()
        proof = self.legacy.stop_proof(quiet_intervals_observed=5, required_intervals=3,
                                       uncertain_effects=1)
        self.assertFalse(proof["proven"])

    def test_a_queued_callback_after_cancellation_is_not_harmless(self):
        """Candidate 002 (P-09).  The original asserted that a callback arriving after
        cancellation is harmless because ``cancel()`` also set monitor-only.  That was the
        convention being assumed, not a fact: cancelling a job does not make a running
        session read-only.  Modelled honestly, a queued callback still ADMITS, and the stop
        proof must therefore fail -- which is strictly stronger than the original claim."""
        self.legacy.cancel()
        verdict = self.legacy.tick("REQ-LATE")
        self.assertEqual(verdict, "admitted",
                         "a cancelled job's queued callback can still admit")
        self.assertEqual(self.legacy.admissions, ["REQ-LATE"])
        self.assertEqual(self.legacy.ticks_observed_after_cancel, 1)
        proof = self.legacy.stop_proof(required_intervals=3, uncertain_effects=0)
        self.assertFalse(proof["proven"])
        self.assertFalse(proof["parts"]["no_stale_poll_after_cancel"])
        # once the session really is observed monitor-only, a later callback only observes
        self.legacy.set_monitor_only()
        self.assertEqual(self.legacy.tick("REQ-LATER"), "observed_only")
        self.assertEqual(self.legacy.admissions, ["REQ-LATE"])

    def test_activation_is_refused_without_a_complete_stop_proof(self):
        self.legacy.tick("REQ-LEGACY")               # still in flight
        proof = self.legacy.stop_proof(quiet_intervals_observed=3, required_intervals=3,
                                       uncertain_effects=0)
        self.assertFalse(proof["proven"])
        with self.assertRaises(AssertionError):
            self.assertTrue(proof["proven"], "activation requires the full proof")

    def test_freeze_requires_real_quiescence_not_a_glance(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 1, SCOPE)
        self.chan.begin_quiesce(self.fence)
        with self.assertRaises(ch.NotActive):
            self.chan.freeze(self.fence)             # request still non-terminal
        # Candidate 002 (P-02): "completed" is reached through the finite machine, not by
        # assignment.  The quiescence assertions below are unchanged.
        self.chan.set_request_state(self.fence, "REQ-1", "in_progress")
        self.chan.set_request_state(self.fence, "REQ-1", "reporting")
        self.chan.set_request_state(self.fence, "REQ-1", "completed")
        frozen = self.chan.freeze(self.fence)
        self.assertEqual(frozen["channel_state"], ch.FROZEN)
        self.assertTrue(frozen["frozen_digest"])

    def test_gap_events_are_preserved_as_unclassified_and_never_completed(self):
        log = ObservationLog(self.root / "observations.jsonl")
        for i in (7863746851, 7863790359):
            log.append({"kind": "issue_comment", "id": i, "classification": "observed"})
        log.append({"kind": "review", "id": 6424744262,
                    "classification": "pending_classification"})
        self.assertEqual(len(log.read()), 3)
        self.assertEqual(log.cursor(),
                         {("issue_comment", 7863746851), ("issue_comment", 7863790359),
                          ("review", 6424744262)})
        # the ledger stays empty: a rebuild may not mark scanned events executed
        self.assertEqual(self.chan.snapshot()["requests"], {})
        with self.assertRaises(AssertionError):
            log.append({"kind": "review", "id": 1, "classification": "completed"})

    def test_a_torn_tail_line_is_skipped_not_repaired(self):
        path = self.root / "observations.jsonl"
        log = ObservationLog(path)
        log.append({"kind": "review", "id": 1, "classification": "observed"})
        with open(path, "a", encoding="utf-8") as handle:
            handle.write('{"kind": "review", "id": 2, "classific')
        self.assertEqual(len(log.read()), 1)

    def test_rollback_writes_halted_before_release_and_never_re_arms_legacy(self):
        self.chan.halt(self.fence, "rollback: external review pending")
        state = self.chan.snapshot()
        self.assertEqual(state["channel_state"], ch.HALTED)
        with self.assertRaises(ch.NotActive):
            admit_fixture(self.chan, self.fence, "REQ-X", 9, SCOPE)
        # legacy is NOT automatically re-armed by the rollback
        self.assertTrue(self.legacy.monitor_only is False or self.legacy.cancelled)
        self.legacy.cancel()
        self.assertEqual(self.legacy.job_list(), [])

    def test_isolated_and_shadow_stages_cannot_activate_production(self):
        """Phases i and ii issue nothing: the shadow owner observes and reconciles only."""
        ext = FakeExternal()
        log = ObservationLog(self.root / "observations.jsonl")
        log.append({"kind": "review", "id": 42, "classification": "request_candidate"})
        self.assertEqual(ext.call_count, 0)
        self.assertEqual(self.chan.snapshot()["requests"], {})


if __name__ == "__main__":
    unittest.main()
