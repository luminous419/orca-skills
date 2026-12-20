"""Acceptance group 2: storage outcomes, durability classes and generation lineage."""
import json
import os
import unittest
from pathlib import Path

import channel as ch
from store import (DurableDocument, Hooks, Corrupt, LineageBroken, DurabilityUncertain,
                   RecoveryRequired, StateLost, StoreError, digest_of, SCHEMA_VERSION)
from harness import fresh_channel, SCOPE, _new_root, admit as admit_fixture, clear_gate

ACCEPT_CURRENT = {"decided_by": "user (control channel review)",
                  "decision": "accept_current_state",
                  "evidence": "offline prototype regression"}


def fail_dir_sync_on_call(n, exc=OSError("EIO")):
    """Fail the Nth directory sync only.

    A commit performs two atomic writes: the previous generation first, then the current.
    Failing the SECOND one is the only way to model "the current replace already happened
    and its directory sync then failed", i.e. visible but durability-uncertain.
    """
    counter = {"n": 0}

    def hook(directory):
        counter["n"] += 1
        if counter["n"] == n:
            raise exc
        fd = os.open(str(directory), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return hook


class StorageTests(unittest.TestCase):
    # --- failure before the visibility boundary ---------------------------
    def test_failure_before_replace_leaves_the_previous_generation_installed(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        before = chan.snapshot()["generation"]
        hooks.before_replace = lambda target: (_ for _ in ()).throw(OSError("ENOSPC"))
        with self.assertRaises(OSError):
            admit_fixture(chan, fence, "REQ-1", 1, SCOPE)
        self.assertEqual(chan.snapshot()["generation"], before)
        self.assertEqual(chan.snapshot()["requests"], {})
        leftovers = [p.name for p in root.iterdir() if p.name.startswith(".state")]
        self.assertEqual(leftovers, [], "temp file must be removed on a pre-replace failure")

    # --- failure AT or AFTER the visibility boundary -----------------------
    def test_visible_after_replace_but_dir_sync_failure_is_durability_uncertain(self):
        """The retracted claim was that any failure leaves the previous state installed."""
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        before = chan.snapshot()["generation"]
        hooks.fsync_dir = fail_dir_sync_on_call(2)      # fail the CURRENT write's sync
        with self.assertRaises(DurabilityUncertain):
            admit_fixture(chan, fence, "REQ-1", 1, SCOPE)
        # Candidate 002 (P-06): the interruption now leaves a durable recovery gate, so the
        # store refuses to be read at all until a human reconciles it.  The original
        # assertions about what is visible follow unchanged, after that reconciliation.
        with self.assertRaises(RecoveryRequired):
            chan.snapshot()
        clear_gate(chan)
        state = chan.snapshot()
        self.assertEqual(state["generation"], before + 1, "the NEW generation is visible")
        self.assertIn("REQ-1", state["requests"])
        # nothing reverted, nothing reset
        self.assertIsNotNone(chan.doc.read_raw_previous())

    def test_dir_sync_oserror_is_not_swallowed_unlike_the_product_helper(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = lambda d: (_ for _ in ()).throw(OSError("EACCES"))
        with self.assertRaises(DurabilityUncertain):
            chan.halt(fence, "test")

    # --- F_FULLFSYNC -------------------------------------------------------
    def test_fullfsync_unavailable_is_recorded_as_uncertain_not_accepted(self):
        hooks = Hooks(full_fsync=True)
        hooks.fullfsync = lambda fd: (_ for _ in ()).throw(DurabilityUncertain("UNAVAILABLE"))
        root = _new_root(self)
        doc = DurableDocument(root, hooks=hooks)
        chan = ch.Channel(doc, clock=ch.ManualClock())
        with self.assertRaises(DurabilityUncertain):
            chan.initialize("r", 41)

    def test_fullfsync_error_surfaces_and_leaves_no_authority(self):
        hooks = Hooks(full_fsync=True)
        hooks.fullfsync = lambda fd: (_ for _ in ()).throw(OSError("EIO"))
        root = _new_root(self)
        doc = DurableDocument(root, hooks=hooks)
        chan = ch.Channel(doc, clock=ch.ManualClock())
        with self.assertRaises(OSError):
            chan.initialize("r", 41)
        self.assertIsNone(doc.read(), "never silently create an empty authority")

    def test_fullfsync_off_still_writes(self):
        chan, root = fresh_channel(self, hooks=Hooks(full_fsync=False))
        self.assertEqual(chan.snapshot()["generation"], 1)

    # --- generation lineage -------------------------------------------------
    def test_a_fence_change_with_correct_lineage_is_a_legitimate_successor(self):
        chan, root = fresh_channel(self)
        f1 = chan.claim("A")["owner"]["fence"]
        chan.clock.advance(10_000)
        f2 = chan.claim("B")["owner"]["fence"]
        self.assertGreater(f2, f1)
        state = chan.snapshot()                       # read() validates lineage
        prev = chan.doc.read_raw_previous()
        self.assertEqual(state["generation"], prev["generation"] + 1)
        self.assertEqual(state["prev_digest"], digest_of(prev))

    def test_generation_gap_is_rejected_as_corruption(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        cur = json.loads((root / "state.json").read_text())
        cur["generation"] += 5
        (root / "state.json").write_text(json.dumps(cur))
        with self.assertRaises(LineageBroken):
            chan.snapshot()

    def test_prev_digest_mismatch_is_rejected(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        cur = json.loads((root / "state.json").read_text())
        cur["prev_digest"] = "0" * 64
        (root / "state.json").write_text(json.dumps(cur))
        with self.assertRaises(LineageBroken):
            chan.snapshot()

    def test_fence_regression_is_rejected(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        chan.clock.advance(10_000)
        chan.claim("B")
        cur = json.loads((root / "state.json").read_text())
        cur["owner"]["fence"] = 0
        cur["prev_digest"] = digest_of(json.loads((root / "state.prev.json").read_text()))
        (root / "state.json").write_text(json.dumps(cur))
        with self.assertRaises(LineageBroken):
            chan.snapshot()

    # --- boundary states ----------------------------------------------------
    def test_missing_current_with_previous_present_fails_closed(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        (root / "state.json").unlink()
        with self.assertRaises(Corrupt):
            chan.snapshot()
        self.assertIsNotNone(chan.doc.read_raw_previous(),
                             "previous is retained for diagnosis, never promoted")

    def test_both_absent_after_previous_initialisation_versus_deliberate_new_init(self):
        chan, root = fresh_channel(self)
        chan.claim("A")
        high_fence = chan.snapshot()["owner"]["fence"]
        (root / "state.json").unlink(); (root / "state.prev.json").unlink()
        # Candidate 002 (P-07).  The original called this "indistinguishable from
        # uninitialised" and allowed a fresh init that reset the fence to 0 -- which the
        # review showed is a replay vector.  A durable identity watermark survives, so the
        # loss is now NAMED, re-initialisation is refused, and the only way forward is an
        # explicit reconciliation that continues ABOVE the watermark.
        with self.assertRaises(StateLost):
            chan.doc.read()
        fresh = fresh_channel(self, root=root, reuse=True)
        with self.assertRaises(StateLost):
            fresh.initialize("r", 41)
        # Candidate 004 (R-04): the watermark also records HOW MUCH history there was, so a
        # reconciliation is checked for completeness and not merely for consistency.  This
        # store held no requests, so a SUBSTITUTED record is refused and only an explicitly
        # empty history -- which the watermark agrees with -- is accepted.
        substituted = {"decided_by": "user", "decision": "accept_state_loss",
                       "evidence": "PR #41 reports",
                       # R-04: a history is records with REAL identity, not bare ids
                       "reconciled_requests": [
                           {"request_id": "REQ-GONE", "source_review_id": 4242,
                            "final_state": "completed",
                            "evidence": "PR #41 report comment 0000"}]}
        with self.assertRaises(StoreError) as ctx:
            fresh.reinitialize_after_loss("luminous419/orca-skills", 41,
                                          reconciliation=substituted)
        self.assertIn("RECONCILIATION_HISTORY_INCOMPLETE", str(ctx.exception))
        reconciliation = {"decided_by": "user", "decision": "accept_state_loss",
                          "evidence": "PR #41 reports", "reconciled_requests": []}
        with self.assertRaises(StoreError):            # the watermark names the channel
            fresh.reinitialize_after_loss("some/other-repo", 41,
                                          reconciliation=reconciliation)
        recovered = fresh.reinitialize_after_loss(
            "luminous419/orca-skills", 41, reconciliation=reconciliation)
        self.assertGreater(recovered["generation"], 1, "a generation is never reused")
        self.assertGreaterEqual(fresh.snapshot()["owner"]["fence"], high_fence,
                                "no fence is ever reused, so no inherited authority is replayable")

    def test_corrupt_current_is_never_read_as_empty(self):
        chan, root = fresh_channel(self)
        (root / "state.json").write_text("{not json")
        with self.assertRaises(Corrupt):
            chan.snapshot()

    def test_incompatible_schema_version_is_refused(self):
        chan, root = fresh_channel(self)
        cur = json.loads((root / "state.json").read_text())
        cur["schema_version"] = "control-channel/999"
        (root / "state.json").write_text(json.dumps(cur))
        with self.assertRaises(Corrupt):
            chan.snapshot()

    def test_interruption_between_previous_and_current_write(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        gen = chan.snapshot()["generation"]
        hooks.before_prev_write = lambda p: (_ for _ in ()).throw(OSError("EIO"))
        with self.assertRaises(OSError):
            admit_fixture(chan, fence, "REQ-1", 1, SCOPE)
        # nothing was replaced, so nothing is ambiguous and the gate does not arm
        self.assertIsNone(chan.doc.pending_marker())
        self.assertEqual(chan.snapshot()["generation"], gen)

    def test_failure_to_persist_the_halt_marker_is_itself_fail_closed(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = fail_dir_sync_on_call(1)      # fail the PREVIOUS write's sync
        with self.assertRaises(DurabilityUncertain):
            chan.halt(fence, "rollback")
        # Candidate 002 (P-06).  The original stopped at "the caller must not assume the
        # halt" and left the document ACTIVE, which the review showed is not enough: a new
        # session could reopen the store and admit work.  The gate now fails closed for
        # every owner and every new lease, across restarts.
        hooks.fsync_dir = None
        with self.assertRaises(RecoveryRequired):
            chan.snapshot()
        reopened = fresh_channel(self, root=root, reuse=True)
        with self.assertRaises(RecoveryRequired):
            reopened.claim("B")
        # and the original observation still holds once a human has reconciled it
        clear_gate(chan)
        self.assertEqual(chan.snapshot()["channel_state"], ch.ACTIVE)

    def test_halt_visible_but_durability_uncertain_is_reported_not_assumed(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = fail_dir_sync_on_call(2)      # current write visible, sync failed
        with self.assertRaises(DurabilityUncertain):
            chan.halt(fence, "rollback")
        with self.assertRaises(RecoveryRequired):       # P-06 gate, then the original claim
            chan.snapshot()
        clear_gate(chan)
        self.assertEqual(chan.snapshot()["channel_state"], ch.HALTED)

    def test_fail_closed_across_restart_when_ambiguous(self):
        hooks = Hooks()
        chan, root = fresh_channel(self, hooks=hooks)
        fence = chan.claim("A")["owner"]["fence"]
        hooks.fsync_dir = fail_dir_sync_on_call(2)
        with self.assertRaises(DurabilityUncertain):
            admit_fixture(chan, fence, "REQ-1", 1, SCOPE)
        reloaded = fresh_channel(self, root=root, reuse=True)
        # P-06: the restart itself is now gated, which is the point of the finding.
        with self.assertRaises(RecoveryRequired):
            reloaded.snapshot()
        clear_gate(reloaded)
        state = reloaded.snapshot()
        self.assertIn("REQ-1", state["requests"])      # the write WAS visible
        self.assertEqual(state["requests"]["REQ-1"]["state"], "claimed")

    # --- clock / boot --------------------------------------------------------
    def test_a_lease_renewed_before_boot_is_lapsed_but_unproven(self):
        chan, root = fresh_channel(self, boot_at=0.0)
        chan.claim("A")
        rebooted = fresh_channel(self, root=root, reuse=True,
                                 clock=ch.ManualClock(1000.0), boot_at=5000.0)
        self.assertFalse(rebooted.lease_live(rebooted.snapshot()))
        new_fence = rebooted.claim("B")["owner"]["fence"]
        self.assertEqual(new_fence, 2)


if __name__ == "__main__":
    unittest.main()
