from dataclasses import FrozenInstanceError
import unittest
from a0_observation import InputError, Checkpoint, CheckpointError
from a0_observation.model import (validate_event, strict_json, validate_checkpoint,
    BODY_LIMIT, canonical, CONTENT_DOMAIN, digest)
from fixtures import event, COMMIT


class ModelTests(unittest.TestCase):
    def reject(self, code, **updates):
        with self.assertRaises(InputError) as ctx:
            validate_event(event(**updates))
        self.assertEqual(ctx.exception.code, code)

    def test_A01_three_kinds(self):
        values = [event(), event(kind="issue_comment", source_state="COMMENT", source_commit=None),
            event(kind="review_comment", source_state="COMMENT", parent_review_id=100, path="synthetic.py", line=1)]
        keys = [validate_event(x).event_key for x in values]
        self.assertEqual(len(set(keys)), 3)
        self.assertTrue(all(x[0] == "fixture/repo" for x in keys))

    def test_A01_ids_are_strict(self):
        for value in (True, 0, -1, 1.0, "1", 2**63):
            with self.subTest(value=value):
                self.reject("INVALID_ID", original_numeric_id=value)

    def test_A01_body_empty_and_unicode_preserved(self):
        self.assertNotEqual(validate_event(event(body="")).content_digest,
                            validate_event(event(body=" ")).content_digest)
        self.assertNotEqual(validate_event(event(body="é")).content_digest,
                            validate_event(event(body="e\u0301")).content_digest)

    def test_A01_closed_fields(self):
        for mutate in (lambda d: d.pop("body"), lambda d: d.update(approved=True)):
            d = event(); mutate(d)
            with self.assertRaisesRegex(InputError, "INVALID_FIELDS"):
                validate_event(d)

    def test_A01_partial_and_unknown_inputs(self):
        self.reject("INCOMPLETE_INPUT", complete=False)
        self.reject("BODY_LENGTH_MISMATCH", body_length=0)
        self.reject("UNKNOWN_SOURCE_STATE", source_state="EXECUTING")
        self.reject("INVALID_KIND", kind="delivery")
        self.reject("INVALID_COMMIT", source_commit=None)

    def test_A01_invalid_paths_and_times(self):
        self.reject("INVALID_REPOSITORY", repository="../repo")
        self.reject("INVALID_OBSERVED_AT", observed_at="2026-12-21")
        self.reject("INVALID_OBSERVED_AT", observed_at="2026-99-21T00:00:00Z")
        self.reject("UNEXPECTED_INLINE_FIELDS", path="inert/path")

    def test_A01_surrogate_rejected(self):
        d = event(); d["body"] = "\ud800"
        with self.assertRaisesRegex(InputError, "INVALID_UTF8"):
            validate_event(d)

    def test_A01_body_limit_exact(self):
        self.assertTrue(validate_event(event(body="x" * BODY_LIMIT)))
        self.reject("LIMIT_EXCEEDED", body="x" * (BODY_LIMIT + 1))

    def test_A02_delivery_time_head_not_content_identity(self):
        a = validate_event(event())
        b = validate_event(event(delivery_id="different", observed_at="2027-01-01T00:00:00Z", queried_pr_head="b" * 40))
        self.assertEqual(a.content_digest, b.content_digest)
        self.assertEqual(a.canonical_content, b.canonical_content)

    def test_A08_digest_domain_and_immutability(self):
        a = validate_event(event())
        self.assertEqual(a.content_digest, digest(CONTENT_DOMAIN, a.canonical_content))
        self.assertNotEqual(a.content_digest, digest(b"A0-FRAME-v1\0", a.canonical_content))
        with self.assertRaises(FrozenInstanceError):
            a.content_digest = "forged"

    def test_A08_json_duplicates_constants(self):
        for raw, code in [(b'{"a":1,"a":2}', "DUPLICATE_JSON_KEY"), (b'{"a":NaN}', "INVALID_JSON_CONSTANT"),
                          (b'{"a":Infinity}', "INVALID_JSON_CONSTANT"), (b'{', "INVALID_JSON")]:
            with self.subTest(raw=raw), self.assertRaisesRegex(InputError, code):
                strict_json(raw)

    def test_A10_checkpoint_not_inferred(self):
        for cp in (None, {}, Checkpoint("bad", 0, "a" * 64), Checkpoint("a" * 32, True, "a" * 64)):
            with self.subTest(cp=cp), self.assertRaises(CheckpointError):
                validate_checkpoint(cp)

    def test_A07_future_and_old_times_do_not_change_content(self):
        a = validate_event(event(observed_at="1900-01-01T00:00:00Z"))
        b = validate_event(event(observed_at="2100-01-01T00:00:00Z"))
        self.assertEqual(a.content_digest, b.content_digest)

    def test_A01_timezone_normalized(self):
        a = validate_event(event(observed_at="2026-12-21T09:00:00+09:00"))
        self.assertEqual(a.observed_at, "2026-12-21T00:00:00Z")
