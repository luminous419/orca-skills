"""Integrated correction 003 -- group C: the safety gate (R-03) and recovery identity (R-04).

Crash and power-loss conditions are INJECTED SYSCALL FAILURES against the fake store.  No
real crash or power loss is induced, no device-level durability is claimed, and the cases
that leave no persistent trace at all are asserted as exactly that: undetectable, with the
current process stopping rather than pretending to recover.
"""
import json
import unittest

import channel as ch
import store as store_mod
from store import DurableDocument, Hooks, DurabilityUncertain, RecoveryRequired, StoreError
from harness import (fresh_channel, admit as admit_fixture, SCOPE, clear_gate,
                     recovery_record)

FIXTURE_SCOPE = dict(SCOPE)


def refusal(case, exc_type, fragment, fn, *args, **kw):
    with case.assertRaises(exc_type) as ctx:
        fn(*args, **kw)
    case.assertIn(fragment, str(ctx.exception))
    return ctx.exception


def fail_dir_sync_on_call(n):
    state = {"calls": 0}

    def hook(path):
        state["calls"] += 1
        if state["calls"] == n:
            raise OSError(5, "injected directory sync failure")
    return hook


class C1SafetyGateTests(unittest.TestCase):
    """N10, T-N11: an unfulfilled safety transition is never laundered."""

    def _halt_that_fails(self, which_call=2):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = fail_dir_sync_on_call(which_call)
        with self.assertRaises(DurabilityUncertain):
            chan.halt(fence, "fail closed now")
        hooks.fsync_dir = None
        return chan, root, fence

    def test_n10_accept_current_state_cannot_clear_a_safety_gate(self):
        chan, root, _ = self._halt_that_fails()
        marker = chan.doc.pending_marker()
        self.assertTrue(marker["safety_transition"])
        refusal(self, RecoveryRequired, "SAFETY_GATE_NOT_LAUNDERABLE",
                chan.doc.reconcile_pending,
                reconciliation={"decided_by": "user",
                                "decision": "accept_current_state",
                                "evidence": "looks fine"},
                authenticated_by="user")
        self.assertIsNotNone(chan.doc.pending_marker(), "the gate is still armed")

    def test_an_unauthenticated_caller_cannot_clear_any_gate(self):
        chan, root, _ = self._halt_that_fails()
        refusal(self, RecoveryRequired, "RECOVERY_NOT_AUTHENTICATED",
                chan.doc.reconcile_pending,
                reconciliation=recovery_record(chan.doc, "verified_outcome"))
        self.assertIsNotNone(chan.doc.pending_marker())

    def test_verified_outcome_must_cite_the_exact_generation(self):
        chan, root, _ = self._halt_that_fails()
        record = recovery_record(chan.doc, "verified_outcome")
        record["evidence"]["generation"] = 999
        refusal(self, RecoveryRequired, "RECOVERY_GENERATION_MISMATCH",
                chan.doc.reconcile_pending, reconciliation=record,
                authenticated_by="user")

    def test_verified_outcome_must_cite_the_exact_document_digest(self):
        chan, root, _ = self._halt_that_fails()
        record = recovery_record(chan.doc, "verified_outcome")
        record["evidence"]["marker_digest"] = "0" * 16
        refusal(self, RecoveryRequired, "RECOVERY_MARKER_DIGEST_MISMATCH",
                chan.doc.reconcile_pending, reconciliation=record,
                authenticated_by="user")

    def test_verified_outcome_must_observe_the_safe_state_not_the_permissive_one(self):
        chan, root, _ = self._halt_that_fails()
        record = recovery_record(chan.doc, "verified_outcome")
        record["evidence"]["observed_channel_state"] = ch.ACTIVE
        refusal(self, RecoveryRequired, "RECOVERY_STATE_NOT_THE_SAFE_ONE",
                chan.doc.reconcile_pending, reconciliation=record,
                authenticated_by="user")

    def test_accept_and_remain_halted_commits_the_safe_state_before_clearing(self):
        """The safe state is a durable generation, so a reopened store cannot come back
        permissive even though the original halt write was interrupted."""
        chan, root, _ = self._halt_that_fails()
        before = chan.doc.read_unverified_current()["generation"]
        chan.reconcile_recovery(
            reconciliation=recovery_record(chan.doc, "accept_and_remain_halted"),
            authenticated_by="user (terminal session)")
        self.assertIsNone(chan.doc.pending_marker())
        reopened = fresh_channel(self, root=root, reuse=True)
        state = reopened.snapshot()
        self.assertEqual(state["channel_state"], ch.HALTED)
        self.assertGreater(state["generation"], before)
        self.assertEqual(state["recovered_by"], "user (terminal session)")

    def test_p5_positive_control_an_ordinary_interrupted_write_may_be_accepted(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = fail_dir_sync_on_call(2)
        with self.assertRaises(DurabilityUncertain):
            admit_fixture(chan, fence, "REQ-1", 9501, FIXTURE_SCOPE)
        hooks.fsync_dir = None
        self.assertFalse(chan.doc.pending_marker()["safety_transition"])
        clear_gate(chan, "accept_current_state")
        self.assertIn("REQ-1", chan.snapshot()["requests"])

    def test_an_unsynced_marker_is_still_a_visible_gate_and_the_rest_is_not_claimed(self):
        """The physical limit, asserted rather than engineered around.

        What this fixture CAN do is fail the gate's directory sync, and the marker file is
        then still visible, so the gate still works.  What no test here can produce is a byte
        that never reached the device at all; that case leaves nothing on disk to find, and
        this suite therefore makes NO claim that it is detectable on reopen.  What it does
        assert is the part that is actually in our hands: the current process raises and
        installs nothing, so it cannot go on to dispatch anything.
        """
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]

        def refuse_meta_sync(path):
            raise OSError(5, "injected: the gate's directory sync failed")
        hooks.fsync_dir_meta = refuse_meta_sync
        with self.assertRaises(OSError):
            chan.halt(fence, "fail closed now")
        hooks.fsync_dir_meta = None
        self.assertIsNotNone(chan.doc.pending_marker(),
                             "the marker is visible even though its sync failed")
        self.assertTrue(chan.doc.pending_marker()["safety_transition"])
        with self.assertRaises(RecoveryRequired):
            chan.snapshot()

class C2CrashBoundaryMatrixTests(unittest.TestCase):
    """The hook-injected crash boundary matrix.

    Boundaries, in the order ``commit`` reaches them: (a) the pending marker write, (b) its
    directory sync, (c) the previous-generation replace, (d) the current-generation replace,
    (e) the identity bump, (f) the pending clear.  Each is crossed with {ordinary write,
    safety transition}.  Nothing here induces a real crash or power loss.
    """

    def _prepare(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        return hooks, chan, root, fence

    def _attempt(self, chan, fence, safety, tag):
        try:
            if safety:
                chan.halt(fence, "fail closed")
            else:
                admit_fixture(chan, fence, f"REQ-{tag}", 9600 + tag, FIXTURE_SCOPE)
        except BaseException as exc:                 # injected failure, whatever its class
            return exc
        return None

    def _boundaries(self, hooks):
        """Each boundary as a (name, arm) pair.  ``arm`` installs the injected failure."""
        def fail_file_sync_on(n):
            state = {"calls": 0}

            def hook(fd):
                state["calls"] += 1
                if state["calls"] == n:
                    raise OSError(5, "injected file sync failure")
            return hook

        return [
            ("a_pending_write", lambda: setattr(hooks, "fsync_file", fail_file_sync_on(1))),
            ("b_pending_sync", lambda: setattr(hooks, "fsync_dir_meta",
                                               fail_dir_sync_on_call(1))),
            ("c_previous_replace", lambda: setattr(hooks, "fsync_dir",
                                                   fail_dir_sync_on_call(1))),
            ("d_current_replace", lambda: setattr(hooks, "fsync_dir",
                                                  fail_dir_sync_on_call(2))),
            ("e_identity_bump", lambda: setattr(hooks, "fsync_dir_meta",
                                                fail_dir_sync_on_call(2))),
        ]
        # Boundary (f), the pending CLEAR, is deliberately not in this list: it has a
        # different contract and its own test below.

    def test_every_boundary_of_a_safety_transition_leaves_the_gate_armed(self):
        for tag, (name, arm) in enumerate(self._boundaries(Hooks())):
            with self.subTest(boundary=name, kind="safety"):
                hooks, chan, root, fence = self._prepare()
                self._boundaries(hooks)[tag][1]()
                exc = self._attempt(chan, fence, True, tag)
                for attr in ("fsync_file", "fsync_dir", "fsync_dir_meta"):
                    setattr(hooks, attr, None)
                self.assertIsNotNone(exc, f"{name}: the injected failure must surface")
                marker = chan.doc.pending_marker()
                self.assertIsNotNone(marker, f"{name}: a failed halt must stay gated")
                self.assertTrue(marker["safety_transition"])
                # and it stays gated across a reopen under a replacement lease
                reopened = fresh_channel(self, root=root, reuse=True)
                with self.assertRaises(RecoveryRequired):
                    reopened.claim("B")

    def test_every_boundary_of_an_ordinary_write_is_classified_honestly(self):
        """An ordinary write that failed BEFORE any replace installed nothing, so there is
        nothing ambiguous to gate; from the first replace onward the outcome is ambiguous and
        the gate stays armed.  Asserted per boundary rather than assumed."""
        for tag, (name, arm) in enumerate(self._boundaries(Hooks())):
            with self.subTest(boundary=name, kind="ordinary"):
                hooks, chan, root, fence = self._prepare()
                self._boundaries(hooks)[tag][1]()
                exc = self._attempt(chan, fence, False, tag)
                for attr in ("fsync_file", "fsync_dir", "fsync_dir_meta"):
                    setattr(hooks, attr, None)
                self.assertIsNotNone(exc, f"{name}: the injected failure must surface")
                marker = chan.doc.pending_marker()
                if marker is None:
                    self.assertEqual(chan.snapshot()["requests"], {},
                                     f"{name}: nothing was installed, nothing is gated")
                else:
                    self.assertFalse(marker["safety_transition"])
                    with self.assertRaises(RecoveryRequired):
                        chan.snapshot()


class C2bPendingClearOrderingTests(unittest.TestCase):
    """Boundary (f): clearing the gate is ordered and idempotent, and says so when its own
    durability is unproven."""

    def test_a_failed_clear_reports_uncertainty_after_the_write_succeeded(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        calls = {"n": 0}

        def fail_third(path):
            calls["n"] += 1
            if calls["n"] == 3:                 # pending write, identity bump, then clear
                raise OSError(5, "injected: the clear's directory sync failed")
        hooks.fsync_dir_meta = fail_third
        with self.assertRaises(DurabilityUncertain) as ctx:
            chan.halt(fence, "fail closed")
        hooks.fsync_dir_meta = None
        self.assertIn("PENDING_CLEAR_SYNC_FAILED", str(ctx.exception))
        # The unlink happens BEFORE the sync, so the gate is already down and the state the
        # caller asked for is installed.  A marker that survived the crash instead would
        # simply re-arm the gate on reopen, which is why the order is this way round.
        self.assertIsNone(chan.doc.pending_marker())
        self.assertEqual(chan.snapshot()["channel_state"], ch.HALTED)

    def test_clearing_an_absent_gate_is_a_no_op(self):
        chan, _ = fresh_channel(self)
        self.assertIsNone(clear_gate(chan))


class C3RecoveryIdentityTests(unittest.TestCase):
    """N11, N12, N13: both directions, completeness, and a non-activatable result."""

    def _lose_state(self, with_effect=False):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-OLD", 9701, FIXTURE_SCOPE)
        if with_effect:
            chan.record_intent(fence, "REQ-OLD", "E1", kind="report_comment",
                               target={"pr": 41},
                               expected_state={"state": "posted", "marker": "m"},
                               owner_token=chan.held_token)
            chan.mark_issue_attempted(fence, "REQ-OLD", "E1",
                                      owner_token=chan.held_token)
        else:
            for step in ("in_progress", "reporting", "completed"):
                chan.set_request_state(fence, "REQ-OLD", step,
                                       owner_token=chan.held_token)
        identity = json.loads((root / "identity.json").read_text())
        (root / "state.json").unlink()
        (root / "state.prev.json").unlink()
        return fresh_channel(self, root=root, reuse=True), root, identity

    def _reconciliation(self, records):
        return {"decided_by": "user", "decision": "accept_state_loss",
                "evidence": "PR #41 report", "reconciled_requests": records}

    def test_n11_one_request_under_two_reviews_is_refused(self):
        reopened, _, _ = self._lose_state()
        refusal(self, StoreError, "RECONCILIATION_REQUEST_CONFLICT",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation=self._reconciliation([
                    {"request_id": "REQ-OLD", "source_review_id": 9701,
                     "final_state": "completed", "evidence": "x"},
                    {"request_id": "REQ-OLD", "source_review_id": 9999,
                     "final_state": "completed", "evidence": "y"}]))

    def test_n12_an_omitted_request_is_refused_by_the_watermark(self):
        reopened, _, _ = self._lose_state()
        refusal(self, StoreError, "RECONCILIATION_HISTORY_INCOMPLETE",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation=self._reconciliation([]))

    def test_n12b_a_substituted_request_is_refused_by_the_history_digest(self):
        reopened, _, _ = self._lose_state()
        refusal(self, StoreError, "RECONCILIATION_HISTORY_INCOMPLETE",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation=self._reconciliation([
                    {"request_id": "REQ-SOMETHING-ELSE", "source_review_id": 9701,
                     "final_state": "completed", "evidence": "x"}]))

    def test_n12c_dropping_an_unresolved_effect_does_not_make_a_history_complete(self):
        """The watermark covers effects as well as requests, so a terminal-only account of a
        store that still had an uncertain effect is refused instead of believed."""
        reopened, _, identity = self._lose_state(with_effect=True)
        self.assertEqual(identity["request_count"], 1)
        refusal(self, StoreError, "RECONCILIATION_HISTORY_INCOMPLETE",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation=self._reconciliation([
                    {"request_id": "REQ-OLD", "source_review_id": 9701,
                     "final_state": "completed", "evidence": "x"}]))

    def test_n13_a_recovered_store_grants_no_capability(self):
        reopened, root, _ = self._lose_state()
        reopened.reinitialize_after_loss(
            "luminous419/orca-skills", 41,
            reconciliation=self._reconciliation([
                {"request_id": "REQ-OLD", "source_review_id": 9701,
                 "final_state": "completed", "evidence": "x"}]))
        state = reopened.snapshot()
        self.assertEqual(state["channel_state"], ch.HALTED)
        self.assertTrue(state["activation_barred"])
        self.assertTrue(state["completeness_verified"])
        fence = reopened.claim("B")["owner"]["fence"]
        refusal(self, ch.NotActive, "CHANNEL_STATE:halted",
                admit_fixture, reopened, fence, "REQ-NEW", 9801, FIXTURE_SCOPE)


if __name__ == "__main__":
    unittest.main()
