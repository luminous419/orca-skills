import ast
import hashlib
from pathlib import Path
import os
import unittest
from unittest.mock import patch
from a0_observation import create_new, open_existing, classify
from a0_observation import ledger as storage
from fixtures import FixtureCase, event, LEDGER_ID

HERE = Path(__file__).resolve()
PACKAGE = HERE.parents[1]
SUBTREE = HERE.parents[2]
REPOSITORY = HERE.parents[4]


class IsolationTests(FixtureCase):
    def test_A14_static_import_and_call_allowlist(self):
        allowed = {"dataclasses", "datetime", "enum", "hashlib", "json", "re",
                   "errno", "os", "stat", "threading", "fcntl"}
        internal = {"model", "ledger", "classification"}
        os_calls = {"open", "close", "fstat", "stat", "lseek", "read", "write",
                    "fsync", "mkdir", "getpid"}
        forbidden = {"eval", "exec", "compile", "__import__", "getattr", "setattr"}
        paths = sorted((PACKAGE / "src" / "a0_observation").glob("*.py"))
        self.assertEqual(len(paths), 4)
        for path in paths:
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertTrue(all(alias.name in allowed for alias in node.names), path.name)
                if isinstance(node, ast.ImportFrom):
                    self.assertIn(node.module, internal if node.level else allowed, path.name)
                    self.assertFalse(any(alias.name == "*" for alias in node.names))
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, forbidden, path.name)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    target = node.func.value
                    if isinstance(target, ast.Name) and target.id == "os":
                        self.assertIn(node.func.attr, os_calls, path.name)
                    if isinstance(target, ast.Name) and target.id == "threading":
                        self.assertEqual(node.func.attr, "Lock", path.name)
                    if isinstance(target, ast.Name) and target.id == "fcntl":
                        self.assertEqual(node.func.attr, "flock", path.name)
        print("A14: 4 source modules; closed imports/calls; no execution dependency")

    def test_A15_existing_manifest_and_no_reverse_consumption(self):
        entries = (SUBTREE / "MANIFEST.sha256").read_text().splitlines()
        checked = 0
        for line in entries:
            expected, name = line.split(maxsplit=1)
            name = name.lstrip("*")
            path = SUBTREE / name
            self.assertTrue(path.resolve().is_relative_to(SUBTREE))
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected, name)
            checked += 1
        self.assertEqual(checked, 81)
        inspected = 0
        for directory in (REPOSITORY / "scripts", REPOSITORY / "orca-worker-reviewer-loop",
                          REPOSITORY / "orca-worker-reviewer-orchestration", SUBTREE / "candidate" / "src"):
            for path in directory.rglob("*.py"):
                self.assertNotIn("a0_observation", path.read_text(), str(path))
                inspected += 1
        self.assertGreater(inspected, 5)
        print(f"A15: existing manifest {checked}/81 exact; reverse-consumer scan {inspected} files")

    def test_A14_runtime_io_is_confined_and_external_calls_zero(self):
        real_open, real_close, real_mkdir, real_write, real_sync = os.open, os.close, os.mkdir, os.write, os.fsync
        fd_paths = {}
        writes = []
        root = Path(self.root)
        def resolve(path, dir_fd=None):
            path = Path(path)
            return path if path.is_absolute() else fd_paths[dir_fd] / path
        def opening(path, flags, mode=0o777, *, dir_fd=None):
            full = resolve(path, dir_fd)
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                self.assertTrue(full.is_relative_to(root), str(full))
            fd = real_open(path, flags, mode, dir_fd=dir_fd)
            fd_paths[fd] = full
            return fd
        def closing(fd):
            result = real_close(fd); fd_paths.pop(fd, None); return result
        def mkdir(path, mode=0o777, *, dir_fd=None):
            full = resolve(path, dir_fd)
            self.assertEqual(full, root)
            return real_mkdir(path, mode, dir_fd=dir_fd)
        def writing(fd, raw):
            self.assertTrue(fd_paths[fd].is_relative_to(root))
            writes.append(fd_paths[fd]); return real_write(fd, raw)
        def syncing(fd):
            self.assertTrue(fd_paths[fd].is_relative_to(root) or fd_paths[fd] == root.parent)
            return real_sync(fd)
        with patch.object(storage.os, "open", side_effect=opening), patch.object(storage.os, "close", side_effect=closing), \
             patch.object(storage.os, "mkdir", side_effect=mkdir), patch.object(storage.os, "write", side_effect=writing), \
             patch.object(storage.os, "fsync", side_effect=syncing):
            with create_new(self.root, LEDGER_ID) as handle:
                cp = handle.observe(event()).checkpoint
                self.assertEqual(classify(handle.snapshot())[0].label, "REQUEST_CANDIDATE_METADATA")
            with open_existing(self.root, cp) as handle:
                self.assertEqual(len(handle.snapshot()), 1)
        self.assertGreater(len(writes), 1)
        self.assert_zero_external_calls()
        print(f"A14: local fixture write calls={len(writes)}; forbidden external attempts=0; process/network effects=0")

    def _expected_failure(self, name, probe):
        result = unittest.TestResult()
        unittest.FunctionTestCase(probe, description=name).run(result)
        self.assertEqual(len(result.failures), 1, (name, result.errors))
        self.assertEqual(len(result.errors), 0, (name, result.errors))
        print(f"A16 mutation {name}: expected failures=1 errors=0 (detected)")

    def test_A16_append_disabled_is_detected(self):
        h = self.ledger(); before = self.data()
        def probe():
            h.observe(event())
            self.assertGreater(len(self.data()), len(before))
        with patch.object(storage, "_write_all", return_value=None):
            self._expected_failure("append-disabled", probe)

    def test_A16_dedupe_disabled_is_detected(self):
        h = self.ledger(); h.observe(event()); before = self.data()
        def probe():
            response = h.observe(event(delivery_id="again"))
            self.assertEqual(response.status, "DUPLICATE")
            self.assertEqual(self.data(), before)
        with patch.object(storage, "_duplicate", return_value=None):
            self._expected_failure("dedupe-disabled", probe)

    def test_A16_revision_overwrite_is_detected(self):
        h = self.ledger(); h.observe(event(body="A")); before = self.data()
        original = storage._write_all
        def overwrite(fd, raw):
            os.ftruncate(fd, 0)
            original(fd, raw)
        def probe():
            h.observe(event(body="B"))
            self.assertEqual(self.data()[:len(before)], before)
        with patch.object(storage, "_write_all", side_effect=overwrite):
            self._expected_failure("revision-overwrite", probe)

    def test_A16_unmutated_positive_controls(self):
        h = self.ledger(); before = self.data(); a = h.observe(event(body="A"))
        self.assertGreater(len(self.data()), len(before)); raw_a = self.data()
        self.assertEqual(h.observe(event(body="A")).status, "DUPLICATE")
        self.assertEqual(self.data(), raw_a)
        b = h.observe(event(body="B"))
        self.assertTrue(self.data().startswith(raw_a)); self.assertEqual(b.revision.predecessor_seq, a.revision.seq)
        self.assertEqual(len(h.snapshot()), 2)
