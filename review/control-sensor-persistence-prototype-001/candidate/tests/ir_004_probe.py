"""Offline probe: what each tree actually DOES for the six IR findings.

Fake ports only; nothing external is touched and no credential is read.  The numbers and
states printed are measurements of the in-memory fixture, not claims about any real system.

    python3 tests/ir_004_probe.py <tests dir>
"""
import sys
import unittest

import channel as ch
from executor import Executor
from ports import FakeExternal

sys.path.insert(0, sys.argv[1])
from harness import (fresh_channel, admit as admit_fixture, grant as fixture_grant, SCOPE,
                     MAIN_SHA, trusted_observer)

try:
    from ports import TrustedObserver
    HAVE_OBSERVER = True
except ImportError:
    HAVE_OBSERVER = False


class Case(unittest.TestCase):
    def runTest(self):
        pass


case = Case()


def line(label, value):
    print(f"{label}: {value}")


def owner_of(chan):
    o = chan.claim("A")["owner"]
    return o["fence"], o["lease_token"]


def probe_ir001_consistent_mutation():
    """Does editing the binding AND recomputing its digest still admit?"""
    chan, _ = fresh_channel(case)
    fence, token = owner_of(chan)
    grant = fixture_grant(chan, "REQ-M", 8901)
    grant.binding["allowed_targets"] = [{"pr": 999}]
    if hasattr(ch, "canonical_binding"):
        grant.binding["approval_digest"] = ch.digest_of(
            ch.canonical_binding(grant.binding))
    try:
        chan.admit(fence, "REQ-M", 8901, grant=grant, owner_token=token)
    except Exception as exc:
        line("ir001_consistent_mutation", f"refused by {type(exc).__name__}: {exc}")
        return
    auth = chan.snapshot()["requests"]["REQ-M"]["authorization"]
    line("ir001_consistent_mutation",
         f"ADMITTED with allowed_targets={auth.get('allowed_targets')}")


def probe_ir002_lying_adapter():
    """Can a dishonest adapter's fabricated listing confirm an effect?"""
    if not HAVE_OBSERVER:
        line("ir002_lying_adapter", "no observer fixture in this tree")
        return
    chan, _ = fresh_channel(case)
    ext = FakeExternal()
    observer = TrustedObserver(ext)
    trusted_observer(chan)
    fence, token = owner_of(chan)
    admit_fixture(chan, fence, "REQ-L", 8902, SCOPE)
    ex = Executor(chan, ext, observer=observer)
    ex.issue(fence, "REQ-L", "E1", kind="report_comment", target={"pr": 41},
             expected_state={"state": "posted", "marker": "m-l"},
             artifact={"id": "c1", "marker": "m-l", "state": "posted"},
             reveal_after=99, owner_token=token)
    attempt = chan.snapshot()["requests"]["REQ-L"]["effects"]["E1"]["marked_attempt_id"]
    fake = [{"id": "c1", "marker": "m-l", "state": "posted", "pr": 41,
             "kind": "report_comment", "attempt_id": attempt}]
    if hasattr(ext, "lie_next"):
        ext.lie_next = fake
    else:
        ext.artifacts.extend([])          # the older tree has no lie switch
        orig = ext.probe

        def lying(marker):
            out = orig(marker)
            out["found"] = [dict(a) for a in fake]
            return out
        ext.probe = lying
    ex.probe_once(fence, "REQ-L", "E1", "m-l", owner_token=token)
    line("ir002_lying_adapter_outcome",
         chan.snapshot()["requests"]["REQ-L"]["effects"]["E1"]["outcome"])


def probe_ir003_lower_level_clear():
    """Can the lower-level clear disarm a gate armed by a FAILED HALT?"""
    from store import Hooks
    calls = {"n": 0}

    def fail_second(path):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError(5, "injected directory sync failure")
    hooks = Hooks()
    chan, root = fresh_channel(case, hooks=hooks)
    fence, token = owner_of(chan)
    hooks.fsync_dir = fail_second
    try:
        chan.halt(fence, "fail closed")
    except Exception:
        pass
    hooks.fsync_dir = None
    if not hasattr(chan.doc, "clear_gate"):
        line("ir003_lower_level_clear", "no lower-level clear in this tree")
        return
    try:
        chan.doc.clear_gate()
    except Exception as exc:
        line("ir003_lower_level_clear", f"refused by {type(exc).__name__}: {exc}")
        return
    line("ir003_lower_level_clear",
         f"CLEARED; gate now {chan.doc.pending_marker()!r}")


def probe_ir004_small_rollback():
    """Does a one-second rollback just past the last renewal still look live?"""
    chan, _ = fresh_channel(case)
    fence, token = owner_of(chan)
    chan.clock.advance(5)
    chan.renew(fence, owner_token=token)
    chan.clock.now -= 1
    line("ir004_small_rollback_lease_live", chan.lease_live(chan.snapshot()))


def probe_ir005_explicit_stop():
    """Does resolving an effect resume an explicitly halted channel?"""
    if not HAVE_OBSERVER:
        line("ir005_explicit_stop", "no observer fixture in this tree")
        return
    chan, _ = fresh_channel(case)
    ext = FakeExternal()
    observer = TrustedObserver(ext)
    trusted_observer(chan)
    fence, token = owner_of(chan)
    admit_fixture(chan, fence, "REQ-S", 8903, SCOPE)
    ex = Executor(chan, ext, observer=observer)
    ex.issue(fence, "REQ-S", "E1", kind="report_comment", target={"pr": 41},
             expected_state={"state": "posted", "marker": "m-s"},
             artifact={"id": "c1", "marker": "m-s", "state": "posted"},
             reveal_after=2, owner_token=token)
    chan.halt(fence, "operator stop with an effect outstanding")
    after_halt = chan.snapshot()["channel_state"]
    ex.probe_once(fence, "REQ-S", "E1", "m-s", owner_token=token)   # still uncertain
    after_negative = chan.snapshot()["channel_state"]
    ex.probe_once(fence, "REQ-S", "E1", "m-s", owner_token=token)   # now it lands
    line("ir005_state_halt_then_negative_then_confirming",
         f"{after_halt} -> {after_negative} -> {chan.snapshot()['channel_state']}")


def probe_ir006_unauthorised_reissue():
    """Is a previous terminal failure by itself permission for another attempt?"""
    chan, _ = fresh_channel(case)
    ext = FakeExternal()
    fence, token = owner_of(chan)
    admit_fixture(chan, fence, "REQ-R", 8904, SCOPE)
    chan.record_intent(fence, "REQ-R", "E1", kind="report_comment", target={"pr": 41},
                       expected_state={"state": "posted", "marker": "m-r"},
                       owner_token=token)
    first = chan.snapshot()["requests"]["REQ-R"]["effects"]["E1"]["attempt_id"]
    chan.record_not_issued(fence, "REQ-R", "E1", owner_token=token)
    try:
        chan.record_intent(fence, "REQ-R", "E1", kind="report_comment", target={"pr": 41},
                           expected_state={"state": "posted", "marker": "m-r"},
                           owner_token=token)
    except Exception as exc:
        line("ir006_unauthorised_reissue", f"refused by {type(exc).__name__}: {exc}")
        return
    second = chan.snapshot()["requests"]["REQ-R"]["effects"]["E1"]["attempt_id"]
    line("ir006_unauthorised_reissue",
         f"PERMITTED a new attempt ({first[:8]} -> {second[:8]}) on the old grant alone")


print(f"observer fixture available: {HAVE_OBSERVER}")
for probe in (probe_ir001_consistent_mutation, probe_ir002_lying_adapter,
              probe_ir003_lower_level_clear, probe_ir004_small_rollback,
              probe_ir005_explicit_stop, probe_ir006_unauthorised_reissue):
    try:
        probe()
    except Exception as exc:
        line(probe.__name__, f"probe could not run: {type(exc).__name__}: {exc}")
