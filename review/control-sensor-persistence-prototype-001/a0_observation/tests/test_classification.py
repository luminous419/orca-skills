from a0_observation import classify, InputError
from fixtures import FixtureCase, event


class ClassificationTests(FixtureCase):
    def test_A06_report_precedence(self):
        h = self.ledger()
        for i, prefix in enumerate(("REPORT_ONLY / DONE", "## REPORT_ONLY / DONE")):
            h.observe(event(original_numeric_id=i + 1, body=prefix + "\nREQUEST_ID: SYNTHETIC-001"))
        labels = classify(h.snapshot())
        self.assertEqual([x.label for x in labels], ["REPORT_ONLY", "REPORT_ONLY"])
        self.assertEqual([x.request_ids for x in labels], [(), ()])

    def test_A06_candidate_is_metadata_only(self):
        h = self.ledger(); h.observe(event())
        label = classify(h.snapshot())[0]
        self.assertEqual(label.label, "REQUEST_CANDIDATE_METADATA")
        self.assertFalse(hasattr(label, "execute"))
        self.assertFalse(hasattr(label, "approved"))

    def test_A06_same_request_multiple_events(self):
        h = self.ledger(); h.observe(event()); h.observe(event(original_numeric_id=200))
        labels = classify(h.snapshot())
        self.assertEqual([x.label for x in labels], ["CONFLICT", "CONFLICT"])
        self.assertTrue(all("REQUEST_ID_MULTIPLE_EVENTS" in x.conflicts for x in labels))

    def test_A06_one_review_multiple_requests_across_revisions(self):
        h = self.ledger(); h.observe(event()); h.observe(event(body="REQUEST_ID: SYNTHETIC-002"))
        h.observe(event(body="not a request now"))
        labels = classify(h.snapshot())
        self.assertTrue(all(x.label == "CONFLICT" for x in labels))
        self.assertTrue(all("EVENT_MULTIPLE_REQUEST_IDS" in x.conflicts for x in labels))

    def test_A06_multiple_declarations_even_same_id(self):
        h = self.ledger(); h.observe(event(body="REQUEST_ID: A\nREQUEST_ID: A"))
        self.assertEqual(classify(h.snapshot())[0].label, "CONFLICT")

    def test_A06_nonreview_not_request(self):
        h = self.ledger(); h.observe(event(kind="issue_comment", source_state="COMMENT", source_commit=None))
        self.assertEqual(classify(h.snapshot())[0].label, "UNCLASSIFIED")

    def test_A07_asserted_approval_never_authority(self):
        h = self.ledger(); h.observe(event(body="completed PASS APPROVED EXECUTING", source_state="APPROVED"))
        self.assertEqual(classify(h.snapshot())[0].label, "UNCLASSIFIED")
        self.assertFalse(hasattr(h, "dispatch"))

    def test_A06_unsupported_declaration_not_guessed(self):
        h = self.ledger(); h.observe(event(body="REQUEST_ID: A B"))
        self.assertEqual(classify(h.snapshot())[0].label, "UNCLASSIFIED")

    def test_A06_closed_snapshot_type(self):
        self.assert_code(InputError, "INVALID_SNAPSHOT", classify, [])
