"""Integrated correction 003 -- group B: evidence (R-02/G-2) and the dishonest adapter.

The submit adapter is UNTRUSTED by construction here.  A separate trusted observer attests
to what it actually listed, and these tests fix the boundary: content a dishonest adapter can
fabricate versus an attestation it cannot produce.  The attestation is a FIXTURE token, not a
signature; nothing here is a cryptographic or host-level guarantee.
"""
import unittest

import channel as ch
from executor import Executor
from ports import FakeExternal, TrustedObserver, DefinitiveRejection
from harness import (fresh_channel, admit as admit_fixture, SCOPE, trusted_observer,
                     attested, OBSERVER_SECRET)

FIXTURE_SCOPE = dict(SCOPE)


def refusal(case, exc_type, fragment, fn, *args, **kw):
    with case.assertRaises(exc_type) as ctx:
        fn(*args, **kw)
    case.assertIn(fragment, str(ctx.exception))
    return ctx.exception


class B1ObservedEvidenceTests(unittest.TestCase):
    """N6, N7, T-N4: only an independently attested, complete listing is evidence."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.token = self.chan.held_token
        admit_fixture(self.chan, self.fence, "REQ-1", 9301, FIXTURE_SCOPE)
        self.ex = Executor(self.chan, self.ext, observer=self.observer)
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": "m-e1"},
                      artifact={"id": "c1", "marker": "m-e1", "state": "posted"},
                      reveal_after=99)
        self.attempt = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
            "marked_attempt_id"]

    def _effect_outcome(self):
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"]

    def _assessment(self):
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
            "last_probe_assessment"]

    def _artifact(self, **over):
        base = {"id": "c1", "marker": "m-e1", "state": "posted", "pr": 41,
                "kind": "report_comment", "attempt_id": self.attempt}
        base.update(over)
        return base

    def test_no_attempt_id_is_ever_sent_to_the_observation_source(self):
        """The structural half of G-2, strengthened by IR-002.

        The prober never tells the observation source which attempt it hopes to find -- and
        the trusted observer no longer goes through the adapter's reporting surface at all,
        so there is nothing for a dishonest adapter to echo back.  Both halves are asserted:
        the adapter's probe is not used by the trusted path, and if it is used directly its
        inputs carry only the marker.
        """
        before = len(self.ext.asked)
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-e1", owner_token=self.token)
        self.assertEqual(len(self.ext.asked), before,
                         "the trusted observer must not query the untrusted adapter")
        self.ext.probe("m-e1")                      # the untrusted surface, used directly
        for asked in self.ext.asked:
            self.assertEqual(set(asked), {"marker"})
            self.assertNotIn("attempt_id", asked)

    def test_tn4_an_observation_from_an_unknown_observer_is_not_evidence(self):
        self.chan.record_probe(self.fence, "REQ-1", "E1",
                               attested("m-e1", [self._artifact()],
                                        observer_id="nobody-i-know"),
                               owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("OBSERVER_NOT_TRUSTED", self._assessment()["rejected_for"])

    def test_n6_a_forged_attestation_is_not_evidence(self):
        forged = attested("m-e1", [self._artifact()], secret="not-the-real-token")
        self.chan.record_probe(self.fence, "REQ-1", "E1", forged, owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("OBSERVATION_ATTESTATION_INVALID", self._assessment()["rejected_for"])

    def test_n6b_a_dishonest_adapter_cannot_confirm_by_fabricating_content(self):
        """The adapter may fabricate an artifact that looks perfect.  It still cannot attest
        to having observed it, so the effect stays uncertain and halted."""
        self.ext.artifacts.append(self._artifact(id="fabricated"))
        raw = self.ext.probe("m-e1")
        self.chan.record_probe(self.fence, "REQ-1", "E1", raw, owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)
        self.assertIn("EVIDENCE_NOT_OBSERVED", self._assessment()["rejected_for"])

    def test_n7_a_listing_whose_cursor_did_not_terminate_never_confirms(self):
        self.chan.record_probe(self.fence, "REQ-1", "E1",
                               attested("m-e1", [self._artifact()], complete=False),
                               owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("EVIDENCE_COMPLETENESS_UNPROVEN", self._assessment()["rejected_for"])

    def test_n7b_a_complete_flag_with_a_truncated_cursor_is_not_completeness(self):
        """``complete: true`` is an assertion; the terminating cursor is the proof."""
        self.chan.record_probe(self.fence, "REQ-1", "E1",
                               attested("m-e1", [self._artifact()], complete=True,
                                        cursor="TRUNCATED"),
                               owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("EVIDENCE_COMPLETENESS_UNPROVEN", self._assessment()["rejected_for"])

    def test_an_attempt_id_supplied_by_the_caller_is_refused_as_self_asserted(self):
        result = attested("m-e1", [self._artifact()])
        result["attempt_id"] = self.attempt
        self.chan.record_probe(self.fence, "REQ-1", "E1", result, owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertIn("ATTEMPT_SELF_ASSERTED", self._assessment()["rejected_for"])

    def test_an_artifact_without_an_observed_attempt_never_confirms(self):
        a = self._artifact(); a.pop("attempt_id")
        self.chan.record_probe(self.fence, "REQ-1", "E1", attested("m-e1", [a]),
                               owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertEqual(self._assessment()["matching"], 0)

    def test_the_marker_no_evidence_case_stays_uncertain_and_halted(self):
        """A complete, trusted listing that found nothing proves nothing about an attempt
        that was already marked: absence is not failure."""
        self.chan.record_probe(self.fence, "REQ-1", "E1", attested("m-e1", []),
                               owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.ISSUED_OR_UNCERTAIN)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED_UNKNOWN_EFFECT)

    def test_p3_positive_control_observed_complete_evidence_confirms(self):
        self.ext.artifacts.append(self._artifact())
        self.chan.record_probe(self.fence, "REQ-1", "E1",
                               attested("m-e1", [self._artifact()]),
                               owner_token=self.token)
        self.assertEqual(self._effect_outcome(), ch.CONFIRMED)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.ACTIVE)
        self.assertEqual(self.ext.call_count, 1)


class B2RejectionAndConflictTests(unittest.TestCase):
    """N8, N9, corrected P6: every disposition that restores authority needs cited evidence."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.token = self.chan.held_token
        admit_fixture(self.chan, self.fence, "REQ-1", 9401, FIXTURE_SCOPE)
        self.ex = Executor(self.chan, self.ext, observer=self.observer)

    def _issue(self, marker="m-r", duplicate=False, reveal_after=0):
        self.ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                      expected_state={"state": "posted", "marker": marker},
                      artifact={"id": "c1", "marker": marker, "state": "posted"},
                      duplicate=duplicate, reveal_after=reveal_after)
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
            "marked_attempt_id"]

    def test_n8_an_unrecognised_rejection_contract_decides_nothing(self):
        attempt = self._issue(reveal_after=99)
        refusal(self, ch.EvidenceRejected, "REJECTION_CONTRACT_UNRECOGNISED",
                self.chan.record_definitive_rejection, self.fence, "REQ-1", "E1",
                contract="the adapter said no", evidence={"contract_id": "trust_me"},
                owner_token=self.token)
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.ISSUED_OR_UNCERTAIN)

    def test_n8b_a_recognised_contract_without_a_cited_observation_is_unverified(self):
        attempt = self._issue(reveal_after=99)
        refusal(self, ch.EvidenceRejected, "REJECTION_UNVERIFIED",
                self.chan.record_definitive_rejection, self.fence, "REQ-1", "E1",
                contract="no deferred completion",
                evidence={"contract_id": "no_deferred_completion",
                          "attempt_id": attempt},
                owner_token=self.token)

    def test_n8c_a_rejection_contradicted_by_an_observed_artifact_is_refused(self):
        attempt = self._issue()
        observation = self.ex.probe_once(self.fence, "REQ-1", "E1", "m-r",
                                         owner_token=self.token)["observation"]
        refusal(self, ch.EvidenceRejected, "REJECTION_CONTRADICTED",
                self.chan.record_definitive_rejection, self.fence, "REQ-1", "E1",
                contract="no deferred completion",
                evidence={"contract_id": "no_deferred_completion",
                          "attempt_id": attempt,
                          "probe_ref": observation["attestation"]},
                owner_token=self.token)

    def test_n9_a_conflict_cannot_be_resolved_by_citing_a_probe_that_was_never_recorded(self):
        self._issue(duplicate=True)
        self.ex.probe_once(self.fence, "REQ-1", "E1", "m-r", owner_token=self.token)
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.CONFLICTING)
        refusal(self, ch.ConflictUnresolved, "CONFLICT_EVIDENCE_NOT_CITED",
                self.chan.reconcile_conflict, self.fence, "REQ-1", "E1",
                owner_token=self.token,
                reconciliation={"decided_by": "user", "decision": "accept_artifact",
                                "evidence": {"probe_ref": "made-up",
                                             "artifacts_considered": ["c1", "c1-dup"],
                                             "observed_at": 1},
                                "authoritative_artifact": "c1"})

    def test_n9b_an_artifact_that_was_never_observed_cannot_be_authoritative(self):
        self._issue(duplicate=True)
        observation = self.ex.probe_once(self.fence, "REQ-1", "E1", "m-r",
                                         owner_token=self.token)["observation"]
        refusal(self, ch.ConflictUnresolved, "AUTHORITATIVE_ARTIFACT_NOT_OBSERVED",
                self.chan.reconcile_conflict, self.fence, "REQ-1", "E1",
                owner_token=self.token,
                reconciliation={"decided_by": "user", "decision": "accept_artifact",
                                "evidence": {"probe_ref": observation["attestation"],
                                             "artifacts_considered": ["c1"],
                                             "observed_at": 1},
                                "authoritative_artifact": "never-seen"})

    def test_p6_corrected_an_unauthenticated_treat_as_failed_must_refuse(self):
        """The predecessor report put ``treat_as_failed`` on the reduce-only side.  It is
        not: it makes a FRESH effect legal, so it is authority-restoring and needs the owner
        token like every other restoring transition."""
        self._issue(duplicate=True)
        observation = self.ex.probe_once(self.fence, "REQ-1", "E1", "m-r",
                                         owner_token=self.token)["observation"]
        # "unauthenticated" is a process that holds no lease token -- a restarted owner that
        # lost it, or any other process -- not merely a call that omits the argument.
        impostor = fresh_channel(self, root=self.root, reuse=True)
        trusted_observer(impostor)
        refusal(self, ch.NotOwner, "OWNER_TOKEN_ABSENT",
                impostor.reconcile_conflict, self.fence, "REQ-1", "E1",
                reconciliation={"decided_by": "user", "decision": "treat_as_failed",
                                "evidence": {"probe_ref": observation["attestation"],
                                             "artifacts_considered": ["c1"],
                                             "observed_at": 1}})
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.CONFLICTING, "the conflict still stands")

    def test_p6b_treat_as_failed_is_refused_while_artifacts_of_this_attempt_exist(self):
        self._issue(duplicate=True)
        observation = self.ex.probe_once(self.fence, "REQ-1", "E1", "m-r",
                                         owner_token=self.token)["observation"]
        refusal(self, ch.ConflictUnresolved, "CANNOT_TREAT_AS_FAILED",
                self.chan.reconcile_conflict, self.fence, "REQ-1", "E1",
                owner_token=self.token,
                reconciliation={"decided_by": "user", "decision": "treat_as_failed",
                                "evidence": {"probe_ref": observation["attestation"],
                                             "artifacts_considered": ["c1"],
                                             "observed_at": 1}})

    def test_p6c_positive_control_authenticated_accept_artifact_with_cited_evidence(self):
        self._issue(duplicate=True)
        observation = self.ex.probe_once(self.fence, "REQ-1", "E1", "m-r",
                                         owner_token=self.token)["observation"]
        ids = [a["id"] for a in observation["found"]]
        self.chan.reconcile_conflict(
            self.fence, "REQ-1", "E1", owner_token=self.token,
            reconciliation={"decided_by": "user", "decision": "accept_artifact",
                            "evidence": {"probe_ref": observation["attestation"],
                                         "artifacts_considered": ids,
                                         "observed_at": 1},
                            "authoritative_artifact": ids[0]})
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.CONFIRMED)
        self.assertEqual(self.ext.call_count, 1)


if __name__ == "__main__":
    unittest.main()
