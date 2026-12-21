"""Offline probe: how many fake effects each tree actually dispatches for the unsafe
sequences of P-01, P-02, P-08 and P-10.  Fake ports only; nothing external is touched."""
import sys, traceback
import channel as ch
from executor import Executor
from ports import FakeExternal
sys.path.insert(0, sys.argv[1])            # tests dir for harness
from harness import fresh_channel, admit as admit_fixture
import unittest

MAIN = "7be8828cc697d5dc702cd30488dd3df2489f24a4"
VERIFY = {"type": "VERIFY_ONLY", "expected_main_sha": MAIN, "sha": MAIN,
          "stop_after_report": True}
DEV = {"type": "BOUNDED_DIRECT_DEVELOPMENT", "expected_main_sha": MAIN, "sha": MAIN,
       "stop_after_report": True}

class Case(unittest.TestCase):
    def runTest(self): pass
case = Case()

def fresh():
    chan, root = fresh_channel(case)
    return chan, chan.claim("A")["owner"]["fence"], FakeExternal()

def attempt(label, fn):
    try:
        fn()
        print(f"{label}: completed without refusal")
    except Exception as exc:
        print(f"{label}: refused by {type(exc).__name__}")

# P-01 VERIFY_ONLY -> merge on an unrelated PR
chan, fence, ext = fresh()
admit_fixture(chan, fence, "REQ-V", 5001, VERIFY)
attempt("P-01 merge under VERIFY_ONLY", lambda: Executor(chan, ext).issue(
    fence, "REQ-V", "E", kind="merge", target={"pr": 999},
    expected_state={"state": "merged", "marker": "m"},
    artifact={"id": "m1", "marker": "m", "state": "merged"}))
print("   fake merge calls:", ext.call_count)

# P-02 effect after completion
chan, fence, ext = fresh()
admit_fixture(chan, fence, "REQ-1", 6001, DEV)
try:
    chan.set_request_state(fence, "REQ-1", "completed")
    print("P-02 direct completion: accepted; state =",
          chan.snapshot()["requests"]["REQ-1"]["state"])
    attempt("P-02 effect after completion", lambda: Executor(chan, ext).issue(
        fence, "REQ-1", "E-LATE", kind="report_comment", target={"pr": 41},
        expected_state={"state": "posted", "marker": "late"},
        artifact={"id": "l1", "marker": "late", "state": "posted"}))
    print("   fake calls after completion:", ext.call_count)
except Exception as exc:
    print("P-02 direct completion: refused by", type(exc).__name__)

# P-08 expired lease
chan, fence, ext = fresh()
admit_fixture(chan, fence, "REQ-1", 6502, DEV)
chan.clock.advance(10_000)
attempt("P-08 issue on an expired lease", lambda: Executor(chan, ext).issue(
    fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
    expected_state={"state": "posted", "marker": "m1"},
    artifact={"id": "c1", "marker": "m1", "state": "posted"}))
print("   fake calls with an expired lease:", ext.call_count)

# P-10 renamed effect after confirmation
chan, fence, ext = fresh()
admit_fixture(chan, fence, "REQ-1", 6601, DEV)
ex = Executor(chan, ext)
tgt = {"pr": 41}; exp = {"state": "posted", "marker": "REPORT_ONLY / REQ-1"}
ex.issue(fence, "REQ-1", "E1", kind="report_comment", target=tgt, expected_state=exp,
         artifact={"id": "c1", "marker": "REPORT_ONLY / REQ-1", "state": "posted"})
ex.probe_once(fence, "REQ-1", "E1", "REPORT_ONLY / REQ-1")
print("P-10 outcome of E1:", chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"])
attempt("P-10 same effect under a new id", lambda: ex.issue(
    fence, "REQ-1", "E2", kind="report_comment", target=tgt, expected_state=exp,
    artifact={"id": "c2", "marker": "REPORT_ONLY / REQ-1", "state": "posted"}))
print("   fake calls total:", ext.call_count,
      "| artifacts with that marker:",
      len([a for a in ext.artifacts if a.get("marker") == "REPORT_ONLY / REQ-1"]))
