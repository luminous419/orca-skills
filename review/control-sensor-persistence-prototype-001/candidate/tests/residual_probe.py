"""Offline probe for the six residual findings: what each tree actually DOES.

Fake ports and an injected-failure store only.  No network, no credential, no real service,
no induced crash.  Run with PYTHONPATH=<tree>/src:<candidate-003>/tests.
"""
import sys, unittest
import channel as ch, store as store_mod
from executor import Executor
from ports import FakeExternal
from harness import fresh_channel, admit as admit_fixture, MAIN_SHA
from store import Hooks

OTHER = "0" * 40
SCOPE = {"type": "PROTOTYPE_FIXTURE", "sha": MAIN_SHA, "expected_main_sha": MAIN_SHA,
         "stop_after_report": True,
         "allowed_operations": ["report_comment", "pr_merge"],
         "allowed_targets": [{"pr": 41}, {"pr": 42}]}


class Case(unittest.TestCase):
    def runTest(self): pass
case = Case()


def report(label, fn):
    try:
        print(f"{label}: {fn()}")
    except Exception as exc:
        print(f"{label}: refused by {type(exc).__name__}: {str(exc)[:70]}")


# R-01a -- admission with nothing but a scope dictionary
def r01a():
    chan, _ = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    chan.admit(fence, "REQ-1", 9001, scope=SCOPE)
    return f"ADMITTED, ledger now holds {sorted(chan.snapshot()['requests'])}"
report("R-01a bare scope admission", r01a)

# R-01b -- an effect pinned to a SHA the approval never covered
def r01b():
    chan, _ = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    ext = FakeExternal()
    admit_fixture(chan, fence, "REQ-1", 9002, SCOPE)
    kw = {"preconditions": {"head_sha": OTHER}} if "preconditions" in \
        Executor.issue.__code__.co_varnames else {}
    Executor(chan, ext).issue(fence, "REQ-1", "E", kind="pr_merge", target={"pr": 42},
                              expected_state={"state": "merged", "marker": "m"},
                              artifact={"id": "m1", "marker": "m", "state": "merged"}, **kw)
    return f"DISPATCHED with a foreign head_sha, fake merge calls={ext.call_count}"
report("R-01b stale-SHA merge", r01b)

# R-02 -- an artifact that never says which operation it was
def r02():
    chan, _ = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    ext = FakeExternal()
    admit_fixture(chan, fence, "REQ-1", 9003, SCOPE)
    Executor(chan, ext).issue(fence, "REQ-1", "E1", kind="report_comment",
                              target={"pr": 41},
                              expected_state={"state": "posted", "marker": "m-e1"},
                              artifact={"id": "c1", "marker": "m-e1", "state": "posted"},
                              reveal_after=99)
    eff = chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
    chan.record_probe(fence, "REQ-1", "E1", {
        "complete": True, "marker": "m-e1",
        "attempt_id": eff.get("marked_attempt_id", eff.get("attempt_id")),
        "source": "trust me",
        "found": [{"id": "c1", "marker": "m-e1", "state": "posted", "pr": 41}]})
    return ("outcome after unattributed evidence = "
            + chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"])
report("R-02 unattributed evidence", r02)

# R-03 -- a halt that fails before the first replace
def r03():
    hooks = Hooks()
    chan, root = fresh_channel(case, hooks=hooks)
    fence = chan.claim("A")["owner"]["fence"]
    hooks.before_prev_write = lambda p: (_ for _ in ()).throw(OSError("EIO"))
    try:
        chan.halt(fence, "rollback")
    except Exception:
        pass
    hooks.before_prev_write = None
    gate = chan.doc.pending_marker() if hasattr(chan.doc, "pending_marker") else None
    state = chan.snapshot()["channel_state"]
    return f"gate={'armed' if gate else 'cleared'}, channel_state={state}"
report("R-03 unpersisted halt", r03)

# R-04 -- recovery from a bare list of request ids
def r04():
    chan, root = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    admit_fixture(chan, fence, "REQ-OLD", 9004, SCOPE)
    (root / "state.json").unlink(); (root / "state.prev.json").unlink()
    reopened = fresh_channel(case, root=root, reuse=True)
    out = reopened.reinitialize_after_loss(
        "luminous419/orca-skills", 41,
        reconciliation={"decided_by": "u", "decision": "accept_state_loss",
                        "evidence": "x", "reconciled_requests": ["REQ-OLD"]})
    rec = out["requests"]["REQ-OLD"]
    return (f"ACCEPTED, source_review_id={rec['source_review_id']}, "
            f"review_index={out.get('review_index')}")
report("R-04 bare-id recovery", r04)

# R-05 -- a process that never claimed
def r05():
    chan, root = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    impostor = fresh_channel(case, root=root, reuse=True)
    admit_fixture(impostor, fence, "REQ-1", 9005, SCOPE)
    return f"ADMITTED by a process holding no token: {sorted(impostor.snapshot()['requests'])}"
report("R-05 impostor admission", r05)

# R-06 -- decorating the expected state
def r06():
    chan, _ = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    ext = FakeExternal()
    admit_fixture(chan, fence, "REQ-1", 9006, SCOPE)
    ex = Executor(chan, ext)
    marker = "REPORT_ONLY / REQ-1"
    ex.issue(fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
             expected_state={"state": "posted", "marker": marker},
             artifact={"id": "c1", "marker": marker, "state": "posted"})
    ex.probe_once(fence, "REQ-1", "E1", marker)
    ex.issue(fence, "REQ-1", "E2", kind="report_comment", target={"pr": 41},
             expected_state={"state": "posted", "marker": marker, "note": "decorated"},
             artifact={"id": "c2", "marker": marker, "state": "posted"})
    same = len([a for a in ext.artifacts if a.get("marker") == marker])
    return f"DISPATCHED twice: calls={ext.call_count}, artifacts with that marker={same}"
report("R-06 decorated duplicate", r06)
