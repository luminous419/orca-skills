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



class GrammarRegressionTests(FixtureCase):
    def label(self, body, **updates):
        from a0_observation import create_new
        from fixtures import LEDGER_ID
        self.case_number = getattr(self, "case_number", 0) + 1
        with create_new(str(self.parent / ("case-" + str(self.case_number))), LEDGER_ID) as h:
            h.observe(event(body=body, **updates))
            return classify(h.snapshot())[0]

    def assert_labels(self, bodies, expected):
        for body in bodies:
            with self.subTest(body=body):
                self.assertEqual(self.label(body).label, expected)

    def test_plain_and_balanced_bold_requests(self):
        self.assert_labels(("REQUEST_ID: A", "**REQUEST_ID: A**", "REQUEST_ID:\tA", "**REQUEST_ID:A**"),
                           "REQUEST_CANDIDATE_METADATA")

    def test_all_supported_report_headers_win(self):
        for prefix in ("", "# ", "## ", "###### "):
            for header in ("REPORT_ONLY / DONE", "**REPORT_ONLY / DONE**"):
                with self.subTest(prefix=prefix, header=header):
                    result = self.label(prefix + header + "\n**REQUEST_ID: A**\nREQUEST_ID: B")
                    self.assertEqual((result.label, result.request_ids), ("REPORT_ONLY", ()))

    def test_bold_report_single_later_request(self):
        self.assert_labels(("**REPORT_ONLY / DONE**\nREQUEST_ID: A",), "REPORT_ONLY")

    def test_malformed_report_headers_cannot_promote_later_request(self):
        for header in ("**REPORT_ONLY / DONE", "REPORT_ONLY / DONE**", "*REPORT_ONLY / DONE**",
                       "## **REPORT_ONLY / DONE", "REPORT_ONLY / INVALID ID"):
            with self.subTest(header=header):
                self.assertEqual(self.label(header + "\nREQUEST_ID: A").label, "UNCLASSIFIED")

    def test_indented_fences_and_longer_closing_fence(self):
        tick = chr(96)
        body = "   " + tick * 3 + "python\nREQUEST_ID: EXAMPLE\n  " + tick * 4 + "\nREQUEST_ID: REAL"
        result = self.label(body)
        self.assertEqual((result.label, result.request_ids), ("REQUEST_CANDIDATE_METADATA", ("REAL",)))

    def test_newline_and_blank_line_binding_rejected(self):
        self.assert_labels(("REQUEST_ID:\nA", "REQUEST_ID:\n\nA", "**REQUEST_ID:\nA**"), "UNCLASSIFIED")

    def test_unbalanced_mismatched_and_label_only_emphasis(self):
        self.assert_labels(("**REQUEST_ID: A", "REQUEST_ID: A**", "*REQUEST_ID: A**",
                            "**REQUEST_ID: A*", "*REQUEST_ID: A*", "***REQUEST_ID: A***",
                            "**REQUEST_ID:** A"), "UNCLASSIFIED")

    def test_fenced_examples_and_unclosed_fences(self):
        tick = chr(96)
        self.assert_labels((tick * 3 + "\nREQUEST_ID: A\n" + tick * 3,
                            "~~~text\nREQUEST_ID: A\n~~~",
                            tick * 3 + "\nREQUEST_ID: A",
                            tick * 4 + "\n" + tick * 3 + "\nREQUEST_ID: A",
                            tick * 3 + "\n~~~\nREQUEST_ID: A",
                            tick * 3 + "\nREPORT_ONLY / DONE\nREQUEST_ID: A\n" + tick * 3),
                           "UNCLASSIFIED")

    def test_quoted_and_indented_examples_with_continuations(self):
        self.assert_labels(("> REQUEST_ID: A", "> example\nREQUEST_ID: A",
                            "  > example\n**REQUEST_ID: A**", "    REQUEST_ID: A",
                            "\tREQUEST_ID: A", "    example\nREQUEST_ID: A"), "UNCLASSIFIED")

    def test_declarations_outside_closed_examples_still_work(self):
        tick = chr(96)
        for example in (tick * 3 + "\nREQUEST_ID: EXAMPLE\n" + tick * 3,
                        "> REQUEST_ID: EXAMPLE\n", "    REQUEST_ID: EXAMPLE\n"):
            with self.subTest(example=example):
                result = self.label(example + "\nREQUEST_ID: REAL")
                self.assertEqual((result.label, result.request_ids), ("REQUEST_CANDIDATE_METADATA", ("REAL",)))

    def test_valid_plus_ambiguous_declaration_is_conflict(self):
        for malformed in ("REQUEST_ID:\nB", "**REQUEST_ID: B", "REQUEST_ID: B**",
                          "**REQUEST_ID:** B", "***REQUEST_ID: B***", "# REQUEST_ID: B", "  REQUEST_ID: B"):
            with self.subTest(malformed=malformed):
                result = self.label("REQUEST_ID: A\n" + malformed)
                self.assertEqual(result.label, "CONFLICT")
                self.assertIn("MULTIPLE_DECLARATIONS", result.conflicts)

    def test_multiple_valid_or_ambiguous_declarations(self):
        self.assert_labels(("REQUEST_ID: A\n**REQUEST_ID: A**", "**REQUEST_ID: A**\nREQUEST_ID: B",
                            "REQUEST_ID:\n**REQUEST_ID:** B"), "CONFLICT")

    def test_nonreview_bold_declaration_stays_inert(self):
        result = self.label("**REQUEST_ID: A**", kind="issue_comment", source_state="COMMENT", source_commit=None)
        self.assertEqual(result.label, "UNCLASSIFIED")
        self.assertFalse(hasattr(result, "execute"))

    def test_crlf_supported_but_no_cross_line_binding(self):
        self.assertEqual(self.label("**REQUEST_ID: A**\r\ntext").label, "REQUEST_CANDIDATE_METADATA")
        self.assertEqual(self.label("REQUEST_ID:\r\nA").label, "UNCLASSIFIED")

    def test_other_line_separators_are_ambiguous(self):
        for separator in ("\r", "\v", "\f", "\x1c", "\x85", "\u2028", "\u2029"):
            with self.subTest(separator=repr(separator)):
                self.assertNotEqual(self.label("REQUEST_ID: A\ntext" + separator + "tail").label,
                                    "REQUEST_CANDIDATE_METADATA")

    def test_historical_conflicts_survive_malformed_revision(self):
        h = self.ledger()
        for body in ("REQUEST_ID: A", "**REQUEST_ID: B**", "REQUEST_ID:\nC"):
            h.observe(event(body=body))
        labels = classify(h.snapshot())
        self.assertTrue(all(x.label == "CONFLICT" for x in labels))
        self.assertTrue(all("EVENT_MULTIPLE_REQUEST_IDS" in x.conflicts for x in labels))

    def test_original_observations_remain_immutable(self):
        h = self.ledger(); h.observe(event(body="**REPORT_ONLY / DONE**\nREQUEST_ID: A"))
        before, raw = h.snapshot(), self.data()
        self.assertEqual(classify(before)[0].label, "REPORT_ONLY")
        self.assertEqual(h.snapshot(), before)
        self.assertEqual(self.data(), raw)
