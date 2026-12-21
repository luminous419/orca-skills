"""Synthetic data only. All destructive fixtures are caller-owned temporary data."""
from pathlib import Path
from contextlib import ExitStack
import tempfile
import unittest
from unittest.mock import patch
from a0_observation import create_new

LEDGER_ID = "0123456789abcdef0123456789abcdef"
COMMIT = "a" * 40


def event(**updates):
    value = dict(repository="Fixture/Repo", pr_number=41, kind="review",
        original_numeric_id=100, body="REQUEST_ID: SYNTHETIC-001",
        author="fixture_author", source_state="COMMENTED", source_commit=COMMIT,
        source_revision=None, parent_review_id=None, path=None, line=None,
        observed_at="2026-12-21T00:00:00Z", delivery_id="delivery-1",
        complete=True, queried_pr_head=COMMIT)
    value.update(updates)
    value.setdefault("body_length", len(value["body"].encode("utf-8")))
    return value


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="a0-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.parent = Path(self.temp.name).resolve()
        self.root = str(self.parent / "ledger")
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.forbidden = {}
        for target in ("socket.socket", "socket.create_connection", "subprocess.Popen",
                       "os.system", "os.fork", "os.execv", "os.spawnv", "os.getenv"):
            self.forbidden[target] = stack.enter_context(patch(target,
                side_effect=AssertionError("FORBIDDEN_EXTERNAL_CALL:" + target)))
        self.addCleanup(self.assert_zero_external_calls)

    def assert_zero_external_calls(self):
        self.assertEqual({k: v.call_count for k, v in self.forbidden.items()},
                         {k: 0 for k in self.forbidden})

    def ledger(self):
        handle = create_new(self.root, LEDGER_ID)
        self.addCleanup(handle.close)
        return handle

    def data(self):
        return (Path(self.root) / "ledger.jsonl").read_bytes()

    def assert_code(self, cls, code, call, *args, **kwargs):
        with self.assertRaises(cls) as ctx:
            call(*args, **kwargs)
        self.assertEqual(ctx.exception.code, code)
        self.assertIn(code, str(ctx.exception))
        return ctx.exception
