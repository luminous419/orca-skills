"""Regression group 5: the ten counterexamples the independent review reproduced.

Every test in this module is a COUNTEREXAMPLE first and a regression second.  Each one is
written against the call surface that the ORIGINAL snapshot already exposes, so it can be
run unchanged against both trees:

    PYTHONPATH=<original>/src:<candidate>/tests  -> the pre-fix failures (evidence)
    PYTHONPATH=<candidate>/src:<candidate>/tests -> the corrections (regression)

Nothing here contacts a network, a credential or a real service; the "external system" is
the in-memory fake, and every process/power-loss condition is an injected hook, never an
induced crash.
"""
import json
import os
import threading
import unittest
from pathlib import Path

import authority as auth_mod
import channel as ch
from executor import Executor
from ports import TrustedObserver, FakeExternal, LegacyPoller
from store import FileCriticalSection, LockTimeout
import store as store_mod
from harness import (fresh_channel, admit as admit_fixture, trusted_observer,
                     attested)

MAIN = "7be8828cc697d5dc702cd30488dd3df2489f24a4"

VERIFY_SCOPE = {"type": "VERIFY_ONLY", "expected_main_sha": MAIN, "sha": MAIN,
                "stop_after_report": True}
DEV_SCOPE = {"type": "BOUNDED_DIRECT_DEVELOPMENT", "expected_main_sha": MAIN, "sha": MAIN,
             "stop_after_report": True}


def refusals():
    """Every refusal class that a corrected tree may raise for an unsafe request.

    Collected by name so the module imports cleanly against the original tree, where the
    newer classes do not exist yet.
    """
    names = ("MutationForbidden", "OutOfScope", "InvalidTransition", "IdentityReused",
             "ConflictUnresolved", "LeaseExpired", "FenceStale", "AlreadyAdmitted",
             "NotActive")
    found = [getattr(ch, n) for n in names if hasattr(ch, n)]
    for extra in ("DispatchRefused",):
        try:
            import executor as ex_mod
            if hasattr(ex_mod, extra):
                found.append(getattr(ex_mod, extra))
        except Exception:                       # pragma: no cover - import always succeeds
            pass
    found.append(auth_mod.NotAuthorized)
    return tuple(found)


def store_refusals():
    names = ("RecoveryRequired", "StateLost", "Corrupt", "DurabilityUncertain",
             "LineageBroken", "StoreError")
    return tuple(getattr(store_mod, n) for n in names if hasattr(store_mod, n))


def walk_to_completed(chan, fence, request_id):
    """Drive a request to a terminal state through whatever machine the tree enforces."""
    for value in ("in_progress", "reporting", "completed"):
        try:
            chan.set_request_state(fence, request_id, value)
        except Exception:                       # original accepts the direct assignment
            chan.set_request_state(fence, request_id, "completed")
            return
    return


def _observer(chan, ext):
    """A trusted observation source for this channel (R-02).

    Evidence is only evidence if an independently trusted observer attests to it; the submit
    adapter can never do that for its own results.
    """
    trusted_observer(chan)
    return TrustedObserver(ext)


def _attempt(chan, request_id, effect_id):
    eff = chan.snapshot()["requests"][request_id]["effects"][effect_id]
    return eff.get("marked_attempt_id", eff.get("attempt_id"))


def reconcile_if_gated(chan):
    """Clear an interruption gate, when the tree has one, with a complete human record."""
    doc = chan.doc
    if hasattr(doc, "pending_marker") and doc.pending_marker() is not None:
        from harness import clear_gate
        clear_gate(chan)


class P01AuthorityBindingTests(unittest.TestCase):
    """P-01: the request type must bind to the ledger and gate every effect."""

    def test_verify_only_request_cannot_merge_an_unrelated_pr(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        ext = FakeExternal()
        admit_fixture(chan, fence, "REQ-V", 5001, VERIFY_SCOPE)
        with self.assertRaises(refusals()):
            Executor(chan, ext, observer=_observer(chan, ext)).issue(
                fence, "REQ-V", "E-MERGE", kind="merge", target={"pr": 999},
                expected_state={"state": "merged", "marker": "m-merge"},
                artifact={"id": "merge-1", "marker": "m-merge", "state": "merged"})
        self.assertEqual(ext.call_count, 0,
                         "a VERIFY_ONLY request must never reach a merge call")

    def test_an_authorization_cannot_be_minted_by_a_caller(self):
        with self.assertRaises(auth_mod.NotAuthorized):
            auth_mod.Authorization(request_id="REQ-X", source_review_id=1,
                                   type="MERGE_ONLY", scope=dict(DEV_SCOPE))

    def test_same_login_prose_alone_does_not_authorize(self):
        candidate = {"request_id": "REQ-P", "source_review_id": 7001, "type": "MERGE_ONLY",
                     "author_login": "luminous419",
                     "scope": {"expected_main_sha": MAIN, "stop_after_report": True}}
        with self.assertRaises(auth_mod.NotAuthorized):
            auth_mod.authorize(candidate, expected_main_sha=MAIN)


class P02RequestStateMachineTests(unittest.TestCase):
    """P-02: finite transitions, immutable terminal states, no late effects."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()
        admit_fixture(self.chan, self.fence, "REQ-1", 6001, DEV_SCOPE)

    def test_claimed_cannot_jump_straight_to_completed(self):
        with self.assertRaises(refusals()):
            self.chan.set_request_state(self.fence, "REQ-1", "completed")

    def test_no_effect_may_be_issued_after_the_request_completed(self):
        walk_to_completed(self.chan, self.fence, "REQ-1")
        self.assertIn(self.chan.snapshot()["requests"]["REQ-1"]["state"],
                      ch.TERMINAL_REQUEST_STATES)
        with self.assertRaises(refusals()):
            Executor(self.chan, self.ext, observer=_observer(self.chan, self.ext)).issue(
                self.fence, "REQ-1", "E-LATE", kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "late"},
                artifact={"id": "late-1", "marker": "late", "state": "posted"})
        self.assertEqual(self.ext.call_count, 0, "no effect after a terminal request")

    def test_a_terminal_state_is_immutable(self):
        walk_to_completed(self.chan, self.fence, "REQ-1")
        with self.assertRaises(refusals()):
            self.chan.set_request_state(self.fence, "REQ-1", "in_progress")

    def test_a_request_with_an_unresolved_effect_cannot_be_completed(self):
        Executor(self.chan, self.ext, observer=_observer(self.chan, self.ext)).issue(
            self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
            expected_state={"state": "posted", "marker": "m1"},
            artifact={"id": "c1", "marker": "m1", "state": "posted"}, reveal_after=99)
        with self.assertRaises(refusals()):
            walk_to_completed(self.chan, self.fence, "REQ-1")
        self.assertNotIn(self.chan.snapshot()["requests"]["REQ-1"]["state"],
                         ch.TERMINAL_REQUEST_STATES)


class P03SourceIdentityTests(unittest.TestCase):
    """P-03: one source review authorises exactly one request, in both directions."""

    def test_the_same_review_cannot_authorize_a_second_request_id(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-1", 6428711663, DEV_SCOPE)
        walk_to_completed(chan, fence, "REQ-1")
        with self.assertRaises(refusals()):
            admit_fixture(chan, fence, "REQ-2", 6428711663, DEV_SCOPE)
        self.assertNotIn("REQ-2", chan.snapshot()["requests"])


class P04ProbeEvidenceTests(unittest.TestCase):
    """P-04: confirmation needs complete, attributable, matching evidence."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()
        admit_fixture(self.chan, self.fence, "REQ-1", 6101, DEV_SCOPE)
        Executor(self.chan, self.ext, observer=_observer(self.chan, self.ext)).issue(
            self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
            expected_state={"state": "posted", "marker": "m-e1"},
            artifact={"id": "c1", "marker": "m-e1", "state": "posted"}, reveal_after=99)

    def _effect(self):
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]

    def test_a_foreign_artifact_with_the_right_state_does_not_confirm(self):
        self.chan.record_probe(self.fence, "REQ-1", "E1", {
            "complete": True, "marker": "m-e1", "source": "fake_external.probe",
            "found": [{"id": "other", "marker": "SOMEONE-ELSE", "state": "posted",
                       "pr": 999, "kind": "report_comment"}]})
        self.assertNotEqual(self._effect()["outcome"], ch.CONFIRMED)

    def test_an_incomplete_listing_never_confirms(self):
        self.chan.record_probe(self.fence, "REQ-1", "E1", {
            "complete": False, "marker": "m-e1", "source": "fake_external.probe",
            "found": [{"id": "c1", "marker": "m-e1", "state": "posted", "pr": 41,
                       "kind": "report_comment"}]})
        self.assertNotEqual(self._effect()["outcome"], ch.CONFIRMED)

    def test_a_probe_for_the_wrong_marker_never_confirms(self):
        self.chan.record_probe(self.fence, "REQ-1", "E1", {
            "complete": True, "marker": "a-different-question",
            "source": "fake_external.probe",
            "found": [{"id": "c1", "marker": "m-e1", "state": "posted", "pr": 41,
                       "kind": "report_comment"}]})
        self.assertNotEqual(self._effect()["outcome"], ch.CONFIRMED)


class P05StickyConflictTests(unittest.TestCase):
    """P-05: a conflict persists until a human reconciles it."""

    def test_a_later_single_positive_result_does_not_clear_a_conflict(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        ext = FakeExternal()
        admit_fixture(chan, fence, "REQ-1", 6201, DEV_SCOPE)
        ex = Executor(chan, ext, observer=_observer(chan, ext))
        ex.issue(fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted", "marker": "m-dup"},
                 artifact={"id": "c1", "marker": "m-dup", "state": "posted"},
                 duplicate=True)
        ex.probe_once(fence, "REQ-1", "E1", "m-dup")
        self.assertEqual(chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
                         ch.CONFLICTING)
        # a later probe that happens to see exactly one artifact must NOT clear it
        chan.record_probe(fence, "REQ-1", "E1", attested(
            "m-dup", [{"id": "c1", "marker": "m-dup", "state": "posted", "pr": 41,
                       "kind": "report_comment",
                       "attempt_id": _attempt(chan, "REQ-1", "E1")}]),
            owner_token=chan.held_token)
        state = chan.snapshot()
        self.assertEqual(state["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
                         ch.CONFLICTING, "a conflict is not cleared by a cleaner look")
        self.assertEqual(state["channel_state"], ch.HALTED_UNKNOWN_EFFECT)

    def test_no_fresh_mutation_while_a_conflict_stands(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        ext = FakeExternal()
        admit_fixture(chan, fence, "REQ-1", 6202, DEV_SCOPE)
        ex = Executor(chan, ext, observer=_observer(chan, ext))
        ex.issue(fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted", "marker": "m-dup"},
                 artifact={"id": "c1", "marker": "m-dup", "state": "posted"},
                 duplicate=True)
        ex.probe_once(fence, "REQ-1", "E1", "m-dup")
        chan.record_probe(fence, "REQ-1", "E1", attested(
            "m-dup", [{"id": "c1", "marker": "m-dup", "state": "posted", "pr": 41,
                       "kind": "report_comment",
                       "attempt_id": _attempt(chan, "REQ-1", "E1")}]),
            owner_token=chan.held_token)
        with self.assertRaises(refusals()):
            ex.issue(fence, "REQ-1", "E2", kind="report_comment", target={"pr": 41},
                     expected_state={"state": "posted", "marker": "m-second"},
                     artifact={"id": "c2", "marker": "m-second", "state": "posted"})
        self.assertEqual(ext.call_count, 1)


class P06RecoveryGateTests(unittest.TestCase):
    """P-06: an interrupted durable write gates the store across restarts."""

    @staticmethod
    def _fail_nth_dir_sync(n):
        counter = {"n": 0}

        def hook(directory):
            counter["n"] += 1
            if counter["n"] == n:
                raise OSError("EIO")
            fd = os.open(str(directory), os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        return hook

    def test_a_halt_that_cannot_be_persisted_blocks_every_later_owner(self):
        from store import Hooks
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = self._fail_nth_dir_sync(1)      # the prior-generation sync
        with self.assertRaises(store_refusals()):
            chan.halt(fence, "rollback")
        hooks.fsync_dir = None
        reopened = fresh_channel(self, root=root, reuse=True)
        # the whole point: a NEW process with a NEW lease must not be able to proceed
        with self.assertRaises(store_refusals()):
            reopened.snapshot()
        with self.assertRaises(store_refusals()):
            reopened.claim("B")
        with self.assertRaises(Exception):
            reopened.admit(1, "REQ-AFTER-HALT", 6301, scope=DEV_SCOPE)

    def test_an_ambiguous_write_is_not_cleared_by_time_or_a_retry(self):
        from store import Hooks
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = self._fail_nth_dir_sync(2)      # current visible, sync failed
        with self.assertRaises(store_refusals()):
            admit_fixture(chan, fence, "REQ-1", 6302, DEV_SCOPE)
        hooks.fsync_dir = None
        chan.clock.advance(100000)
        with self.assertRaises(store_refusals()):
            chan.snapshot()                               # time does not clear it
        with self.assertRaises(store_refusals()):
            admit_fixture(chan, fence, "REQ-1", 6302, DEV_SCOPE)   # nor does a retry


class P07StateLossTests(unittest.TestCase):
    """P-07: deleting the state is a loss, never a fresh start, and never a replay."""

    def test_deleting_the_state_does_not_reset_the_fence_or_readmit_an_old_request(self):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-OLD", 6401, DEV_SCOPE)
        walk_to_completed(chan, fence, "REQ-OLD")
        high_fence = chan.snapshot()["owner"]["fence"]
        (root / "state.json").unlink()
        (root / "state.prev.json").unlink()
        reopened = fresh_channel(self, root=root, reuse=True)
        with self.assertRaises(store_refusals()):
            reopened.initialize("luminous419/orca-skills", 41)
        recovered = reopened.reinitialize_after_loss(
            "luminous419/orca-skills", 41,
            reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                            "evidence": "PR #41 report comments",
                            "reconciled_requests": [
                                {"request_id": "REQ-OLD", "source_review_id": 6401,
                                 "final_state": "completed",
                                 "evidence": "PR #41 report comment 0000"}]})
        self.assertGreaterEqual(int(recovered["owner"]["fence"]), int(high_fence),
                                "a fence is never reused after a loss")
        new_fence = reopened.claim("B")["owner"]["fence"]
        self.assertGreater(new_fence, high_fence)
        with self.assertRaises(refusals()):
            admit_fixture(reopened, new_fence, "REQ-OLD", 6401, DEV_SCOPE)

    def test_a_missing_previous_of_an_established_store_does_not_validate(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        (root / "state.prev.json").unlink()
        with self.assertRaises(store_refusals()):
            chan.snapshot()


class P08LeaseAuthorityTests(unittest.TestCase):
    """P-08: a matching fence is not authority; the lease must be live."""

    def test_an_expired_owner_cannot_admit_even_without_a_replacement(self):
        chan, _ = fresh_channel(self, lease_seconds=60.0)
        fence = chan.claim("A")["owner"]["fence"]
        chan.clock.advance(10_000)                 # lease lapses, nobody takes over
        with self.assertRaises(refusals()):
            admit_fixture(chan, fence, "REQ-1", 6501, DEV_SCOPE)
        self.assertEqual(chan.snapshot()["requests"], {})

    def test_an_expired_owner_cannot_renew_itself_back_to_authority(self):
        chan, _ = fresh_channel(self, lease_seconds=60.0)
        fence = chan.claim("A")["owner"]["fence"]
        chan.clock.advance(10_000)
        with self.assertRaises(refusals()):
            chan.renew(fence)

    def test_an_expired_owner_cannot_issue_an_effect(self):
        chan, _ = fresh_channel(self, lease_seconds=60.0)
        fence = chan.claim("A")["owner"]["fence"]
        ext = FakeExternal()
        admit_fixture(chan, fence, "REQ-1", 6502, DEV_SCOPE)
        chan.clock.advance(10_000)
        with self.assertRaises(refusals()):
            Executor(chan, ext, observer=_observer(chan, ext)).issue(
                fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m1"},
                artifact={"id": "c1", "marker": "m1", "state": "posted"})
        self.assertEqual(ext.call_count, 0)

    def test_supplement_two_file_descriptions_really_contend_for_the_lock(self):
        """Supplementary, not a counterexample: genuine flock contention between two
        independent file descriptions, which is what a second process would hold.  It is
        expected to pass on BOTH trees and is reported as a supplement."""
        chan, root = fresh_channel(self)
        first = FileCriticalSection(root / "state.json", timeout=0.05)
        second = FileCriticalSection(root / "state.json", timeout=0.05)
        held = threading.Event()
        done = threading.Event()

        def hold():
            with first.locked():
                held.set()
                done.wait(2.0)

        thread = threading.Thread(target=hold)
        thread.start()
        try:
            self.assertTrue(held.wait(2.0))
            with self.assertRaises(LockTimeout):
                with second.locked():
                    pass
        finally:
            done.set()
            thread.join(3.0)


class P09StopProofTests(unittest.TestCase):
    """P-09: the legacy stop proof must be observed, not asserted."""

    def test_a_queued_callback_prevents_the_stop_proof(self):
        legacy = LegacyPoller()
        legacy.cancel()
        legacy.queued_callbacks = 1
        proof = legacy.stop_proof(quiet_intervals_observed=5, required_intervals=3,
                                  uncertain_effects=0)
        self.assertFalse(proof["proven"],
                         "a queued callback is in-flight work, not a harmless label")

    def test_cancelling_the_job_does_not_by_itself_make_the_session_monitor_only(self):
        legacy = LegacyPoller()
        legacy.cancel()
        self.assertFalse(legacy.monitor_only,
                         "monitor-only is a separate observed fact, not a side effect")

    def test_a_caller_cannot_supply_a_quiet_window_it_did_not_observe(self):
        legacy = LegacyPoller()
        legacy.cancel()
        legacy.set_monitor_only() if hasattr(legacy, "set_monitor_only") else None
        proof = legacy.stop_proof(quiet_intervals_observed=99, required_intervals=3,
                                  uncertain_effects=0)
        self.assertFalse(proof["proven"],
                         "no tick was ever observed, so no quiet window can be proven")


class P10CanonicalEffectTests(unittest.TestCase):
    """P-10: the identity of an effect is what it does, not what the caller calls it."""

    def test_a_renamed_effect_does_not_buy_a_second_dispatch(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        ext = FakeExternal()
        admit_fixture(chan, fence, "REQ-1", 6601, DEV_SCOPE)
        ex = Executor(chan, ext, observer=_observer(chan, ext))
        target = {"pr": 41}
        expected = {"state": "posted", "marker": "REPORT_ONLY / REQ-1"}
        ex.issue(fence, "REQ-1", "E1", kind="report_comment", target=target,
                 expected_state=expected,
                 artifact={"id": "c1", "marker": "REPORT_ONLY / REQ-1", "state": "posted"})
        ex.probe_once(fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        self.assertEqual(chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
                         ch.CONFIRMED)
        with self.assertRaises(refusals()):
            ex.issue(fence, "REQ-1", "E2", kind="report_comment", target=target,
                     expected_state=expected,
                     artifact={"id": "c2", "marker": "REPORT_ONLY / REQ-1",
                               "state": "posted"})
        self.assertEqual(ext.call_count, 1,
                         "the same logical report must not be posted twice")
        self.assertEqual(len([a for a in ext.artifacts
                              if a.get("marker") == "REPORT_ONLY / REQ-1"]), 1)

    def test_an_uncertain_effect_cannot_be_reissued_under_a_new_name(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        ext = FakeExternal()
        admit_fixture(chan, fence, "REQ-1", 6602, DEV_SCOPE)
        ex = Executor(chan, ext, observer=_observer(chan, ext))
        target = {"pr": 41}
        expected = {"state": "posted", "marker": "m-unc"}
        ex.issue(fence, "REQ-1", "E1", kind="report_comment", target=target,
                 expected_state=expected,
                 artifact={"id": "c1", "marker": "m-unc", "state": "posted"},
                 reveal_after=99)
        with self.assertRaises(refusals()):
            ex.issue(fence, "REQ-1", "E1-RETRY", kind="report_comment", target=target,
                     expected_state=expected,
                     artifact={"id": "c1b", "marker": "m-unc", "state": "posted"})
        self.assertEqual(ext.call_count, 1)


if __name__ == "__main__":
    unittest.main()
