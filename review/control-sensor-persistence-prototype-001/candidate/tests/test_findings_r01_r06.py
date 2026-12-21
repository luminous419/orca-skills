"""Regression group 6: the six residual findings of the second independent review.

Same discipline as group 5.  Every test is a COUNTEREXAMPLE first and a regression second,
each asserts the SPECIFIC refusal rather than "something was raised", each counts the fake
effects that actually reached the in-memory external system, and each group carries a
POSITIVE CONTROL so a test cannot be green merely because an unrelated gate refused.

    PYTHONPATH=<prior candidate>/src:<new candidate>/tests  -> the residual failures
    PYTHONPATH=<new candidate>/src:<new candidate>/tests     -> the corrections

No network, no credential, no real service, no induced crash: process and power-loss
conditions are injected syscall failures against the fake store, and the "external system"
is an in-memory table.
"""
import unittest

import authority as auth_mod
import channel as ch
import store as store_mod
from executor import Executor
from ports import FakeExternal, TrustedObserver
from harness import (fresh_channel, admit as admit_fixture, grant as fixture_grant,
                     MAIN_SHA, trusted_observer, attested, clear_gate,
                     OTHER_HEAD_SHA)

OTHER_SHA = "0000000000000000000000000000000000000000"

FIXTURE_SCOPE = {"type": "PROTOTYPE_FIXTURE", "sha": MAIN_SHA,
                 "expected_main_sha": MAIN_SHA, "stop_after_report": True,
                 "allowed_operations": ["report_comment", "pr_merge"],
                 "allowed_targets": [{"pr": 41}, {"pr": 42}]}


def refusal(case, exc_type, fragment, fn, *args, **kw):
    """Assert BOTH the refusal class and the reason it gave."""
    with case.assertRaises(exc_type) as ctx:
        fn(*args, **kw)
    case.assertIn(fragment, str(ctx.exception))
    return ctx.exception


def provenance(ext):
    """What the UNTRUSTED adapter says about itself.  Kept so the counterexamples can show
    that a self-asserted source is not provenance (R-02)."""
    return {"source": "fake_external.probe", "observed_at": len(ext.calls)}


def artifact_of(attempt, **over):
    """An artifact as the adapter stamps it at creation: it carries the exact attempt."""
    base = {"id": "c1", "marker": "m-e1", "state": "posted", "pr": 41,
            "kind": "report_comment", "attempt_id": attempt}
    base.update(over)
    return base


def attempt_of(chan, request_id, effect_id):
    eff = chan.snapshot()["requests"][request_id]["effects"][effect_id]
    return eff.get("marked_attempt_id", eff.get("attempt_id"))


class R01ApprovalBindingTests(unittest.TestCase):
    """R-01: no admission without a verified approval, and the SHA is ENFORCED."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()

    def test_a_bare_scope_dictionary_does_not_admit(self):
        refusal(self, ch.NoApproval, "NOT_A_GRANT",
                self.chan.admit, self.fence, "REQ-1", 7001, scope=FIXTURE_SCOPE)
        self.assertEqual(self.chan.snapshot()["requests"], {})

    def test_an_unvouched_lookalike_grant_does_not_admit(self):
        class LookalikeGrant:
            binding = dict(FIXTURE_SCOPE, request_id="REQ-1", source_review_id=7001,
                           channel={"repo": "luminous419/orca-skills", "pr": 41},
                           approval_digest="x")
        refusal(self, ch.NoApproval, "NOT_A_GRANT",
                self.chan.admit, self.fence, "REQ-1", 7001, grant=LookalikeGrant())

    def test_a_grant_for_another_request_or_review_does_not_admit(self):
        grant = fixture_grant(self.chan, "REQ-1", 7001, FIXTURE_SCOPE)
        refusal(self, ch.NoApproval, "GRANT_REQUEST_MISMATCH",
                self.chan.admit, self.fence, "REQ-OTHER", 7001, grant=grant)
        refusal(self, ch.NoApproval, "GRANT_REVIEW_MISMATCH",
                self.chan.admit, self.fence, "REQ-1", 7999, grant=grant)

    def test_the_approved_sha_is_enforced_at_the_effect_boundary(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 7002, FIXTURE_SCOPE)
        # Candidate 004 (R-01): the approval BASELINE and the TARGET HEAD are separate
        # facts, so a merge pinned to a head the approval never named has its own refusal.
        refusal(self, ch.StaleApprovalSha, "TARGET_HEAD_MISMATCH",
                self.chan.record_intent, self.fence, "REQ-1", "E-STALE",
                kind="pr_merge", target={"pr": 42},
                expected_state={"state": "merged", "marker": "m-stale"},
                preconditions={"head_sha": OTHER_SHA})
        self.assertEqual(self.ext.call_count, 0)

    def test_a_state_bound_operation_must_pin_a_state(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 7003, FIXTURE_SCOPE)
        refusal(self, ch.StaleApprovalSha, "PRECONDITION_ABSENT",
                self.chan.record_intent, self.fence, "REQ-1", "E-UNPINNED",
                kind="pr_merge", target={"pr": 42},
                expected_state={"state": "merged", "marker": "m-unpinned"})

    def test_positive_control_a_correctly_pinned_merge_is_accepted(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 7004, FIXTURE_SCOPE)
        ident = Executor(self.chan, self.ext).issue(
            self.fence, "REQ-1", "E-OK", kind="pr_merge", target={"pr": 42},
            expected_state={"state": "merged", "marker": "m-ok"},
            preconditions={"head_sha": MAIN_SHA},
            artifact={"id": "merge-ok", "marker": "m-ok", "state": "merged"})
        self.assertEqual(ident, "merge-ok")
        self.assertEqual(self.ext.call_count, 1, "the approved operation still works")


class R02ProbeEvidenceTests(unittest.TestCase):
    """R-02: complete, attributed, attempt-bound evidence or no confirmation."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()
        admit_fixture(self.chan, self.fence, "REQ-1", 7101, FIXTURE_SCOPE)
        trusted_observer(self.chan)
        self.observer = TrustedObserver(self.ext)
        Executor(self.chan, self.ext, observer=self.observer).issue(
            self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
            expected_state={"state": "posted", "marker": "m-e1"},
            artifact={"id": "c1", "marker": "m-e1", "state": "posted"}, reveal_after=99)
        self.attempt = attempt_of(self.chan, "REQ-1", "E1")

    def _effect_outcome(self):
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"]

    def test_an_artifact_that_does_not_state_its_operation_is_not_evidence(self):
        a = artifact_of(self.attempt); a.pop("kind")
        self.chan.record_probe(self.fence, "REQ-1", "E1",
                               attested("m-e1", [a]), owner_token=self.chan.held_token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)

    def test_an_artifact_missing_a_target_key_is_not_evidence(self):
        a = artifact_of(self.attempt); a.pop("pr")
        self.chan.record_probe(self.fence, "REQ-1", "E1",
                               attested("m-e1", [a]), owner_token=self.chan.held_token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)

    def test_a_bare_string_is_not_provenance(self):
        """Candidate 004 (R-02/G-2) strengthens the same point: the adapter's own
        self-description is not provenance at all, attested or otherwise, so the RAW adapter
        result -- the thing candidate 003 accepted -- is now not evidence."""
        raw = self.ext.probe("m-e1")
        raw["source"] = "trust me"
        raw["found"] = [artifact_of(self.attempt)]
        self.chan.record_probe(self.fence, "REQ-1", "E1", raw,
                               owner_token=self.chan.held_token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("EVIDENCE_NOT_OBSERVED",
                      self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
                          "last_probe_assessment"]["rejected_for"])

    def test_evidence_for_another_attempt_is_not_evidence_for_this_one(self):
        """The attempt is now OBSERVED in the artifact, not echoed back from the question,
        so an artifact stamped for a different attempt cannot confirm this one."""
        self.chan.record_probe(
            self.fence, "REQ-1", "E1",
            attested("m-e1", [artifact_of("some-other-attempt")]),
            owner_token=self.chan.held_token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)

    def test_a_reconciliation_cannot_accept_incomplete_evidence(self):
        self.chan.record_probe(
            self.fence, "REQ-1", "E1",
            attested("m-e1", [artifact_of(self.attempt),
                              artifact_of(self.attempt, id="c1-dup")]),
            owner_token=self.chan.held_token)
        self.assertEqual(self._effect_outcome(), ch.CONFLICTING)
        refusal(self, ch.ConflictUnresolved, "RECONCILIATION_EVIDENCE",
                self.chan.reconcile_conflict, self.fence, "REQ-1", "E1",
                owner_token=self.chan.held_token,
                reconciliation={"decided_by": "user", "decision": "accept_artifact",
                                "evidence": "looked fine to me",
                                "authoritative_artifact": "c1"})

    def test_positive_control_complete_evidence_with_foreign_noise_still_confirms(self):
        self.chan.record_probe(
            self.fence, "REQ-1", "E1",
            attested("m-e1", [artifact_of(self.attempt, id="someone-else", pr=999),
                              artifact_of(self.attempt)]),
            owner_token=self.chan.held_token)
        self.assertEqual(self._effect_outcome(), ch.CONFIRMED,
                         "unrelated noise must not block a genuine confirmation")


class R03HaltDurabilityTests(unittest.TestCase):
    """R-03: an unfulfilled safety transition never disarms the recovery gate."""

    def test_a_halt_that_fails_before_the_first_replace_stays_gated(self):
        from store import Hooks
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.before_prev_write = lambda p: (_ for _ in ()).throw(OSError("EIO"))
        with self.assertRaises(OSError):
            chan.halt(fence, "rollback")
        hooks.before_prev_write = None
        # the permissive state is what survived, so the gate must still be armed
        self.assertIsNotNone(chan.doc.pending_marker())
        refusal(self, store_mod.RecoveryRequired, "INTERRUPTED_DURABLE_WRITE", chan.snapshot)
        reopened = fresh_channel(self, root=root, reuse=True)
        refusal(self, store_mod.RecoveryRequired, "INTERRUPTED_DURABLE_WRITE",
                reopened.claim, "B")

    def test_positive_control_an_ordinary_pre_replace_failure_does_not_gate(self):
        from store import Hooks
        hooks = Hooks()
        chan, _ = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        generation = chan.snapshot()["generation"]
        hooks.before_prev_write = lambda p: (_ for _ in ()).throw(OSError("EIO"))
        with self.assertRaises(OSError):
            admit_fixture(chan, fence, "REQ-1", 7201, FIXTURE_SCOPE)
        hooks.before_prev_write = None
        self.assertIsNone(chan.doc.pending_marker(),
                          "an ordinary write that installed nothing is not ambiguous")
        self.assertEqual(chan.snapshot()["generation"], generation)


class R04LossIdentityTests(unittest.TestCase):
    """R-04: recovery from loss needs real reconciled identity, both directions."""

    def _lose_state(self):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-OLD", 7301, FIXTURE_SCOPE)
        for step in ("in_progress", "reporting", "completed"):
            chan.set_request_state(fence, "REQ-OLD", step)
        (root / "state.json").unlink()
        (root / "state.prev.json").unlink()
        return fresh_channel(self, root=root, reuse=True), root

    def test_bare_request_ids_are_not_a_reconciled_history(self):
        reopened, _ = self._lose_state()
        refusal(self, store_mod.StoreError, "RECONCILIATION_HISTORY_NOT_RECORDS",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                                "evidence": "PR #41", "reconciled_requests": ["REQ-OLD"]})

    def test_a_partial_record_stays_fail_closed(self):
        reopened, _ = self._lose_state()
        refusal(self, store_mod.StoreError, "RECONCILIATION_RECORD_INCOMPLETE",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                                "evidence": "PR #41",
                                "reconciled_requests": [{"request_id": "REQ-OLD",
                                                         "final_state": "completed"}]})

    def test_contradictory_records_stay_fail_closed(self):
        reopened, _ = self._lose_state()
        refusal(self, store_mod.StoreError, "RECONCILIATION_IDENTITY_CONFLICT",
                reopened.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                                "evidence": "PR #41",
                                "reconciled_requests": [
                                    {"request_id": "REQ-A", "source_review_id": 7301,
                                     "final_state": "completed", "evidence": "x"},
                                    {"request_id": "REQ-B", "source_review_id": 7301,
                                     "final_state": "completed", "evidence": "y"}]})

    def test_recovery_rebuilds_both_directions_of_identity(self):
        reopened, root = self._lose_state()
        reopened.reinitialize_after_loss(
            "luminous419/orca-skills", 41,
            reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                            "evidence": "PR #41 report comment 0000",
                            "reconciled_requests": [
                                {"request_id": "REQ-OLD", "source_review_id": 7301,
                                 "final_state": "completed",
                                 "evidence": "PR #41 report comment 0000"}]})
        state = reopened.snapshot()
        self.assertEqual(state["requests"]["REQ-OLD"]["source_review_id"], 7301,
                         "the real source identity must survive, not a placeholder")
        self.assertEqual(state["review_index"], {"7301": "REQ-OLD"})
        # Candidate 004 (R-04): a store rebuilt from an operator's assertion is NOT
        # activatable.  It comes back halted and barred, so the refusal that actually fires
        # first is the channel state -- asserted as it is, not as it reads best -- and the
        # replay checks below therefore can never even be reached.
        self.assertEqual(state["channel_state"], ch.HALTED)
        self.assertTrue(state["activation_barred"])
        self.assertEqual(state["requests"]["REQ-OLD"]["provenance"],
                         "operator_asserted_unverified")
        fence = reopened.claim("B")["owner"]["fence"]
        # neither direction may be replayed, and no capability is granted at all
        refusal(self, ch.NotActive, "CHANNEL_STATE:halted",
                admit_fixture, reopened, fence, "REQ-OLD", 7301, FIXTURE_SCOPE)
        refusal(self, ch.NotActive, "CHANNEL_STATE:halted",
                admit_fixture, reopened, fence, "REQ-NEW", 7301, FIXTURE_SCOPE)

    def test_a_second_loss_after_recovery_is_still_not_a_fresh_start(self):
        reopened, root = self._lose_state()
        reopened.reinitialize_after_loss(
            "luminous419/orca-skills", 41,
            reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                            "evidence": "PR #41", "reconciled_requests": [
                                {"request_id": "REQ-OLD", "source_review_id": 7301,
                                 "final_state": "completed", "evidence": "x"}]})
        high = reopened.snapshot()["owner"]["fence"]
        (root / "state.json").unlink()
        again = fresh_channel(self, root=root, reuse=True)
        refusal(self, store_mod.StateLost, "STATE_LOST_IDENTITY_PRESENT",
                again.initialize, "luminous419/orca-skills", 41)
        recovered = again.reinitialize_after_loss(
            "luminous419/orca-skills", 41,
            reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                            "evidence": "PR #41", "reconciled_requests": [
                                {"request_id": "REQ-OLD", "source_review_id": 7301,
                                 "final_state": "completed", "evidence": "x"}]})
        self.assertGreaterEqual(int(recovered["owner"]["fence"]), int(high))

    def test_without_any_lineage_there_is_nothing_to_reconcile(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        for name in ("state.json", "state.prev.json", "identity.json"):
            (root / name).unlink(missing_ok=True)
        bare = fresh_channel(self, root=root, reuse=True)
        refusal(self, store_mod.StoreError, "NO_IDENTITY_WATERMARK",
                bare.reinitialize_after_loss, "luminous419/orca-skills", 41,
                reconciliation={"decided_by": "user", "decision": "accept_state_loss",
                                "evidence": "x", "reconciled_requests": [
                                    {"request_id": "R", "source_review_id": 1,
                                     "final_state": "completed", "evidence": "x"}]})


class R05OwnerAuthenticationTests(unittest.TestCase):
    """R-05: a live fence is not authentication."""

    def test_a_process_that_never_claimed_cannot_admit(self):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        impostor = fresh_channel(self, root=root, reuse=True)   # never claimed, holds nothing
        self.assertTrue(impostor.lease_live(impostor.snapshot()), "the lease IS live")
        refusal(self, ch.NotOwner, "OWNER_TOKEN_ABSENT",
                admit_fixture, impostor, fence, "REQ-1", 7401, FIXTURE_SCOPE)
        self.assertEqual(chan.snapshot()["requests"], {})

    def test_a_wrong_token_is_refused_even_with_the_right_fence(self):
        chan, _ = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        refusal(self, ch.NotOwner, "OWNER_TOKEN_MISMATCH",
                admit_fixture, chan, fence, "REQ-1", 7402, FIXTURE_SCOPE,
                owner_token="not-the-token")

    def test_an_impostor_cannot_record_an_intent_either(self):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-1", 7403, FIXTURE_SCOPE)
        impostor = fresh_channel(self, root=root, reuse=True)
        ext = FakeExternal()
        refusal(self, ch.NotOwner, "OWNER_TOKEN_ABSENT",
                Executor(impostor, ext).issue, fence, "REQ-1", "E1",
                kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m"},
                artifact={"id": "c1", "marker": "m", "state": "posted"})
        self.assertEqual(ext.call_count, 0)

    def test_positive_control_the_real_owner_still_works_and_can_still_halt(self):
        chan, root = fresh_channel(self)
        fence = chan.claim("A")["owner"]["fence"]
        admit_fixture(chan, fence, "REQ-1", 7404, FIXTURE_SCOPE)
        self.assertIn("REQ-1", chan.snapshot()["requests"])
        # authority-REDUCING actions stay available to a restarted owner (the narrow
        # exception), so a process can always fail closed
        restarted = fresh_channel(self, root=root, reuse=True)
        restarted.halt(fence, "operator abort")
        self.assertEqual(restarted.snapshot()["channel_state"], ch.HALTED)


class R06DispatchIdentityTests(unittest.TestCase):
    """R-06: dispatch is bound to the exact committed attempt."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()
        admit_fixture(self.chan, self.fence, "REQ-1", 7501, FIXTURE_SCOPE)
        trusted_observer(self.chan)
        self.observer = TrustedObserver(self.ext)
        self.ex = Executor(self.chan, self.ext, observer=self.observer)

    def test_decorating_the_expected_state_does_not_buy_a_second_effect(self):
        marker = "REPORT_ONLY / REQ-1"
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": marker},
                      artifact={"id": "c1", "marker": marker, "state": "posted"})
        self.ex.probe_once(self.fence, "REQ-1", "E1", marker)
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.CONFIRMED)
        # same operation, same target, same marker -- only irrelevant metadata differs
        refusal(self, ch.MutationForbidden, "DUPLICATE_CANONICAL_EFFECT",
                self.ex.issue, self.fence, "REQ-1", "E2", kind="report_comment",
                target={"pr": 41},
                expected_state={"state": "posted", "marker": marker,
                                "note": "retry because I felt like it"},
                artifact={"id": "c2", "marker": marker, "state": "posted"})
        self.assertEqual(self.ext.call_count, 1)
        self.assertEqual(len([a for a in self.ext.artifacts
                              if a.get("marker") == marker]), 1)

    def test_an_already_marked_uncertain_effect_is_not_dispatchable_again(self):
        """Two independent gates stand in front of this, and the outer one answers first:
        while the effect is uncertain the channel is halted, so the refusal names the channel
        state rather than the effect.  Asserted as it actually is, not as it reads best."""
        marker = "m-unc"
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": marker},
                      artifact={"id": "c1", "marker": marker, "state": "posted"},
                      reveal_after=99)
        refusal(self, ch.MutationForbidden, "CHANNEL_STATE:halted_unknown_effect",
                self.chan.record_intent, self.fence, "REQ-1", "E1",
                kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": marker})
        self.assertEqual(self.ext.call_count, 1)

    def test_a_stale_dispatch_of_a_superseded_attempt_is_refused(self):
        """Candidate 004 (R-06): the gate is no longer a read the executor performs and then
        acts on -- it is the ledger's own conditional durable transaction, so the refusal is
        asserted where the capability is actually consumed."""
        import executor as ex_mod
        marker = "m-super"
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": marker})
        stale_attempt = attempt_of(self.chan, "REQ-1", "E1")
        self.chan.mark_issue_attempted(self.fence, "REQ-1", "E1")
        self.chan.record_probe(
            self.fence, "REQ-1", "E1",
            attested(marker, [{"id": "c1", "marker": marker, "state": "posted", "pr": 41,
                               "kind": "report_comment",
                               "attempt_id": attempt_of(self.chan, "REQ-1", "E1")}]),
            owner_token=self.chan.held_token)
        refusal(self, ex_mod.DispatchRefused, "NOT_DISPATCHABLE",
                self.chan.consume_dispatch, self.fence, "REQ-1", "E1",
                attempt_id=stale_attempt, kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": marker},
                owner_token=self.chan.held_token)
        self.assertEqual(self.ext.call_count, 0)

    def test_positive_control_a_genuinely_different_effect_is_allowed(self):
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-first"},
                      artifact={"id": "c1", "marker": "m-first", "state": "posted"})
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-first")
        self.ex.issue(self.fence, "REQ-1", "E2", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-second"},
                      artifact={"id": "c2", "marker": "m-second", "state": "posted"})
        self.assertEqual(self.ext.call_count, 2,
                         "two genuinely different reports are two effects")


if __name__ == "__main__":
    unittest.main()
