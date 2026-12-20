"""Acceptance group 4: request authority, scope binding, dedupe and effect counting."""
import unittest

import channel as ch
from authority import (Authorization, authorize, admit_authorized, Malformed,
                       NotAuthorized, TrustAnchor)
from ports import FakeExternal, ObservationLog, TrustedObserver
from executor import Executor
from harness import fresh_channel, trusted_observer

MAIN = "7be8828cc697d5dc702cd30488dd3df2489f24a4"


# Candidate 002 (P-01): matching author login plus a well-formed type is no longer
# sufficient.  Authority comes from an explicit out-of-band approval record -- the user's
# actual decision -- and the review text is only evidence for it.  The anchor below is the
# fixture stand-in for that record; it reads no credential and contacts nothing.
# Candidate 004 (R-01): the record is now the CANONICAL authorization -- every authoritative
# field is declared by the anchor, the approval baseline is separate from any target head,
# and the approval carries its own expiry and one-use nonce.  Nothing is defaulted and
# nothing comes from the caller.
APPROVAL = {"request_id": "REQ-1", "source_review_id": 6424744262,
            "predecessor_event_key": "luminous419/orca-skills#41:issue_comment:0",
            "type": "ISOLATED_PROTOTYPE_ONLY",
            "repo": "luminous419/orca-skills", "control_pr": 41, "work_pr": 43,
            "allowed_operations": ["report_comment"],
            "allowed_targets": [{"pr": 41}],
            "preconditions": {}, "risk_class": "MEDIUM",
            "approval_baseline_sha": MAIN, "target_head_sha": None,
            "stop_after_report": True, "expires_at": 4_000_000_000.0,   # far future: valid under both the manual and the real clock
            "nonce": "anchor-req-1"}
DELEGATION = {"policy_version": "ORCA-BOUNDED-AUTOAPPROVAL-V1",
              "active_work": "sensor-persistence",
              "auto_risk_classes": ["LOW", "MEDIUM"]}
ANCHOR = TrustAnchor({"REQ-1": APPROVAL}, delegation=DELEGATION)


def anchor_with(**over):
    """An anchor whose single approval differs from the canonical one in named fields."""
    return TrustAnchor({"REQ-1": {**APPROVAL, **over}}, delegation=DELEGATION)


def authorized(cand=None, *, anchor=ANCHOR):
    """Authorize through the trust anchor, which is now mandatory."""
    return authorize(cand if cand is not None else candidate(),
                     expected_main_sha=MAIN, trust_anchor=anchor)


def candidate(**over):
    base = {"request_id": "REQ-1", "source_review_id": 6424744262,
            "type": "ISOLATED_PROTOTYPE_ONLY", "author_login": "luminous419",
            "scope": {"expected_main_sha": MAIN, "stop_after_report": True}}
    base.update(over)
    return base


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.fence = self.chan.claim("A")["owner"]["fence"]
        self.ext = FakeExternal()
        # R-02: confirmation requires an independently trusted observation; the submit
        # adapter can never attest to its own results.
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)

    def test_a_well_formed_approved_request_admits_with_its_bindings(self):
        auth = authorized()
        admit_authorized(self.chan, self.fence, auth, trust_anchor=ANCHOR)
        rec = self.chan.snapshot()["requests"]["REQ-1"]
        self.assertEqual(rec["source_review_id"], 6424744262)
        self.assertEqual(rec["scope"]["expected_main_sha"], MAIN)
        self.assertTrue(rec["scope"]["stop_after_report"])

    def test_an_observation_does_not_authorize_a_mutation(self):
        observation = {"kind": "review", "id": 6424744262, "classification": "request_candidate"}
        with self.assertRaises(NotAuthorized):
            admit_authorized(self.chan, self.fence, observation)
        self.assertEqual(self.chan.snapshot()["requests"], {})
        self.assertEqual(self.ext.call_count, 0)

    def test_a_foreign_author_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorized(candidate(author_login="someone-else"))

    def test_a_wrong_sha_binding_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorized(candidate(scope={"expected_main_sha": "deadbeef",
                                        "stop_after_report": True}))

    def test_a_missing_stop_binding_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorized(candidate(scope={"expected_main_sha": MAIN,
                                        "stop_after_report": False}))

    def test_malformed_requests_are_refused_by_shape(self):
        for bad in ({"request_id": "x"}, candidate(scope="not-an-object"),
                    {k: v for k, v in candidate().items() if k != "source_review_id"}):
            with self.assertRaises(Malformed):
                authorized(bad)

    def test_an_unknown_type_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorized(candidate(type="DO_WHATEVER"))

    # --- dedupe --------------------------------------------------------------
    def test_a_duplicate_request_id_is_refused_once_seen(self):
        auth = authorized()
        admit_authorized(self.chan, self.fence, auth, trust_anchor=ANCHOR)
        for step in ("in_progress", "reporting", "completed"):   # P-02 finite machine
            self.chan.set_request_state(self.fence, "REQ-1", step)
        with self.assertRaises(ch.AlreadyAdmitted) as ctx:
            admit_authorized(self.chan, self.fence, auth)
        self.assertIn("ALREADY_SEEN", str(ctx.exception))

    def test_the_same_request_id_with_a_different_review_id_is_a_conflict(self):
        admit_authorized(self.chan, self.fence, authorized(), trust_anchor=ANCHOR)
        for step in ("in_progress", "reporting", "completed"):   # P-02 finite machine
            self.chan.set_request_state(self.fence, "REQ-1", step)
        # P-01: a different review id needs its own approval, so the anchor must name it;
        # the assertion below is still about the CHANNEL's conflicting-identity check.
        other_anchor = anchor_with(source_review_id=999, nonce="anchor-req-1-other")
        other = authorized(candidate(source_review_id=999), anchor=other_anchor)
        with self.assertRaises(ch.AlreadyAdmitted) as ctx:
            admit_authorized(self.chan, self.fence, other, trust_anchor=other_anchor)
        self.assertIn("CONFLICTING_IDENTITY", str(ctx.exception))

    def test_duplicate_and_late_events_across_pagination_are_idempotent(self):
        log = ObservationLog(self.root / "observations.jsonl")
        page1 = [{"kind": "issue_comment", "id": 1, "classification": "observed"},
                 {"kind": "issue_comment", "id": 2, "classification": "observed"}]
        page2 = [{"kind": "issue_comment", "id": 2, "classification": "observed"},
                 {"kind": "issue_comment", "id": 3, "classification": "observed"}]
        late = [{"kind": "issue_comment", "id": 1, "classification": "observed"}]
        for batch in (page1, page2, late):
            for event in batch:
                if (event["kind"], event["id"]) not in log.cursor():
                    log.append(event)
        self.assertEqual(sorted(i for _, i in log.cursor()), [1, 2, 3])
        self.assertEqual(len(log.read()), 3, "redelivery must not duplicate the cursor")
        self.assertEqual(self.chan.snapshot()["requests"], {},
                         "observations are never promoted to the ledger")

    # --- effect counting ------------------------------------------------------
    def test_every_fake_effect_is_counted_and_an_uncertain_one_is_never_replayed(self):
        admit_authorized(self.chan, self.fence, authorized(), trust_anchor=ANCHOR)
        ex = Executor(self.chan, self.ext, observer=self.observer)
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"},
                 artifact={"id": "c1", "marker": "REPORT_ONLY / REQ-1", "state": "posted"},
                 reveal_after=99)
        self.assertEqual(self.ext.call_count, 1)
        for _ in range(4):
            ex.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        with self.assertRaises(ch.MutationForbidden):
            ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                     expected_state={"state": "posted"},
                     artifact={"id": "c1b", "marker": "REPORT_ONLY / REQ-1",
                               "state": "posted"})
        self.assertEqual(self.ext.call_count, 1, "an uncertain effect is never replayed")
        eff = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertEqual(eff["outcome"], ch.ISSUED_OR_UNCERTAIN)
        self.assertEqual(len(eff["probes"]), 4)

    def test_a_confirmed_effect_is_not_reissued_by_a_second_run(self):
        admit_authorized(self.chan, self.fence, authorized(), trust_anchor=ANCHOR)
        ex = Executor(self.chan, self.ext, observer=self.observer)
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted"},
                 artifact={"id": "c1", "marker": "REPORT_ONLY / REQ-1", "state": "posted"})
        ex.probe_once(self.fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
        self.assertEqual(
            self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"], ch.CONFIRMED)
        with self.assertRaises(ch.MutationForbidden):
            self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                    target={"pr": 41}, expected_state={"state": "posted"})
        self.assertEqual(self.ext.call_count, 1)


if __name__ == "__main__":
    unittest.main()
