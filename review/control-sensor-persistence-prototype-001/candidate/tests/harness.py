"""Shared fixtures: isolated storage under the prototype's own work/ dir, manual clock."""
import shutil
import tempfile
from pathlib import Path

import channel as ch
from store import DurableDocument, Hooks

WORK_ROOT = Path(__file__).resolve().parent.parent / "work"
# Candidate 002: the fixture scope now states its capability explicitly, because the
# corrected channel binds operations and targets into the ledger (finding P-01).  The type is
# the fixture-only `PROTOTYPE_FIXTURE`, which is what lets the existing suite drive both a
# comment effect and a merge-shaped effect; no protocol type gained any capability.
SCOPE = {"type": "PROTOTYPE_FIXTURE", "sha": "7be8828", "stop_after_report": True,
         "allowed_operations": ["report_comment", "pr_merge"],
         "allowed_targets": [{"pr": 41}, {"pr": 42}]}


def _new_root(case) -> Path:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="chan-", dir=WORK_ROOT))
    case.addCleanup(shutil.rmtree, root, ignore_errors=True)
    return root


def fresh_channel(case, *, root=None, reuse=False, hooks=None, lease_seconds=60.0,
                  boot_at=0.0, clock=None):
    """reuse=True models a restart against the SAME storage with a new process object."""
    created = root is None
    if created:
        root = _new_root(case)
    doc = DurableDocument(Path(root), hooks=hooks or Hooks(full_fsync=True), clock=clock)
    chan = ch.Channel(doc, clock=clock or ch.ManualClock(), lease_seconds=lease_seconds,
                      boot_at=boot_at)
    if reuse:
        return chan
    chan.initialize("luminous419/orca-skills", 41)
    return chan, Path(root)
