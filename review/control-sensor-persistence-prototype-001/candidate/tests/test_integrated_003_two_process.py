"""Integrated correction 003 -- group E: TWO REAL PROCESSES contending.

The existing contention tests use threads inside one interpreter, which share the same
``FileCriticalSection`` object.  These spawn real ``subprocess`` children that open the store
independently, so the flock sidecar and the fence are doing the work rather than the GIL.

Ordering is deterministic: the children rendezvous on a filesystem barrier (each writes a
"ready" file and waits for the other's), so both are inside the contended window before
either proceeds.  No sleeps are used as synchronisation, no network, no credential.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import channel as ch
from harness import fresh_channel, admit as admit_fixture, SCOPE

SRC = str(Path(__file__).resolve().parent.parent / "src")
TESTS = str(Path(__file__).resolve().parent)

CHILD = r'''
import json, os, sys, time
from pathlib import Path
sys.path[:0] = [%(src)r, %(tests)r]
import channel as ch
from store import DurableDocument, Hooks
from harness import grant as fixture_grant

root = Path(sys.argv[1]); me = sys.argv[2]; action = sys.argv[3]
barrier = root / "barrier"; barrier.mkdir(exist_ok=True)
(barrier / me).write_text("ready")
deadline = time.time() + 20
while time.time() < deadline:
    if len(list(barrier.iterdir())) >= 2:
        break
else:
    print(json.dumps({"who": me, "result": "barrier_timeout"})); sys.exit(0)

doc = DurableDocument(root, hooks=Hooks(full_fsync=True))
chan = ch.Channel(doc, clock=ch.Clock(), lease_seconds=600.0, boot_at=0.0,
                  expected_main_sha="7be8828cc697d5dc702cd30488dd3df2489f24a4")
out = {"who": me}
try:
    if action == "claim":
        owner = chan.claim(me)["owner"]
        out["result"] = "claimed"; out["fence"] = owner["fence"]
    elif action == "admit":
        fence = int(os.environ["FENCE"]); token = os.environ["TOKEN"]
        chan.held_token = token
        request_id = os.environ["REQUEST_ID"]
        review_id = int(os.environ["REVIEW_ID"])
        grant = fixture_grant(chan, request_id, review_id)
        chan.admit(fence, request_id, review_id, grant=grant, owner_token=token)
        out["result"] = "admitted"
    elif action == "dispatch":
        fence = int(os.environ["FENCE"]); token = os.environ["TOKEN"]
        chan.held_token = token
        chan.consume_dispatch(fence, os.environ["REQUEST_ID"], "E1",
                              attempt_id=os.environ["ATTEMPT"],
                              kind="report_comment", target={"pr": 41},
                              expected_state={"state": "posted", "marker": "m-2p"},
                              owner_token=token)
        out["result"] = "dispatched"
except BaseException as exc:
    out["result"] = "refused"; out["error"] = type(exc).__name__; out["detail"] = str(exc)
print(json.dumps(out))
''' % {"src": SRC, "tests": TESTS}


class E1TwoProcessContentionTests(unittest.TestCase):
    def setUp(self):
        self.script = Path(tempfile.mkdtemp(prefix="twoproc-")) / "child.py"
        self.script.write_text(CHILD)
        self.addCleanup(lambda: self.script.unlink(missing_ok=True))

    def _run_pair(self, root, action, env=None):
        procs = []
        for name in ("P1", "P2"):
            environ = dict(os.environ)
            environ.update(env or {})
            environ["PYTHONDONTWRITEBYTECODE"] = "1"
            procs.append(subprocess.Popen(
                [sys.executable, str(self.script), str(root), name, action],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=environ))
        results = []
        for proc in procs:
            stdout, stderr = proc.communicate(timeout=60)
            self.assertEqual(proc.returncode, 0, stderr)
            results.append(json.loads(stdout.strip().splitlines()[-1]))
        return results

    def test_two_processes_claiming_leave_exactly_one_owner(self):
        chan, root = fresh_channel(self)
        results = self._run_pair(root, "claim")
        claimed = [r for r in results if r["result"] == "claimed"]
        self.assertEqual(len(claimed), 1, f"exactly one owner: {results}")
        self.assertEqual(
            [r["error"] for r in results if r["result"] == "refused"], ["LeaseHeld"])
        state = chan.snapshot()
        self.assertEqual(int(state["owner"]["fence"]), int(claimed[0]["fence"]))

    def test_two_processes_admitting_admit_exactly_one_request(self):
        chan, root = fresh_channel(self, lease_seconds=600.0, clock=ch.Clock())
        owner = chan.claim("A")["owner"]
        results = self._run_pair(root, "admit", env={
            "FENCE": str(owner["fence"]), "TOKEN": owner["lease_token"],
            "REQUEST_ID": "REQ-2P", "REVIEW_ID": "9970"})
        admitted = [r for r in results if r["result"] == "admitted"]
        self.assertEqual(len(admitted), 1, f"exactly one admission: {results}")
        self.assertEqual(len(chan.snapshot()["requests"]), 1)

    def test_two_processes_dispatching_one_attempt_consume_it_once(self):
        chan, root = fresh_channel(self, lease_seconds=600.0, clock=ch.Clock())
        owner = chan.claim("A")["owner"]
        fence, token = owner["fence"], owner["lease_token"]
        admit_fixture(chan, fence, "REQ-2P", 9971, dict(SCOPE))
        chan.record_intent(fence, "REQ-2P", "E1", kind="report_comment",
                           target={"pr": 41},
                           expected_state={"state": "posted", "marker": "m-2p"},
                           owner_token=token)
        chan.mark_issue_attempted(fence, "REQ-2P", "E1", owner_token=token)
        attempt = chan.snapshot()["requests"]["REQ-2P"]["effects"]["E1"][
            "marked_attempt_id"]
        results = self._run_pair(root, "dispatch", env={
            "FENCE": str(fence), "TOKEN": token, "REQUEST_ID": "REQ-2P",
            "ATTEMPT": attempt})
        dispatched = [r for r in results if r["result"] == "dispatched"]
        self.assertEqual(len(dispatched), 1,
                         f"at most one ADMITTED dispatch per attempt: {results}")
        refused = [r for r in results if r["result"] == "refused"]
        self.assertEqual([r["error"] for r in refused], ["DispatchRefused"])
        self.assertIn("ATTEMPT_ALREADY_DISPATCHED", refused[0]["detail"])
        # Local admission is what this proves.  External DELIVERY is a different claim and is
        # not made here, and the window between this check and a real call is narrowed, never
        # closed.
        self.assertTrue(
            chan.snapshot()["requests"]["REQ-2P"]["effects"]["E1"]["dispatch_consumed"])


if __name__ == "__main__":
    unittest.main()
