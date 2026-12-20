"""Shared fixtures: isolated storage under the prototype's own work/ dir, manual clock.

Candidate 003 (R-01): admission now needs a minted approval grant, so the fixture below
builds one THROUGH THE REAL CHAIN -- trust anchor, `authorize`, `grant_for` -- instead of
handing the channel a scope dictionary.  The fixture therefore cannot weaken any invariant
it is meant to exercise: every check a production admission would face is still run.
"""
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
MAIN_SHA = "7be8828cc697d5dc702cd30488dd3df2489f24a4"

# The counterexample modules are run against BOTH the prior candidate and this one, so the
# fixture detects which tree it is bound to.  On this tree it always takes the strict path --
# a real grant through the real approval chain -- so it cannot weaken anything it is meant to
# exercise; on the older tree it falls back to that tree's own admission call, which is
# exactly what the counterexamples are there to expose.
_STRICT_TREE = hasattr(ch, "mint_grant")
SCOPE = {"type": "PROTOTYPE_FIXTURE", "sha": MAIN_SHA,
         "expected_main_sha": MAIN_SHA, "stop_after_report": True,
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
    kw = {"clock": clock or ch.ManualClock(), "lease_seconds": lease_seconds,
          "boot_at": boot_at}
    if _STRICT_TREE:
        kw["expected_main_sha"] = MAIN_SHA
    chan = ch.Channel(doc, **kw)
    if reuse:
        return chan
    chan.initialize("luminous419/orca-skills", 41)
    return chan, Path(root)


def grant(chan, request_id, review_id, scope=None):
    """Mint a real admission grant: trust anchor -> authorize() -> grant_for()."""
    import authority as auth_mod
    scope = dict(scope or SCOPE)
    req_type = scope["type"]
    anchor = auth_mod.TrustAnchor({request_id: {
        "source_review_id": int(review_id), "type": req_type,
        "allowed_operations": scope.get("allowed_operations")
        or sorted(ch.TYPE_OPERATIONS[req_type]),
        "allowed_targets": scope.get("allowed_targets"),
    }})
    candidate = {"request_id": request_id, "source_review_id": int(review_id),
                 "type": req_type, "author_login": auth_mod.APPROVED_AUTHOR,
                 "scope": {**scope, "expected_main_sha": scope.get("expected_main_sha",
                                                                   MAIN_SHA),
                           "stop_after_report": True}}
    auth = auth_mod.authorize(candidate, expected_main_sha=MAIN_SHA, trust_anchor=anchor)
    return auth_mod.grant_for(chan, auth)


def admit(chan, fence, request_id, review_id, scope=None, **kw):
    """Fixture admission through the full approval chain (R-01)."""
    if _STRICT_TREE:
        return chan.admit(fence, request_id, int(review_id),
                          grant=grant(chan, request_id, review_id, scope),
                          scope=dict(scope or SCOPE), **kw)
    return chan.admit(fence, request_id, int(review_id),
                      scope=dict(scope or SCOPE), **kw)
