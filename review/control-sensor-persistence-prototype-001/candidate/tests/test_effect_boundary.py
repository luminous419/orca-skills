"""Acceptance group 1: the effect boundary.  Every case is a named counterexample."""
import threading
import unittest

import channel as ch
from store import DurableDocument, Hooks
from ports import FakeExternal, Barrier, DefinitiveRejection, TrustedObserver
from executor import Executor, PAUSE_BEFORE_MARKER, PAUSE_AFTER_MARKER, StaleOwnerStopped
from harness import (fresh_channel, SCOPE, MAIN_SHA, admit as admit_fixture,
                     trusted_observer, OBSERVER_ID, reissue as reissue_auth,
                     canonical_key_of)


class EffectBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        # R-02: evidence must come from an independently trusted observer, never from the
        # submit adapter's own assertions.  The observer reads the same table but is a
        # different component with its own identity and attestation.
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        owner = self.chan.claim("owner-A")["owner"]
        self.fence = owner["fence"]
        # R-05: a restarted owner authenticates with the lease token it persisted.  A fence
        # alone is not authentication, so every reopened-channel call below presents it.
        self.token = owner["lease_token"]
        admit_fixture(self.chan, self.fence, "REQ-1", 111, SCOPE)

    def _executor(self, chan=None, **kw):
        target = chan if chan is not None else self.chan
        if chan is not None:
            trusted_observer(target)
            target.held_token = self.token          # the same owner, restarted
        return Executor(target, self.ext, observer=self.observer, **kw)

    def _artifact(self, marker="REPORT_ONLY / REQ-1", state="posted", ident="c1"):
        return {"id": ident, "marker": marker, "state": state}

    # --- the two distinct stale-owner pauses ------------------------------
    def test_stale_owner_paused_before_the_marker_never_calls(self):
        bar = Barrier()
        ex = self._executor(barriers={PAUSE_BEFORE_MARKER: bar})
        err = {}

        def run():
            try:
                ex.issue(self.fence, "REQ-1", "E1", kind="report_comment",
                         target={"pr": 41}, expected_state={"state": "posted"},
                         artifact=self._artifact())
            except BaseException as exc:            # noqa: BLE001 - recorded for the assert
                err["exc"] = exc

        thread = threading.Thread(target=run); thread.start()
        self.assertTrue(bar.reached.wait(2.0))
        # it stays paused long enough for its own lease to lapse, then a second session
        # takes the channel over.  Takeover is refused while the lease is still live.
        with self.assertRaises(ch.LeaseHeld):
            self.chan.claim("owner-B")
        self.chan.clock.advance(10_000)
        new_fence = self.chan.claim("owner-B")["owner"]["fence"]
        self.assertGreater(new_fence, self.fence)
        bar.open(); thread.join(5.0)
        self.assertIsInstance(err.get("exc"), StaleOwnerStopped)
        self.assertEqual(self.ext.call_count, 0, "a stale owner must not call at all")
        eff = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertFalse(eff["issue_attempted"])
        self.assertEqual(eff["outcome"], ch.PENDING)
        # and only this position can be proven not-issued
        self.chan.record_not_issued(new_fence, "REQ-1", "E1")
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.NOT_ISSUED_PROVEN)

    def test_stale_owner_paused_after_the_marker_is_uncertain_not_absent(self):
        bar = Barrier()
        ex = self._executor(barriers={PAUSE_AFTER_MARKER: bar})
        done = {}

        def run():
            try:
                done["id"] = ex.issue(self.fence, "REQ-1", "E1", kind="report_comment",
                                      target={"pr": 41},
                                      expected_state={"state": "posted"},
                                      artifact=self._artifact())
            except BaseException as exc:            # noqa: BLE001
                done["exc"] = exc

        thread = threading.Thread(target=run); thread.start()
        self.assertTrue(bar.reached.wait(2.0))
        state = self.chan.snapshot()
        eff = state["requests"]["REQ-1"]["effects"]["E1"]
        self.assertTrue(eff["issue_attempted"])
        self.assertEqual(eff["outcome"], ch.ISSUED_OR_UNCERTAIN)
        self.assertEqual(state["channel_state"], ch.HALTED_UNKNOWN_EFFECT)
        # the local checkpoint does NOT remove this window: the call still happens
        bar.open(); thread.join(5.0)
        self.assertEqual(self.ext.call_count, 1)
        # and not-issued can never be claimed here
        with self.assertRaises(ch.MutationForbidden):
            self.chan.record_not_issued(self.fence, "REQ-1", "E1")

    # --- crash positions ---------------------------------------------------
    def test_crash_before_issue_is_the_only_provable_absence(self):
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41}, expected_state={"state": "posted"})
        # simulate process death here: nothing else runs
        reloaded = fresh_channel(self, root=self.root, reuse=True)
        eff = reloaded.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertFalse(eff["issue_attempted"])
        reloaded.record_not_issued(self.fence, "REQ-1", "E1",
                                   owner_token=self.token)
        self.assertEqual(self.ext.call_count, 0)

    def test_crash_after_issue_before_ledger_write_reconciles_without_reissue(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"}, artifact=self._artifact())
        self.assertEqual(self.ext.call_count, 1)
        reloaded = fresh_channel(self, root=self.root, reuse=True)
        self.assertEqual(
            reloaded.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.ISSUED_OR_UNCERTAIN)
        ex2 = self._executor(reloaded)
        ex2.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        self.assertEqual(
            reloaded.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"], ch.CONFIRMED)
        self.assertEqual(self.ext.call_count, 1, "reconciliation must not re-issue")

    # --- delayed completion after negative probes --------------------------
    def test_three_negative_probes_then_late_completion(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"}, artifact=self._artifact(),
                 reveal_after=4)
        for _ in range(3):
            res = ex.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
            self.assertEqual(res["observation"]["found"], [])
            self.assertEqual(
                self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
                ch.ISSUED_OR_UNCERTAIN, "a negative probe must never promote to absent")
        ex.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"], ch.CONFIRMED)
        self.assertEqual(self.ext.call_count, 1)

    def test_elapsed_time_and_negative_lookup_and_approval_alone_cannot_clear_unknown(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"}, artifact=self._artifact(),
                 reveal_after=99)
        for _ in range(5):
            ex.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        self.chan.clock.advance(100000)                       # mere elapsed time
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)
        with self.assertRaises(ch.MutationForbidden):          # "human approval alone"
            self.chan.record_intent(self.fence, "REQ-1", "E2", kind="report_comment",
                                    target={"pr": 41}, expected_state={"state": "posted"})

    # --- rejection vs unknown ----------------------------------------------
    def test_definitive_rejection_allows_a_fresh_effect(self):
        """Candidate 004 (R-02) strengthens this case rather than changing its point.

        The original accepted the ADAPTER's own exception text as a terminal outcome.  An
        adapter is untrusted, so its claim alone no longer ends an effect: the attempt stays
        uncertain and halted until an authenticated owner records the rejection with a
        contract the ledger recognises AND an independently observed complete listing showing
        that nothing of this exact attempt exists.  Only then is a fresh effect legal, which
        is what this test was always about.
        """
        self.ext.reject_next = "merge refused: head no longer matches"
        ex = self._executor()
        with self.assertRaises(DefinitiveRejection):
            ex.issue(self.fence, "REQ-1", "E1", kind="pr_merge", target={"pr": 42},
                     preconditions={"head_sha": MAIN_SHA},
                     expected_state={"state": "merged"}, artifact=self._artifact())
        eff = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertEqual(eff["outcome"], ch.ISSUED_OR_UNCERTAIN,
                         "an adapter's claim is not by itself a terminal outcome")
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)
        attempt = eff["marked_attempt_id"]
        observation = ex.probe_once(self.fence, "REQ-1", "E1",
                                    "REPORT_ONLY / REQ-1")["observation"]
        self.chan.record_definitive_rejection(
            self.fence, "REQ-1", "E1", contract="merge refused: head no longer matches",
            evidence={"contract_id": "no_deferred_completion", "attempt_id": attempt,
                      "probe_ref": observation["attestation"]},
            owner_token=self.token)
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.DEFINITIVELY_REJECTED)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.ACTIVE)
        # Candidate 005 (IR-006): a terminal failure is not itself permission for another
        # attempt.  A fresh one needs its own attempt-specific authorization, resolved from
        # the trusted record source -- which is what this test now exercises before the
        # reissue it always asserted.
        fresh = reissue_auth(self.chan, "REQ-1", "E1",
                             canonical_key_of(self.chan, "REQ-1", "E1"), 1)
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="pr_merge",
                                target={"pr": 42}, expected_state={"state": "merged"},
                                preconditions={"head_sha": MAIN_SHA},
                                reissue=fresh, owner_token=self.token)
        eff = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertEqual(len(eff["attempt_history"]), 1,
                         "the previous attempt and its evidence are preserved")
        self.assertEqual(eff["attempt_history"][0]["outcome"], ch.DEFINITIVELY_REJECTED)

    def test_conflicting_positive_results_halt(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"}, artifact=self._artifact(),
                 duplicate=True)
        ex.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        eff = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertEqual(eff["outcome"], ch.CONFLICTING)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)

    def test_mismatched_positive_result_is_conflicting_not_confirmed(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="pr_merge", target={"pr": 42},
                 preconditions={"head_sha": MAIN_SHA},
                 expected_state={"state": "merged"},
                 artifact=self._artifact(marker="m", state="closed_without_merge"))
        ex.probe_once(self.fence, "REQ-1", "E1", "m")
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"], ch.CONFLICTING)

    # --- replacement executor ----------------------------------------------
    def test_a_replacement_owner_cannot_mutate_while_an_effect_is_uncertain(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"}, artifact=self._artifact(),
                 reveal_after=99)
        self.chan.clock.advance(10_000)                      # lease lapses
        new_fence = self.chan.claim("owner-B")["owner"]["fence"]
        self.assertGreater(new_fence, self.fence)
        with self.assertRaises(ch.MutationForbidden):
            self.chan.record_intent(new_fence, "REQ-1", "E2", kind="report_comment",
                                    target={"pr": 41}, expected_state={"state": "posted"})
        self.assertEqual(self.ext.call_count, 1, "no replacement mutation")
        # observation is still permitted
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)

    def test_no_status_report_effect_without_authorization_while_halted(self):
        ex = self._executor()
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"}, artifact=self._artifact(),
                 reveal_after=99)
        with self.assertRaises(ch.MutationForbidden):
            ex.issue(self.fence, "REQ-1", "STATUS", kind="report_comment",
                     target={"pr": 41}, expected_state={"state": "posted"},
                     artifact=self._artifact(ident="status"))
        self.assertEqual(self.ext.call_count, 1)


if __name__ == "__main__":
    unittest.main()
