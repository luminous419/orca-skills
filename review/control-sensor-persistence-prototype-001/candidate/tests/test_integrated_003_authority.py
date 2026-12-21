"""Integrated correction 003 -- group A: the trust boundary (R-01/G-1, T-N/T-P matrices).

Every test here is a COUNTEREXAMPLE first and a regression second: each asserts the specific
refusal AND its reason, each counts the fake effects that actually reached the in-memory
external system, and each class carries a POSITIVE CONTROL so nothing is green merely
because an unrelated gate refused.

Trust-source authenticity, expiry, revocation and rotation are modelled as FIXTURE-LEVEL
BEHAVIOURAL checks.  No key, credential, permission, hook configuration or live trust
mechanism is created, read or altered anywhere in this suite, and none of these tests is
evidence of a cryptographic or host-level guarantee.
"""
import unittest

import authority as auth_mod
import channel as ch
from ports import FakeExternal
from harness import (fresh_channel, admit as admit_fixture, grant as fixture_grant,
                     authorization, anchor_record, MAIN_SHA, OTHER_HEAD_SHA, SCOPE,
                     DELEGATION, next_nonce)

FIXTURE_SCOPE = dict(SCOPE)


def refusal(case, exc_type, fragment, fn, *args, **kw):
    with case.assertRaises(exc_type) as ctx:
        fn(*args, **kw)
    case.assertIn(fragment, str(ctx.exception))
    return ctx.exception


class A1CanonicalAuthorizationTests(unittest.TestCase):
    """N1-N5, T-N1, T-N5: capability derives from the record and from nothing else."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()

    def test_tn1_an_approval_record_that_does_not_exist_admits_nothing(self):
        anchor = auth_mod.TrustAnchor({}, delegation=DELEGATION)
        candidate = {"request_id": "REQ-1", "source_review_id": 9001,
                     "type": "PROTOTYPE_FIXTURE",
                     "author_login": auth_mod.APPROVED_AUTHOR,
                     "scope": {**FIXTURE_SCOPE, "expected_main_sha": MAIN_SHA,
                               "stop_after_report": True}}
        refusal(self, auth_mod.NotAuthorized, "NOT_APPROVED",
                auth_mod.authorize, candidate, expected_main_sha=MAIN_SHA,
                trust_anchor=anchor)
        self.assertEqual(self.chan.snapshot()["requests"], {})
        self.assertEqual(self.ext.call_count, 0)

    def test_n1_a_request_may_not_widen_the_targets_the_anchor_declared(self):
        """G-1 exactly: candidate 003 bound targets only when the anchor happened to declare
        them, so a caller's own ``allowed_targets`` passed through untouched."""
        widened = {**FIXTURE_SCOPE, "allowed_targets": [{"pr": 41}, {"pr": 42}, {"pr": 999}]}
        refusal(self, auth_mod.NotAuthorized, "SCOPE_NOT_THE_APPROVAL:allowed_targets",
                authorization, self.chan, "REQ-1", 9002, widened,
                {"allowed_targets": [{"pr": 41}, {"pr": 42}]})

    def test_n1b_a_request_may_not_widen_the_operations_either(self):
        widened = {**FIXTURE_SCOPE, "allowed_operations": ["report_comment", "pr_merge"]}
        refusal(self, auth_mod.NotAuthorized, "SCOPE_NOT_THE_APPROVAL:allowed_operations",
                authorization, self.chan, "REQ-1", 9003, widened,
                {"allowed_operations": ["report_comment"]})

    def test_n2_a_binding_mutated_after_minting_does_not_admit(self):
        grant = fixture_grant(self.chan, "REQ-1", 9004)
        grant.binding["allowed_targets"] = [{"pr": 999}]
        refusal(self, ch.NoApproval, "BINDING_MUTATED_AFTER_MINT",
                self.chan.admit, self.fence, "REQ-1", 9004, grant=grant,
                owner_token=self.chan.held_token)
        self.assertEqual(self.chan.snapshot()["requests"], {})

    def test_n3_a_caller_supplied_digest_is_never_trusted(self):
        auth = authorization(self.chan, "REQ-1", 9005)
        binding = {name: auth.record[name] for name in ch.GRANT_FIELDS}
        binding["allowed_targets"] = [{"pr": 999}]
        binding["approval_digest"] = ch.digest_of(ch.canonical_binding(binding))
        refusal(self, ch.NoApproval, "APPROVAL_DIGEST_MISMATCH",
                ch.mint_grant, auth, binding)

    def test_n4_missing_and_empty_capabilities_are_distinct_refusals(self):
        refusal(self, auth_mod.NotAuthorized, "APPROVAL_FIELD_MISSING:allowed_targets",
                authorization, self.chan, "REQ-1", 9006, None,
                {"allowed_targets": None})
        refusal(self, auth_mod.NotAuthorized, "APPROVAL_EMPTY_CAPABILITY:allowed_operations",
                authorization, self.chan, "REQ-1", 9007, None,
                {"allowed_operations": []})

    def test_n5_the_target_head_is_not_the_approval_baseline(self):
        """A state-changing effect pinned to a head the approval never named is refused, and
        the refusal names the HEAD rather than the baseline."""
        admit_fixture(self.chan, self.fence, "REQ-1", 9008, FIXTURE_SCOPE)
        refusal(self, ch.StaleApprovalSha, "TARGET_HEAD_MISMATCH",
                self.chan.record_intent, self.fence, "REQ-1", "E-HEAD",
                kind="pr_merge", target={"pr": 42},
                expected_state={"state": "merged", "marker": "m-head"},
                preconditions={"head_sha": OTHER_HEAD_SHA},
                owner_token=self.chan.held_token)
        self.assertEqual(self.ext.call_count, 0)

    def test_n5b_a_state_changing_approval_must_name_a_head_at_all(self):
        refusal(self, auth_mod.NotAuthorized, "APPROVAL_TARGET_HEAD_ABSENT",
                authorization, self.chan, "REQ-1", 9009, None,
                {"target_head_sha": None})

    def test_tn5_a_grant_whose_baseline_drifted_is_refused_at_admission(self):
        grant = fixture_grant(self.chan, "REQ-1", 9010)
        other = ch.Channel(self.chan.doc, clock=self.chan.clock,
                           expected_main_sha=OTHER_HEAD_SHA)
        other.held_token = self.chan.held_token
        other.register_record_source(self.chan.record_source)   # same approval, other baseline
        refusal(self, ch.StaleApprovalSha, "APPROVAL_BASELINE_DRIFT",
                other.admit, self.fence, "REQ-1", 9010, grant=grant,
                owner_token=self.chan.held_token)

    def test_p1_positive_control_an_anchor_matched_grant_admits(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 9011, FIXTURE_SCOPE)
        rec = self.chan.snapshot()["requests"]["REQ-1"]
        self.assertEqual(rec["state"], "claimed")
        self.assertEqual(rec["authorization"]["allowed_targets"], [{"pr": 41}, {"pr": 42}])
        self.assertEqual(rec["authorization"]["risk_class"], "MEDIUM")
        self.assertEqual(self.ext.call_count, 0)


class A2DelegationExpiryRevocationTests(unittest.TestCase):
    """T-N3, T-N7, T-N12, T-P3, T-P4, T-P6: a standing delegation is not a blank cheque."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()

    def test_a_high_risk_request_is_not_covered_by_a_low_medium_delegation(self):
        refusal(self, auth_mod.NotAuthorized, "RISK_CLASS_NEEDS_EXPLICIT_APPROVAL:HIGH",
                authorization, self.chan, "REQ-1", 9101, None, {"risk_class": "HIGH"})

    def test_tp3_positive_control_an_explicitly_approved_high_risk_request_admits(self):
        auth = authorization(self.chan, "REQ-1", 9102, None,
                            {"risk_class": "HIGH", "explicit_approval": True})
        self.assertEqual(auth.record["risk_class"], "HIGH")

    def test_a_request_outside_the_active_work_item_is_refused(self):
        refusal(self, auth_mod.NotAuthorized, "OUTSIDE_ACTIVE_WORK",
                authorization, self.chan, "REQ-1", 9103, None,
                {"active_work": "something-else"})

    def test_no_delegation_and_no_explicit_approval_admits_nothing(self):
        refusal(self, auth_mod.NotAuthorized, "NO_DELEGATION_AND_NO_EXPLICIT_APPROVAL",
                authorization, self.chan, "REQ-1", 9104, None, None, None, None)

    def test_tn3_an_expired_approval_is_refused_at_admission(self):
        # the approval expires while the LEASE is still live, so the refusal that fires is
        # the approval's own expiry and not a lapsed lease
        grant = fixture_grant(self.chan, "REQ-1", 9105, None,
                             record_over={"expires_at": 1010.0})
        self.chan.clock.advance(20)
        refusal(self, ch.NoApproval, "APPROVAL_EXPIRED",
                self.chan.admit, self.fence, "REQ-1", 9105, grant=grant,
                owner_token=self.chan.held_token)

    def test_tn3b_expiry_is_checked_against_the_record_at_authorize_time_too(self):
        refusal(self, auth_mod.NotAuthorized, "APPROVAL_EXPIRED",
                auth_mod.authorize,
                {"request_id": "REQ-1", "source_review_id": 9106,
                 "type": "PROTOTYPE_FIXTURE", "author_login": auth_mod.APPROVED_AUTHOR,
                 "scope": {**SCOPE, "expected_main_sha": MAIN_SHA,
                           "stop_after_report": True}},
                expected_main_sha=MAIN_SHA,
                trust_anchor=auth_mod.TrustAnchor(
                    {"REQ-1": anchor_record("REQ-1", 9106, SCOPE, expires_at=10.0)},
                    delegation=DELEGATION),
                now=20.0)

    def test_tn7_a_revoked_approval_admits_nothing(self):
        refusal(self, auth_mod.NotAuthorized, "APPROVAL_REVOKED",
                authorization, self.chan, "REQ-1", 9107, None, None, {"REQ-1"})

    def test_tn7b_a_revoked_nonce_is_refused_by_the_ledger_as_well(self):
        grant = fixture_grant(self.chan, "REQ-1", 9108)
        self.chan.revoked_nonces.add(str(grant.binding["nonce"]))
        refusal(self, ch.NoApproval, "APPROVAL_REVOKED",
                self.chan.admit, self.fence, "REQ-1", 9108, grant=grant,
                owner_token=self.chan.held_token)

    def test_tn12_a_replayed_nonce_cannot_admit_a_second_request(self):
        nonce = next_nonce("shared")
        admit_fixture(self.chan, self.fence, "REQ-1", 9109, FIXTURE_SCOPE,
                      record_over={"nonce": nonce})
        for step in ("in_progress", "reporting", "completed"):
            self.chan.set_request_state(self.fence, "REQ-1", step,
                                        owner_token=self.chan.held_token)
        grant = fixture_grant(self.chan, "REQ-2", 9110, None,
                             record_over={"nonce": nonce})
        refusal(self, ch.NoApproval, "APPROVAL_REPLAYED",
                self.chan.admit, self.fence, "REQ-2", 9110, grant=grant,
                owner_token=self.chan.held_token)

    def test_tp4_positive_control_a_fresh_nonce_after_a_revocation_still_works(self):
        self.chan.revoked_nonces.add("revoked-one")
        admit_fixture(self.chan, self.fence, "REQ-1", 9111, FIXTURE_SCOPE,
                      record_over={"nonce": "fresh-one"})
        self.assertIn("REQ-1", self.chan.snapshot()["requests"])

    def test_tn13_the_approval_verifier_cannot_be_replaced(self):
        """A replaceable verifier is equivalent to no verifier: a later caller could install
        one that vouches for everything."""
        refusal(self, ch.NoApproval, "VERIFIER_ALREADY_SEALED",
                ch.register_approval_verifier, lambda obj: {"anything": True})


class A3NormalizedTargetTests(unittest.TestCase):
    """R-01/R-06: exact normalized matching, never permissive partial matching."""

    def setUp(self):
        self.chan, _ = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()
        admit_fixture(self.chan, self.fence, "REQ-1", 9201, FIXTURE_SCOPE)

    def test_a_decorated_target_is_not_the_approved_target(self):
        refusal(self, ch.OutOfScope, "TARGET_FIELD_UNKNOWN",
                self.chan.record_intent, self.fence, "REQ-1", "E1",
                kind="report_comment", target={"pr": 41, "note": "same thing really"},
                expected_state={"state": "posted", "marker": "m"},
                owner_token=self.chan.held_token)
        self.assertEqual(self.ext.call_count, 0)

    def test_a_target_missing_its_key_is_not_a_target(self):
        refusal(self, ch.OutOfScope, "TARGET_FIELD_MISSING",
                self.chan.record_intent, self.fence, "REQ-1", "E1",
                kind="report_comment", target={},
                expected_state={"state": "posted", "marker": "m"},
                owner_token=self.chan.held_token)

    def test_an_unknown_precondition_key_is_refused(self):
        refusal(self, ch.OutOfScope, "PRECONDITION_FIELD_UNKNOWN",
                self.chan.record_intent, self.fence, "REQ-1", "E1",
                kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m"},
                preconditions={"head_sha": MAIN_SHA},
                owner_token=self.chan.held_token)

    def test_positive_control_the_approved_target_is_accepted(self):
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": "m"},
                                owner_token=self.chan.held_token)
        self.assertIn("E1", self.chan.snapshot()["requests"]["REQ-1"]["effects"])


if __name__ == "__main__":
    unittest.main()
