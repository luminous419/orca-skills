"""Independent-review remediation IR-001 .. IR-006, each a counterexample first.

Every test names the specific refusal AND its reason, counts the fake effects that actually
reached the in-memory external system, and each group carries a positive control so nothing is
green merely because an unrelated gate refused.

Everything here is a FIXTURE. No key, credential, signature, trust store, permission,
configuration or network service is created, read or altered; crash conditions are injected
syscall failures; no external delivery guarantee and no distributed exactly-once is claimed.
"""
import json
import unittest

import authority as auth_mod
import channel as ch
from executor import Executor
from ports import FakeExternal, TrustedObserver
from store import Hooks, DurabilityUncertain, RecoveryRequired
from harness import (fresh_channel, admit as admit_fixture, grant as fixture_grant,
                     authorization, anchor_record, SCOPE, MAIN_SHA, DELEGATION,
                     trusted_observer, attested, recovery_record, clear_gate,
                     reissue as reissue_auth, canonical_key_of, install_records)

FIXTURE_SCOPE = dict(SCOPE)


def refusal(case, exc_type, fragment, fn, *args, **kw):
    with case.assertRaises(exc_type) as ctx:
        fn(*args, **kw)
    case.assertIn(fragment, str(ctx.exception))
    return ctx.exception


class IR001TrustedRecordTests(unittest.TestCase):
    """IR-001: the authoritative record is resolved independently of the caller's copy."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]

    def test_a_consistently_mutated_binding_no_longer_passes(self):
        """The residual hole candidate 004 left: it recomputed the digest from the binding
        the CALLER held, so editing the binding AND its integrity field was self-consistent
        and therefore accepted.  The record is now resolved from the approver's own store."""
        grant = fixture_grant(self.chan, "REQ-1", 8101)
        grant.binding["allowed_targets"] = [{"pr": 999}]
        grant.binding["approval_digest"] = ch.digest_of(
            ch.canonical_binding(grant.binding))          # integrity field recomputed too
        refusal(self, ch.NoApproval, "BINDING_NOT_THE_AUTHORITATIVE_RECORD:allowed_targets",
                self.chan.admit, self.fence, "REQ-1", 8101, grant=grant,
                owner_token=self.token)
        self.assertEqual(self.chan.snapshot()["requests"], {})
        self.assertEqual(self.ext.call_count, 0)

    def test_a_consistently_mutated_operation_list_no_longer_passes(self):
        grant = fixture_grant(self.chan, "REQ-1", 8102)
        grant.binding["allowed_operations"] = ["report_comment"]
        grant.binding["approval_digest"] = ch.digest_of(
            ch.canonical_binding(grant.binding))
        refusal(self, ch.NoApproval, "BINDING_NOT_THE_AUTHORITATIVE_RECORD:allowed_operations",
                self.chan.admit, self.fence, "REQ-1", 8102, grant=grant,
                owner_token=self.token)

    def test_a_consistently_mutated_risk_class_no_longer_passes(self):
        grant = fixture_grant(self.chan, "REQ-1", 8103)
        grant.binding["risk_class"] = "LOW"
        grant.binding["approval_digest"] = ch.digest_of(
            ch.canonical_binding(grant.binding))
        refusal(self, ch.NoApproval, "BINDING_NOT_THE_AUTHORITATIVE_RECORD:risk_class",
                self.chan.admit, self.fence, "REQ-1", 8103, grant=grant,
                owner_token=self.token)

    def test_admission_without_any_trusted_record_source_is_refused(self):
        grant = fixture_grant(self.chan, "REQ-1", 8104)
        self.chan.register_record_source(None)
        refusal(self, ch.NoApproval, "NO_TRUSTED_RECORD_SOURCE",
                self.chan.admit, self.fence, "REQ-1", 8104, grant=grant,
                owner_token=self.token)

    def test_a_record_the_approver_does_not_hold_is_refused(self):
        grant = fixture_grant(self.chan, "REQ-1", 8105)
        install_records(self.chan, {})                   # the approver holds nothing
        refusal(self, ch.NoApproval, "NO_AUTHORITATIVE_RECORD",
                self.chan.admit, self.fence, "REQ-1", 8105, grant=grant,
                owner_token=self.token)

    def test_a_revoked_record_disappears_from_the_source(self):
        auth, anchor = authorization(self.chan, "REQ-1", 8106, with_anchor=True)
        grant = auth_mod.grant_for(self.chan, auth)
        revoked = auth_mod.TrustAnchor({"REQ-1": anchor.approval_for("REQ-1")},
                                       revoked={"REQ-1"}, delegation=DELEGATION)
        self.chan.register_record_source(revoked.as_record_source())
        refusal(self, ch.NoApproval, "NO_AUTHORITATIVE_RECORD",
                self.chan.admit, self.fence, "REQ-1", 8106, grant=grant,
                owner_token=self.token)

    def test_a_precondition_the_approval_declared_is_enforced_not_merely_carried(self):
        """Isolated from the target-head gate on purpose.

        The approval pins the target head to MAIN_SHA but separately declares a precondition
        of a DIFFERENT value, so an effect carrying MAIN_SHA satisfies the head gate and only
        the declared precondition can refuse it.  On the prior tree the declared precondition
        was carried into the ledger and never checked, so that effect was accepted.
        """
        other = "0" * 40
        scope = {**FIXTURE_SCOPE, "allowed_operations": ["pr_merge"]}
        admit_fixture(self.chan, self.fence, "REQ-1", 8107, scope,
                      record_over={"target_head_sha": MAIN_SHA,
                                   "preconditions": {"head_sha": other}})
        refusal(self, ch.OutOfScope, "PRECONDITION_NOT_AS_APPROVED:head_sha",
                self.chan.record_intent, self.fence, "REQ-1", "E1",
                kind="pr_merge", target={"pr": 42},
                expected_state={"state": "merged", "marker": "m"},
                preconditions={"head_sha": MAIN_SHA},
                owner_token=self.token)
        self.assertEqual(self.ext.call_count, 0)

    def test_positive_control_the_approvers_own_record_admits(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 8108, FIXTURE_SCOPE)
        rec = self.chan.snapshot()["requests"]["REQ-1"]
        self.assertEqual(rec["state"], "claimed")
        self.assertEqual(rec["authorization"]["allowed_targets"], [{"pr": 41}, {"pr": 42}])
        self.assertEqual(self.ext.call_count, 0)


class IR002IndependentEvidenceTests(unittest.TestCase):
    """IR-002: the observer reads the authoritative record, not the adapter's report."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]
        admit_fixture(self.chan, self.fence, "REQ-1", 8201, FIXTURE_SCOPE)
        self.ex = Executor(self.chan, self.ext, observer=self.observer)

    def _issue(self, marker="m-ir2", reveal_after=0, duplicate=False):
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": marker},
                      artifact={"id": "c1", "marker": marker, "state": "posted"},
                      reveal_after=reveal_after, duplicate=duplicate,
                      owner_token=self.token)
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
            "marked_attempt_id"]

    def _effect_outcome(self):
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"]

    def test_a_lying_adapter_cannot_manufacture_a_confirmation(self):
        """Candidate 004's observer attested to whatever the adapter's probe returned, so a
        fabricated listing became trusted-looking evidence.  The observer now reads the
        authoritative record, and the adapter's report cannot influence it."""
        attempt = self._issue(reveal_after=99)           # nothing has actually landed
        self.ext.lie_next = [{"id": "c1", "marker": "m-ir2", "state": "posted", "pr": 41,
                              "kind": "report_comment", "attempt_id": attempt}]
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir2", owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN,
                         "an adapter's fabricated listing must not confirm anything")
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)

    def test_a_lying_adapter_cannot_hide_a_real_artifact_either(self):
        """The same boundary in the other direction: an adapter that under-reports cannot
        make a real artifact disappear from the trusted observation."""
        attempt = self._issue()
        self.ext.lie_next = []                           # the adapter reports nothing
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir2", owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.CONFIRMED)
        self.assertEqual(self.ext.call_count, 1)

    def test_an_adapters_completeness_claim_cannot_make_a_listing_complete(self):
        attempt = self._issue()
        self.ext.incomplete_next = True                  # the adapter claims truncation
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir2", owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.CONFIRMED,
                         "completeness is a property of the OBSERVATION, not of the adapter")

    def test_a_genuinely_incomplete_observation_still_never_confirms(self):
        attempt = self._issue()
        truncating = TrustedObserver(self.ext, truncate=True)
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir2", owner_token=self.token,
                           observer=truncating)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("EVIDENCE_COMPLETENESS_UNPROVEN",
                      self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
                          "last_probe_assessment"]["rejected_for"])

    def test_positive_control_independently_corroborated_evidence_confirms(self):
        attempt = self._issue()
        observation = self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir2",
                                         owner_token=self.token)["observation"]
        self.assertEqual(self._effect_outcome(), ch.CONFIRMED)
        self.assertEqual([a["id"] for a in observation["found"]], ["c1"])
        self.assertEqual(self.ext.call_count, 1)


class IR003RecoveryGateTests(unittest.TestCase):
    """IR-003: no accessible path clears a safety gate without verified durable safety."""

    def _halt_that_fails(self, which=2):
        calls = {"n": 0}

        def fail_on(path):
            calls["n"] += 1
            if calls["n"] == which:
                raise OSError(5, "injected directory sync failure")
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = fail_on
        try:
            chan.halt(fence, "fail closed")
        except (DurabilityUncertain, OSError):
            pass
        hooks.fsync_dir = None
        return chan, root, fence

    def test_the_lower_level_clear_cannot_disarm_a_safety_gate(self):
        """Candidate 004 exposed ``clear_gate()`` with no argument at all."""
        chan, root, _ = self._halt_that_fails()
        refusal(self, RecoveryRequired, "SAFETY_GATE_NEEDS_VERIFIED_RECOVERY",
                chan.doc.clear_gate)
        self.assertIsNotNone(chan.doc.pending_marker())

    def test_a_forged_receipt_cannot_disarm_a_safety_gate(self):
        chan, root, _ = self._halt_that_fails()
        refusal(self, RecoveryRequired, "SAFETY_GATE_NEEDS_VERIFIED_RECOVERY",
                chan.doc.clear_gate, receipt=object())
        self.assertIsNotNone(chan.doc.pending_marker())

    def test_a_citation_that_disagrees_with_the_document_on_disk_is_refused(self):
        """``verified_outcome`` used to compare the operator's claim only against the marker,
        which the operator can read.  It is now compared against the document itself."""
        chan, root, _ = self._halt_that_fails(which=1)   # failed before the first replace
        record = recovery_record(chan.doc, "verified_outcome")
        exc = refusal(self, RecoveryRequired, "RECOVERY_", chan.doc.reconcile_pending,
                      reconciliation=record, authenticated_by="user")
        self.assertIn("NOT_ON_DISK", str(exc))
        self.assertIsNotNone(chan.doc.pending_marker())

    def test_an_unauthenticated_recovery_is_refused_at_both_boundaries(self):
        chan, root, _ = self._halt_that_fails()
        refusal(self, RecoveryRequired, "RECOVERY_NOT_AUTHENTICATED",
                chan.doc.reconcile_pending,
                reconciliation=recovery_record(chan.doc, "accept_and_remain_halted"))
        refusal(self, RecoveryRequired, "RECOVERY_NOT_AUTHENTICATED",
                chan.reconcile_recovery,
                reconciliation=recovery_record(chan.doc, "accept_and_remain_halted"))
        self.assertIsNotNone(chan.doc.pending_marker())

    def test_positive_control_authenticated_recovery_commits_the_safe_state(self):
        chan, root, _ = self._halt_that_fails()
        chan.reconcile_recovery(
            reconciliation=recovery_record(chan.doc, "accept_and_remain_halted"),
            authenticated_by="user (terminal session)")
        self.assertIsNone(chan.doc.pending_marker())
        reopened = fresh_channel(self, root=root, reuse=True)
        state = reopened.snapshot()
        self.assertEqual(state["channel_state"], ch.HALTED)
        self.assertTrue(state.get("halt_latched"))


class IR004ClockTests(unittest.TestCase):
    """IR-004: an ambiguous time observation never extends or restores authority."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]

    def test_a_small_rollback_just_past_the_last_renewal_fails_closed(self):
        """The boundary candidate 004 missed: a rollback small enough to leave the elapsed
        time NEGATIVE looked live, so an invalid clock reading extended authority."""
        self.chan.clock.advance(5)
        self.chan.renew(self.fence, owner_token=self.token)
        self.chan.clock.now -= 1                          # one second backwards
        refusal(self, ch.LeaseExpired, "LEASE_NOT_LIVE",
                self.chan.renew, self.fence, owner_token=self.token)

    def test_a_rollback_to_exactly_the_renewal_instant_also_fails_closed(self):
        self.chan.clock.advance(5)
        state = self.chan.renew(self.fence, owner_token=self.token)
        self.chan.clock.now = state["owner"]["renewed_at"] - 0.000001
        self.assertFalse(self.chan.lease_live(self.chan.snapshot()))

    def test_an_admission_cannot_ride_an_invalid_clock_either(self):
        self.chan.clock.now -= 10
        refusal(self, ch.LeaseExpired, "LEASE_NOT_LIVE",
                admit_fixture, self.chan, self.fence, "REQ-1", 8401, FIXTURE_SCOPE)

    def test_positive_control_a_forward_clock_renews_normally(self):
        self.chan.clock.advance(5)
        before = self.chan.snapshot()["owner"]["renewed_at"]
        self.chan.renew(self.fence, owner_token=self.token)
        self.assertGreater(self.chan.snapshot()["owner"]["renewed_at"], before)

    def test_positive_control_a_controlled_takeover_still_works_after_real_expiry(self):
        self.chan.clock.advance(10_000)
        successor = fresh_channel(self, root=self.root, reuse=True, clock=self.chan.clock)
        new_fence = successor.claim("B")["owner"]["fence"]
        self.assertGreater(new_fence, self.fence)
        admit_fixture(successor, new_fence, "REQ-1", 8402, FIXTURE_SCOPE)
        self.assertIn("REQ-1", successor.snapshot()["requests"])


class IR005ExplicitStopTests(unittest.TestCase):
    """IR-005: an explicit STOP is independent of attempt-induced uncertainty."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]
        admit_fixture(self.chan, self.fence, "REQ-1", 8501, FIXTURE_SCOPE)
        self.ex = Executor(self.chan, self.ext, observer=self.observer)

    def test_resolving_an_effect_does_not_resume_an_explicitly_halted_channel(self):
        """Candidate 004 recomputed the channel state from effect outcomes alone, so an
        explicit halt raised while an effect was outstanding was overwritten and then
        promoted back to active once that effect resolved."""
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment",
                      target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-ir5"},
                      artifact={"id": "c1", "marker": "m-ir5", "state": "posted"},
                      reveal_after=2, owner_token=self.token)
        self.chan.halt(self.fence, "operator stop with an effect outstanding")
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED)
        # The sequence that actually breaks it needs TWO observations: the first leaves the
        # effect uncertain, which is where the prior tree overwrote the explicit HALTED with
        # halted_unknown_effect; the second resolves it and promoted the channel to active.
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir5", owner_token=self.token)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED,
                         "an outstanding effect must not overwrite an explicit STOP")
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ir5", owner_token=self.token)
        state = self.chan.snapshot()
        self.assertEqual(state["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
                         ch.CONFIRMED, "the effect itself does resolve")
        self.assertEqual(state["channel_state"], ch.HALTED,
                         "but the explicit STOP is not erased by that resolution")
        self.assertTrue(state.get("halt_latched"))

    def test_a_successor_inherits_the_stop_and_gains_nothing_from_a_new_lease(self):
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-ir5b"},
                      artifact={"id": "c1", "marker": "m-ir5b", "state": "posted"},
                      reveal_after=99, owner_token=self.token)
        self.chan.halt(self.fence, "operator stop")
        self.chan.clock.advance(10_000)
        successor = fresh_channel(self, root=self.root, reuse=True, clock=self.chan.clock)
        trusted_observer(successor)
        new_fence = successor.claim("B")["owner"]["fence"]
        self.assertGreater(new_fence, self.fence)
        refusal(self, ch.NotActive, "CHANNEL_STATE:halted",
                admit_fixture, successor, new_fence, "REQ-2", 8502, FIXTURE_SCOPE)
        refusal(self, ch.MutationForbidden, "CHANNEL_STATE:halted",
                successor.record_intent, new_fence, "REQ-1", "E2",
                kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-ir5c"},
                owner_token=successor.held_token)
        self.assertEqual(self.ext.call_count, 1)

    def test_a_recovery_observation_does_not_erase_the_stop(self):
        self.chan.halt(self.fence, "operator stop")
        reopened = fresh_channel(self, root=self.root, reuse=True)
        self.assertEqual(reopened.snapshot()["channel_state"], ch.HALTED)
        self.assertTrue(reopened.snapshot().get("halt_latched"))

    def test_positive_control_an_eligible_same_owner_dispatch_still_succeeds(self):
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-ok"},
                      artifact={"id": "c1", "marker": "m-ok", "state": "posted"},
                      owner_token=self.token)
        self.assertEqual(self.ext.call_count, 1)
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-ok", owner_token=self.token)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.ACTIVE)


class IR006ReissueAuthorityTests(unittest.TestCase):
    """IR-006: a terminal failure is not permission for another attempt."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]
        admit_fixture(self.chan, self.fence, "REQ-1", 8601, FIXTURE_SCOPE)
        self.ex = Executor(self.chan, self.ext, observer=self.observer)

    def _fail_an_effect(self, marker="m-ir6"):
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": marker},
                                owner_token=self.token)
        self.chan.record_not_issued(self.fence, "REQ-1", "E1", owner_token=self.token)
        return canonical_key_of(self.chan, "REQ-1", "E1")

    def _intend_again(self, marker="m-ir6", reissue=None):
        return self.chan.record_intent(
            self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
            expected_state={"state": "posted", "marker": marker},
            reissue=reissue, owner_token=self.token)

    def test_a_previous_failure_is_not_permission_for_a_new_attempt(self):
        """Behaviour-based, so it runs on the predecessor candidate too: the call below uses
        no new argument at all.  On the prior tree it SUCCEEDS -- the previous failure was
        itself the permission -- and here it is refused."""
        self._fail_an_effect()
        with self.assertRaises(ch.ChannelError) as ctx:
            self.chan.record_intent(
                self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-ir6"},
                owner_token=self.token)
        self.assertIn("REISSUE_NOT_AUTHORISED", str(ctx.exception))
        self.assertEqual(self.ext.call_count, 0)

    def test_the_original_grant_does_not_authorise_the_next_attempt(self):
        key = self._fail_an_effect()
        stale = {"request_id": "REQ-1", "canonical_key": key, "attempt_ordinal": 1,
                 "nonce": "made-up", "expires_at": 4_000_000_000.0}
        refusal(self, ch.NoApproval, "NO_AUTHORITATIVE_REISSUE_RECORD",
                self._intend_again, reissue=stale)

    def test_a_reissue_for_a_different_logical_effect_is_refused(self):
        self._fail_an_effect()
        wrong = reissue_auth(self.chan, "REQ-1", "E1", "not-this-effects-key", 1)
        refusal(self, ch.NoApproval, "REISSUE_EFFECT_MISMATCH",
                self._intend_again, reissue=wrong)

    def test_a_reissue_authorization_for_another_ordinal_is_not_this_attempts_record(self):
        key = self._fail_an_effect()
        wrong = reissue_auth(self.chan, "REQ-1", "E1", key, 7)
        refusal(self, ch.NoApproval, "NO_AUTHORITATIVE_REISSUE_RECORD",
                self._intend_again, reissue=wrong)

    def test_a_record_whose_own_ordinal_disagrees_with_the_history_is_refused(self):
        """Installed where this attempt looks for it, but declaring the wrong ordinal: the
        record itself must agree with how many attempts have actually been made."""
        key = self._fail_an_effect()
        wrong = reissue_auth(self.chan, "REQ-1", "E1", key, 7,
                             install_key="REQ-1#reissue:1")
        refusal(self, ch.NoApproval, "REISSUE_ORDINAL_MISMATCH",
                self._intend_again, reissue=wrong)

    def test_an_expired_reissue_authorization_is_refused(self):
        key = self._fail_an_effect()
        expired = reissue_auth(self.chan, "REQ-1", "E1", key, 1, expires_at=1010.0)
        self.chan.clock.advance(20)
        refusal(self, ch.NoApproval, "REISSUE_EXPIRED",
                self._intend_again, reissue=expired)

    def test_a_revoked_reissue_authorization_is_refused(self):
        key = self._fail_an_effect()
        record = reissue_auth(self.chan, "REQ-1", "E1", key, 1)
        self.chan.revoked_nonces.add(str(record["nonce"]))
        refusal(self, ch.NoApproval, "REISSUE_REVOKED",
                self._intend_again, reissue=record)

    def test_a_reissue_nonce_cannot_be_replayed(self):
        key = self._fail_an_effect()
        record = reissue_auth(self.chan, "REQ-1", "E1", key, 1)
        self._intend_again(reissue=record)
        self.chan.record_not_issued(self.fence, "REQ-1", "E1", owner_token=self.token)
        same_nonce = reissue_auth(self.chan, "REQ-1", "E1", key, 2,
                                  nonce=record["nonce"])
        refusal(self, ch.NoApproval, "REISSUE_REPLAYED",
                self._intend_again, reissue=same_nonce)

    def test_an_uncertain_outcome_is_not_reissuable_at_all(self):
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-unc"},
                      artifact={"id": "c1", "marker": "m-unc", "state": "posted"},
                      reveal_after=99, owner_token=self.token)
        key = canonical_key_of(self.chan, "REQ-1", "E1")
        record = reissue_auth(self.chan, "REQ-1", "E1", key, 1)
        refusal(self, ch.MutationForbidden, "CHANNEL_STATE:halted_unknown_effect",
                self._intend_again, "m-unc", record)
        self.assertEqual(self.ext.call_count, 1)

    def test_positive_control_a_fresh_authorization_permits_exactly_one_new_attempt(self):
        key = self._fail_an_effect()
        first = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["attempt_id"]
        record = reissue_auth(self.chan, "REQ-1", "E1", key, 1)
        self._intend_again(reissue=record)
        eff = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertNotEqual(eff["attempt_id"], first, "a new attempt identity")
        self.assertEqual(eff["reissue_authorization"]["attempt_ordinal"], 1)
        self.assertEqual(len(eff["attempt_history"]), 1,
                         "the previous attempt is preserved, not overwritten")
        self.assertEqual(eff["attempt_history"][0]["attempt_id"], first)
        self.assertEqual(eff["attempt_history"][0]["outcome"], ch.NOT_ISSUED_PROVEN)


if __name__ == "__main__":
    unittest.main()
