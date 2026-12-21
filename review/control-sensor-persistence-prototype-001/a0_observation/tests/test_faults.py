from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import errno
import os
from a0_observation import (open_existing, inspect_existing, create_new, Failpoint,
    InjectedFault, StorageError, CheckpointError, InputError, classify, Checkpoint)
from a0_observation import ledger as storage
from a0_observation.model import canonical, strict_json, validate_event
from fixtures import FixtureCase, event, LEDGER_ID


class FaultTests(FixtureCase):
    def test_A09_before_write_old_checkpoint_reopens(self):
        h = self.ledger(); cp = h.checkpoint; before = self.data()
        self.assert_code(InjectedFault, "BEFORE_WRITE", h.observe, event(), failpoint=Failpoint.BEFORE_WRITE)
        self.assertEqual(self.data(), before)
        self.assert_code(StorageError, "FAULTED", h.snapshot)
        h.close()
        with open_existing(self.root, cp) as reopened:
            self.assertEqual(reopened.observe(event()).checkpoint.last_seq, 1)

    def test_A09_partial_tail_preserved(self):
        h = self.ledger(); cp = h.checkpoint
        self.assert_code(InjectedFault, "AFTER_PARTIAL_WRITE", h.observe, event(), failpoint=Failpoint.AFTER_PARTIAL_WRITE)
        before = self.data(); h.close()
        self.assert_code(StorageError, "INCOMPLETE_TAIL", open_existing, self.root, cp)
        diagnosis = inspect_existing(self.root)
        self.assertEqual(diagnosis.reason, "INCOMPLETE_TAIL")
        self.assertIsNotNone(diagnosis.offset)
        self.assertEqual(self.data(), before)

    def test_A09_full_frame_before_fsync_uncertain(self):
        self._uncertain(Failpoint.AFTER_FRAME_WRITE, InjectedFault, "AFTER_FRAME_WRITE")

    def test_A09_fsync_error_uncertain(self):
        self._uncertain(Failpoint.FSYNC_ERROR, StorageError, "STORAGE_IO_ERROR")

    def test_A09_after_fsync_before_response_uncertain(self):
        self._uncertain(Failpoint.AFTER_FSYNC, InjectedFault, "AFTER_FSYNC")

    def _uncertain(self, point, error, code):
        h = self.ledger(); cp = h.checkpoint
        self.assert_code(error, code, h.observe, event(), failpoint=point)
        before = self.data(); h.close()
        self.assert_code(CheckpointError, "UNCERTAIN_SUFFIX", open_existing, self.root, cp)
        self.assertEqual(self.data(), before)
        self.assertEqual(inspect_existing(self.root).status, "UNACKNOWLEDGED")

    def test_A09_write_failure_no_retry(self):
        h = self.ledger(); cp = h.checkpoint; before = self.data()
        with patch.object(storage.os, "write", side_effect=OSError(errno.ENOSPC, "fixture")) as write:
            self.assert_code(StorageError, "STORAGE_IO_ERROR", h.observe, event())
        self.assertEqual(write.call_count, 1)
        self.assertEqual(self.data(), before)
        self.assert_code(StorageError, "FAULTED", h.observe, event())
        h.close()
        with open_existing(self.root, cp) as reopened:
            self.assertEqual(len(reopened.snapshot()), 0)

    def test_A09_short_writes_complete_positive_control(self):
        h = self.ledger(); original = os.write
        def short(fd, raw):
            return original(fd, raw[:17])
        with patch.object(storage.os, "write", side_effect=short) as write:
            result = h.observe(event())
        self.assertGreater(write.call_count, 1)
        self.assertEqual(h.snapshot()[0], result.revision)

    def test_A09_zero_write_refuses(self):
        h = self.ledger(); before = self.data()
        with patch.object(storage.os, "write", return_value=0) as write:
            self.assert_code(StorageError, "SHORT_WRITE", h.observe, event())
        self.assertEqual(write.call_count, 1); self.assertEqual(self.data(), before)

    def test_A09_real_fsync_exception_no_success(self):
        h = self.ledger(); cp = h.checkpoint
        with patch.object(storage.os, "fsync", side_effect=OSError(errno.EIO, "fixture")) as sync:
            self.assert_code(StorageError, "STORAGE_IO_ERROR", h.observe, event())
        self.assertEqual(sync.call_count, 1); h.close()
        self.assert_code(CheckpointError, "UNCERTAIN_SUFFIX", open_existing, self.root, cp)

    def test_A09_failed_initialization_not_reset(self):
        with patch.object(storage.os, "fsync", side_effect=OSError(errno.EIO, "fixture")):
            self.assert_code(StorageError, "STORAGE_IO_ERROR", create_new, self.root, LEDGER_ID)
        before = self.data()
        self.assert_code(StorageError, "ROOT_EXISTS", create_new, self.root, LEDGER_ID)
        self.assertEqual(self.data(), before)

    def test_A09_unsupported_sync_fails_closed(self):
        h = self.ledger()
        with patch.object(storage.os, "fsync", side_effect=OSError(errno.EINVAL, "fixture")):
            self.assert_code(StorageError, "UNSUPPORTED_STORAGE", h.observe, event())

    def test_A09_no_callback_failpoint(self):
        h = self.ledger(); called = []
        self.assert_code(InputError, "INVALID_FAILPOINT", h.observe, event(), failpoint=lambda: called.append(1))
        self.assertEqual(called, [])

    def test_A12_corruption_not_prefix_success(self):
        h = self.ledger(); cp = h.observe(event()).checkpoint; h.close()
        p = Path(self.root) / "ledger.jsonl"; raw = p.read_bytes().replace(b"fixture_author", b"forged_author_")
        p.write_bytes(raw)
        self.assert_code(StorageError, "CORRUPT_STORAGE", open_existing, self.root, cp)
        self.assertEqual(inspect_existing(self.root).reason, "CORRUPT_STORAGE")
        self.assertEqual(p.read_bytes(), raw)

    def test_A12_unknown_version_refused(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        p = Path(self.root) / "ledger.jsonl"; p.write_bytes(p.read_bytes().replace(b'"version":1', b'"version":9'))
        before = p.read_bytes()
        self.assert_code(StorageError, "UNSUPPORTED_FORMAT", open_existing, self.root, cp)
        self.assertEqual(p.read_bytes(), before)

    def test_A12_duplicate_frame_refused(self):
        h = self.ledger(); cp = h.observe(event()).checkpoint; h.close()
        p = Path(self.root) / "ledger.jsonl"; raw = p.read_bytes(); p.write_bytes(raw + raw.splitlines(keepends=True)[1])
        self.assert_code(StorageError, "CORRUPT_STORAGE", open_existing, self.root, cp)

    def test_A13_consistent_forgery_is_not_authenticated(self):
        h = self.ledger(); h.observe(event()); h.close()
        p = Path(self.root) / "ledger.jsonl"; lines = p.read_bytes().splitlines()
        f = strict_json(lines[1]); forged = validate_event(event(author="forged", source_state="APPROVED"))
        f["content"] = strict_json(forged.canonical_content); f["content_digest"] = forged.content_digest
        f.pop("frame_digest"); f = storage._frame(f)
        p.write_bytes(lines[0] + b"\n" + canonical(f) + b"\n")
        cp = Checkpoint(LEDGER_ID, 1, f["frame_digest"])
        with open_existing(self.root, cp) as reopened:
            labels = classify(reopened.snapshot())
            self.assertEqual(labels[0].label, "REQUEST_CANDIDATE_METADATA")
            self.assertFalse(hasattr(labels[0], "grant"))
            self.assertFalse(hasattr(reopened, "execute"))

    def test_A11_unsupported_lock_no_fallback(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        with patch.object(storage.fcntl, "flock", side_effect=OSError(errno.ENOSYS, "fixture")):
            self.assert_code(StorageError, "UNSUPPORTED_STORAGE", open_existing, self.root, cp)

    def test_A11_foreign_process_handle_refused(self):
        h = self.ledger(); pid = os.getpid()
        with patch.object(storage.os, "getpid", return_value=pid + 1):
            self.assert_code(StorageError, "FOREIGN_PROCESS", h.snapshot)
