from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from unittest.mock import patch
import os
import threading
from a0_observation import (create_new, open_existing, inspect_existing, InputError,
    StorageError, CheckpointError, WriterBusy, Checkpoint)
from a0_observation import ledger as storage
from fixtures import FixtureCase, event, LEDGER_ID


class LedgerTests(FixtureCase):
    def test_A17_lifecycle_exact_records(self):
        h = self.ledger(); initial = h.checkpoint
        a = h.observe(event()); raw_a = self.data()
        duplicate = h.observe(event(delivery_id="delivery-2"))
        self.assertEqual(duplicate.status, "DUPLICATE")
        self.assertEqual(self.data(), raw_a)
        b = h.observe(event(body="REQUEST_ID: SYNTHETIC-001\nedited"))
        self.assertEqual(b.status, "APPENDED")
        self.assertTrue(self.data().startswith(raw_a))
        self.assertEqual(b.revision.predecessor_seq, a.revision.seq)
        self.assertEqual(b.checkpoint.last_seq, 2)
        cp = b.checkpoint; expected = h.snapshot(); h.close()
        with open_existing(self.root, cp) as reopened:
            self.assertEqual(reopened.snapshot(), expected)
            self.assertEqual(reopened.checkpoint, cp)
        self.assert_code(CheckpointError, "UNCERTAIN_SUFFIX", open_existing, self.root, initial)

    def test_A04_reobserved_variant_not_newest(self):
        h = self.ledger(); first = h.observe(event(body="A")); h.observe(event(body="B"))
        before = self.data(); result = h.observe(event(body="A"))
        self.assertEqual(result.status, "DUPLICATE")
        self.assertEqual(result.revision, first.revision)
        self.assertEqual(result.diagnostics, ("VARIANT_REOBSERVED_ORDER_UNKNOWN",))
        self.assertEqual(self.data(), before)
        self.assertEqual(len(h.snapshot()), 2)

    def test_A05_three_id_namespaces(self):
        h = self.ledger()
        h.observe(event())
        h.observe(event(kind="issue_comment", source_state="COMMENT", source_commit=None))
        h.observe(event(kind="review_comment", source_state="COMMENT", parent_review_id=100, path="fixture", line=None))
        self.assertEqual(len(h.snapshot()), 3)

    def test_A08_expected_digest_mismatch_no_write(self):
        h = self.ledger(); before = self.data()
        self.assert_code(InputError, "CONFLICTING_DIGEST", h.observe, event(), expected_digest="0" * 64)
        self.assertEqual(self.data(), before)
        self.assertEqual(h.observe(event()).status, "APPENDED")

    def test_A10_missing_checkpoint_does_not_open(self):
        h = self.ledger(); h.close()
        self.assert_code(CheckpointError, "CHECKPOINT_REQUIRED", open_existing, self.root, None)

    def test_A10_wrong_checkpoint(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        self.assert_code(CheckpointError, "CHECKPOINT_MISMATCH", open_existing, self.root,
                         replace(cp, last_frame_digest="0" * 64))

    def test_A10_valid_suffix_loss_detected(self):
        h = self.ledger(); prefix = self.data(); cp = h.observe(event()).checkpoint; h.close()
        (Path(self.root) / "ledger.jsonl").write_bytes(prefix)
        self.assert_code(CheckpointError, "CHECKPOINT_MISMATCH", open_existing, self.root, cp)
        self.assertEqual(self.data(), prefix)

    def test_A10_no_create_over(self):
        h = self.ledger(); before = self.data()
        self.assert_code(StorageError, "ROOT_EXISTS", create_new, self.root, LEDGER_ID)
        self.assertEqual(self.data(), before)

    def test_A10_missing_data_no_recreate(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        (Path(self.root) / "ledger.jsonl").unlink()
        self.assert_code(StorageError, "STORAGE_LOST", open_existing, self.root, cp)
        self.assertFalse((Path(self.root) / "ledger.jsonl").exists())

    def test_A10_missing_lock_no_recreate(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        (Path(self.root) / "writer.lock").unlink()
        before = self.data()
        self.assert_code(StorageError, "STORAGE_LOST", open_existing, self.root, cp)
        self.assertFalse((Path(self.root) / "writer.lock").exists())
        self.assertEqual(self.data(), before)

    def test_A10_missing_root_no_recreate(self):
        cp = Checkpoint(LEDGER_ID, 0, "0" * 64)
        self.assert_code(StorageError, "STORAGE_LOST", open_existing, self.root, cp)
        self.assertFalse(Path(self.root).exists())

    def test_A10_open_file_replaced_refuses(self):
        h = self.ledger(); path = Path(self.root) / "ledger.jsonl"; before = path.read_bytes()
        path.rename(Path(self.root) / "original.jsonl")
        path.write_bytes(before)
        self.assert_code(StorageError, "STORAGE_REPLACED_OR_LOST", h.observe, event())
        self.assertEqual(path.read_bytes(), before)

    def test_A10_open_root_replaced_refuses(self):
        h = self.ledger(); moved = self.parent / "moved"
        Path(self.root).rename(moved); Path(self.root).mkdir()
        self.assert_code(StorageError, "STORAGE_REPLACED_OR_LOST", h.snapshot)
        self.assertEqual(len(list(Path(self.root).iterdir())), 0)

    def test_A10_symlink_parent_refuses(self):
        outside = self.parent / "outside"; outside.mkdir()
        link = self.parent / "link"; link.symlink_to(outside, target_is_directory=True)
        self.assert_code(StorageError, "UNSAFE_PATH", create_new, str(link / "new"), LEDGER_ID)
        self.assertEqual(list(outside.iterdir()), [])

    def test_A10_symlink_data_target_not_modified(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        target = self.parent / "external"; target.write_bytes(b"DO NOT TOUCH")
        data = Path(self.root) / "ledger.jsonl"; data.unlink(); data.symlink_to(target)
        self.assert_code(StorageError, "UNSAFE_PATH", open_existing, self.root, cp)
        self.assertEqual(target.read_bytes(), b"DO NOT TOUCH")

    def test_A10_hardlink_rejected(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        os.link(Path(self.root) / "ledger.jsonl", self.parent / "linked")
        self.assert_code(StorageError, "UNSAFE_FILE", open_existing, self.root, cp)

    def test_A10_nonregular_file_rejected_without_blocking(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        data = Path(self.root) / "ledger.jsonl"; data.unlink(); os.mkfifo(data)
        self.assert_code(StorageError, "UNSAFE_FILE", open_existing, self.root, cp)

    def test_A11_two_handles_refused_until_close(self):
        h = self.ledger(); cp = h.checkpoint; before = self.data()
        self.assert_code(WriterBusy, "WRITER_BUSY", open_existing, self.root, cp)
        self.assertEqual(self.data(), before)
        h.close()
        with open_existing(self.root, cp) as reopened:
            self.assertEqual(reopened.observe(event()).status, "APPENDED")

    def test_A11_contending_thread_explicit_refusal(self):
        h = self.ledger(); cp = h.checkpoint; outcomes = []
        def contend():
            try:
                open_existing(self.root, cp)
            except WriterBusy as exc:
                outcomes.append(exc.code)
        thread = threading.Thread(target=contend); thread.start(); thread.join(3)
        self.assertFalse(thread.is_alive()); self.assertEqual(outcomes, ["WRITER_BUSY"])
        self.assertEqual(h.observe(event()).checkpoint.last_seq, 1)

    def test_A11_os_lock_independent_description(self):
        h = self.ledger(); cp = h.checkpoint; h.close()
        fd = os.open(Path(self.root) / "writer.lock", os.O_RDWR)
        try:
            storage.fcntl.flock(fd, storage.fcntl.LOCK_EX | storage.fcntl.LOCK_NB)
            self.assert_code(WriterBusy, "WRITER_BUSY", open_existing, self.root, cp)
        finally:
            os.close(fd)
        with open_existing(self.root, cp) as reopened:
            self.assertEqual(reopened.checkpoint, cp)

    def test_A11_operation_contention_is_nonblocking(self):
        h = self.ledger(); h._operation.acquire()
        try:
            self.assert_code(WriterBusy, "WRITER_BUSY", h.observe, event())
            self.assert_code(WriterBusy, "WRITER_BUSY", h.close)
        finally:
            h._operation.release()

    def test_A12_inspection_never_supplies_checkpoint(self):
        h = self.ledger(); h.observe(event()); h.close()
        result = inspect_existing(self.root)
        self.assertEqual(result.status, "UNACKNOWLEDGED")
        self.assertEqual(result.record_count, 1)
        self.assertFalse(hasattr(result, "checkpoint"))

    def test_A17_closed_handle_not_reopened(self):
        h = self.ledger(); h.close()
        self.assert_code(StorageError, "CLOSED", h.observe, event())

    def test_A17_snapshot_is_immutable(self):
        h = self.ledger(); h.observe(event()); snapshot = h.snapshot()
        self.assertIs(type(snapshot), tuple)
        with self.assertRaises(FrozenInstanceError):
            snapshot[0].seq = 999
        self.assertEqual(h.snapshot()[0].seq, 1)

    def test_A01_encoded_frame_limit_checked_before_write(self):
        h = self.ledger(); before = self.data()
        self.assert_code(InputError, "LIMIT_EXCEEDED", h.observe, event(body="\0" * (64 * 1024)))
        self.assertEqual(self.data(), before)

    def test_A01_ledger_limit_checked_before_write(self):
        h = self.ledger(); before = self.data()
        with patch.object(storage, "LEDGER_LIMIT", len(before) + 16):
            self.assert_code(InputError, "LIMIT_EXCEEDED", h.observe, event())
        self.assertEqual(self.data(), before)

    def test_A01_revision_limit_checked_before_write(self):
        h = self.ledger(); before = self.data()
        with patch.object(storage, "REVISION_LIMIT", 0):
            self.assert_code(InputError, "LIMIT_EXCEEDED", h.observe, event())
        self.assertEqual(self.data(), before)
