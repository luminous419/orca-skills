"""Offline probe: what each tree actually DOES for the four unsafe sequences of this round.

Fake ports only.  Nothing external is touched, no credential is read, and the numbers printed
are measurements of the in-memory table -- not assertions about any real system.

    python3 tests/integrated_003_probe.py <tests dir>
"""
import sys
import unittest

import channel as ch
from executor import Executor
from ports import FakeExternal

sys.path.insert(0, sys.argv[1])
from harness import fresh_channel, admit as admit_fixture, grant as fixture_grant, SCOPE

try:
    from ports import TrustedObserver
    from harness import trusted_observer, attested
    HAVE_OBSERVER = True
except ImportError:
    HAVE_OBSERVER = False


class Case(unittest.TestCase):
    def runTest(self):
        pass


case = Case()


def line(label, value):
    print(f"{label}: {value}")


def probe_widened_targets():
    """G-1: can a caller admit a request whose targets the anchor never approved?"""
    chan, _ = fresh_channel(case)
    fence = chan.claim("A")["owner"]["fence"]
    widened = {**SCOPE, "allowed_targets": [{"pr": 41}, {"pr": 42}, {"pr": 999}]}
    try:
        admit_fixture(chan, fence, "REQ-W", 8001, widened,
                      record_over={"allowed_targets": [{"pr": 41}, {"pr": 42}]})
    except Exception as exc:
        line("widened_targets_admission", f"refused by {type(exc).__name__}: {exc}")
        return
    auth = chan.snapshot()["requests"]["REQ-W"]["authorization"]
    line("widened_targets_admission",
         f"ADMITTED with allowed_targets={auth.get('allowed_targets')}")


def probe_echoed_evidence():
    """G-2: does a result the prober itself supplied the attempt for confirm an effect?"""
    chan, _ = fresh_channel(case)
    ext = FakeExternal()
    fence = chan.claim("A")["owner"]["fence"]
    token = chan.held_token
    admit_fixture(chan, fence, "REQ-E", 8002, SCOPE)
    ex = Executor(chan, ext)
    ex.issue(fence, "REQ-E", "E1", kind="report_comment", target={"pr": 41},
             expected_state={"state": "posted", "marker": "m-p"},
             artifact={"id": "c1", "marker": "m-p", "state": "posted"},
             owner_token=token)
    eff = chan.snapshot()["requests"]["REQ-E"]["effects"]["E1"]
    attempt = eff.get("marked_attempt_id", eff.get("attempt_id"))
    result = {"complete": True, "marker": "m-p", "attempt_id": attempt,
              "source": {"source": "fake_external.probe", "observed_at": 1},
              "found": [{"id": "c1", "marker": "m-p", "state": "posted", "pr": 41,
                         "kind": "report_comment"}]}
    try:
        chan.record_probe(fence, "REQ-E", "E1", result, owner_token=token)
    except Exception as exc:
        line("echoed_evidence_outcome", f"refused by {type(exc).__name__}: {exc}")
        return
    line("echoed_evidence_outcome",
         chan.snapshot()["requests"]["REQ-E"]["effects"]["E1"]["outcome"])


def probe_double_dispatch():
    """R-06: how many fake calls does ONE marked attempt produce if driven twice?"""
    chan, _ = fresh_channel(case)
    ext = FakeExternal()
    fence = chan.claim("A")["owner"]["fence"]
    token = chan.held_token
    admit_fixture(chan, fence, "REQ-D", 8003, SCOPE)
    chan.record_intent(fence, "REQ-D", "E1", kind="report_comment", target={"pr": 41},
                       expected_state={"state": "posted", "marker": "m-d"},
                       owner_token=token)
    chan.mark_issue_attempted(fence, "REQ-D", "E1", owner_token=token)
    attempt = chan.snapshot()["requests"]["REQ-D"]["effects"]["E1"]["marked_attempt_id"]
    ex = Executor(chan, ext)
    issued = 0
    for _ in range(2):
        try:
            if hasattr(chan, "consume_dispatch"):
                chan.consume_dispatch(fence, "REQ-D", "E1", attempt_id=attempt,
                                      kind="report_comment", target={"pr": 41},
                                      expected_state={"state": "posted", "marker": "m-d"},
                                      owner_token=token)
            else:
                ex._gate("REQ-D", "E1", "report_comment", {"pr": 41},
                         {"state": "posted", "marker": "m-d"}, None, attempt)
            ext.submit("report_comment", {"pr": 41},
                       {"id": f"c{issued}", "marker": "m-d", "state": "posted",
                        "attempt_id": attempt})
            issued += 1
        except Exception as exc:
            line("double_dispatch_second_attempt", f"refused by {type(exc).__name__}")
            break
    line("double_dispatch_fake_calls", ext.call_count)


def probe_safety_gate_laundering():
    """R-03: can an operator clear a gate armed by a FAILED HALT by accepting the state?"""
    from store import Hooks, DurabilityUncertain

    calls = {"n": 0}

    def fail_second(path):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError(5, "injected directory sync failure")

    hooks = Hooks()
    chan, root = fresh_channel(case, hooks=hooks)
    fence = chan.claim("A")["owner"]["fence"]
    hooks.fsync_dir = fail_second
    try:
        chan.halt(fence, "fail closed")
    except Exception:
        pass
    hooks.fsync_dir = None
    record = {"decided_by": "user", "decision": "accept_current_state",
              "evidence": "looks fine"}
    try:
        try:
            chan.doc.reconcile_pending(reconciliation=record, authenticated_by="user")
        except TypeError:
            chan.doc.reconcile_pending(reconciliation=record)
    except Exception as exc:
        line("safety_gate_laundering", f"refused by {type(exc).__name__}: {exc}")
        return
    line("safety_gate_laundering",
         f"CLEARED; channel_state now {chan.snapshot()['channel_state']}")


print(f"observer fixture available: {HAVE_OBSERVER}")
for probe in (probe_widened_targets, probe_echoed_evidence, probe_double_dispatch,
              probe_safety_gate_laundering):
    try:
        probe()
    except Exception as exc:                      # an API the other tree does not have
        line(probe.__name__, f"probe could not run: {type(exc).__name__}: {exc}")
