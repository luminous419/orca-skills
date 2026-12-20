"""Acceptance group 4: request authority, scope binding, dedupe and effect counting."""
import unittest

import channel as ch
from authority import (Authorization, authorize, admit_authorized, Malformed,
                       NotAuthorized)
from ports import FakeExternal, ObservationLog
from executor import Executor
from harness import fresh_channel

MAIN = "7be8828cc697d5dc702cd30488dd3df2489f24a4"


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

    def test_a_well_formed_approved_request_admits_with_its_bindings(self):
        auth = authorize(candidate(), expected_main_sha=MAIN)
        admit_authorized(self.chan, self.fence, auth)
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
            authorize(candidate(author_login="someone-else"), expected_main_sha=MAIN)

    def test_a_wrong_sha_binding_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorize(candidate(scope={"expected_main_sha": "deadbeef",
                                       "stop_after_report": True}),
                      expected_main_sha=MAIN)

    def test_a_missing_stop_binding_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorize(candidate(scope={"expected_main_sha": MAIN,
                                       "stop_after_report": False}),
                      expected_main_sha=MAIN)

    def test_malformed_requests_are_refused_by_shape(self):
        for bad in ({"request_id": "x"}, candidate(scope="not-an-object"),
                    {k: v for k, v in candidate().items() if k != "source_review_id"}):
            with self.assertRaises(Malformed):
                authorize(bad, expected_main_sha=MAIN)

    def test_an_unknown_type_is_refused(self):
        with self.assertRaises(NotAuthorized):
            authorize(candidate(type="DO_WHATEVER"), expected_main_sha=MAIN)

    # --- dedupe --------------------------------------------------------------
    def test_a_duplicate_request_id_is_refused_once_seen(self):
        auth = authorize(candidate(), expected_main_sha=MAIN)
        admit_authorized(self.chan, self.fence, auth)
        self.chan.set_request_state(self.fence, "REQ-1", "completed")
        with self.assertRaises(ch.AlreadyAdmitted) as ctx:
            admit_authorized(self.chan, self.fence, auth)
        self.assertIn("ALREADY_SEEN", str(ctx.exception))

    def test_the_same_request_id_with_a_different_review_id_is_a_conflict(self):
        admit_authorized(self.chan, self.fence, authorize(candidate(), expected_main_sha=MAIN))
        self.chan.set_request_state(self.fence, "REQ-1", "completed")
        other = authorize(candidate(source_review_id=999), expected_main_sha=MAIN)
        with self.assertRaises(ch.AlreadyAdmitted) as ctx:
            admit_authorized(self.chan, self.fence, other)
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
        admit_authorized(self.chan, self.fence, authorize(candidate(), expected_main_sha=MAIN))
        ex = Executor(self.chan, self.ext)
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
        admit_authorized(self.chan, self.fence, authorize(candidate(), expected_main_sha=MAIN))
        ex = Executor(self.chan, self.ext)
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
