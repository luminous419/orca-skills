#!/usr/bin/env python3
"""OS-47 item 47-4 deadline-boundary probe — run_90b683d9214e, ANALYSIS iteration 2 (F-001).

Read-only, stdlib-only, deterministic. Calls the PRODUCTION readiness decision with a
genuinely valid ready quorum (R-A and R-B and R-C all positively satisfied, built the way
scripts/test_os37_lifecycle.py builds them) and deadline_expired=True, and reports the
verdict. Spawns nothing, writes nothing, touches no tracked file.

47-4's Jira requirement (ORIGINAL_REQUEST §5): "Deadline-expired readiness must not return
ready; consistent journal state."

Run:  python3 artifacts/runs/run_90b683d9214e/evidence/10-47-4-deadline-probe.py
"""
from __future__ import annotations

import ast
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from scripts.deterministic_workflow import standalone_lifecycle as lifecycle  # noqa: E402

# Fixtures copied from scripts/test_os37_lifecycle.py:24-42 so the quorum is the real one.
MINTED = "s-0123456789abcdef0123"
DECLARED = ("system", "session.started")
LIVE = {"identity_matches": True, "not_exited": True,
        "foreground_is_child_group": True, "foreground_executable_matches": True,
        "observed": {}}


def bound() -> dict:
    return {"channel": "structured", "record_type": "system", "session_id": MINTED,
            "at": "2026-09-10T00:00:00Z", "raw": {}}


def evidence(*, bound_signal) -> dict:
    return {"liveness": LIVE, "bound_signal": bound_signal,
            "refusals": (), "supplementary": ()}


def verdict(ev, **kw) -> dict:
    return lifecycle.may_send_prompt(ev, minted_session_id=MINTED,
                                     declared_record_types=DECLARED, **kw)


def leg_check() -> dict:
    """The quorum legs, evaluated independently, so "valid" is shown and not asserted."""
    return {
        "R-A": lifecycle.r_a_satisfied(LIVE),
        "R-B": lifecycle.r_b_satisfied(bound(), minted_session_id=MINTED,
                                       declared_record_types=DECLARED),
        "R-C": lifecycle.r_c_satisfied(()),
    }


def await_ready_structure() -> dict:
    """Static check of standalone_runtime.await_ready: is the clock re-checked on the
    path that returns READY? Parsed from source, not executed (executing it needs a PTY)."""
    src = (REPO / "scripts" / "deterministic_workflow" / "standalone_runtime.py").read_text()
    tree = ast.parse(src)
    fn = next((n for n in ast.walk(tree)
               if isinstance(n, ast.FunctionDef) and n.name == "await_ready"), None)
    if fn is None:
        return {"found": False}
    loops = [n for n in ast.walk(fn) if isinstance(n, ast.While)]
    # Returns in SOURCE order (ast.walk is breadth-first, which is not source order).
    returns = sorted((n for n in ast.walk(fn) if isinstance(n, ast.Return)),
                     key=lambda n: n.lineno)
    returns_in_source_order = [f"{n.lineno}: {ast.unparse(n)}" for n in returns]
    # Any `if` that guards a deadline comparison AFTER the loop would be the fence.
    post_loop = fn.body[fn.body.index(loops[0]) + 1:] if loops else []
    post_loop_src = "\n".join(ast.unparse(n) for n in post_loop)
    return {
        "found": True,
        "lineno": fn.lineno,
        "docstring_first_line": (ast.get_docstring(fn) or "").splitlines()[0],
        "loop_test": ast.unparse(loops[0].test) if loops else "",
        "returns_in_source_order": returns_in_source_order,
        "post_loop_mentions_deadline": "deadline" in post_loop_src,
        "post_loop_guards": [ast.unparse(n.test) for n in post_loop
                             if isinstance(n, ast.If)],
    }


def main() -> int:
    out: dict = {"probe": "os47-47-4-deadline-boundary",
                 "baseline": "bd49055acf1555fc79ae563008aee9b9f6ffd3dc",
                 "target": "scripts/deterministic_workflow/standalone_lifecycle.py"
                           ":may_send_prompt (:1013) / :1069-1077"}

    out["quorum_legs_for_the_ready_case"] = leg_check()

    # 1. CONTROL: a valid ready quorum, no deadline. Expect ready.
    out["case_1_ready_no_deadline"] = verdict(evidence(bound_signal=bound()))

    # 2. THE PROBE: the SAME valid ready quorum, deadline_expired=True.
    #    47-4 requires this must not be `ready`.
    out["case_2_ready_with_deadline_expired"] = verdict(
        evidence(bound_signal=bound()), deadline_expired=True)

    # 3. NEGATIVE CONTROL: non-ready + deadline. Expect unprovable/deadline_expired —
    #    this is the only case scripts/test_os37_lifecycle.py:184-194 covers.
    out["case_3_nonready_with_deadline_expired"] = verdict(
        evidence(bound_signal=None), deadline_expired=True)

    out["runtime_await_ready"] = await_ready_structure()

    c2 = out["case_2_ready_with_deadline_expired"]
    out["RESULT"] = {
        "deadline_expired_returned_ready": c2["verdict"] == "ready",
        "47_4_requirement_met_by_this_function": c2["verdict"] != "ready",
        "finding": (
            "may_send_prompt rewrites the verdict to deadline_expired ONLY when "
            "verdict != 'ready' (standalone_lifecycle.py:1069), so a valid ready quorum "
            "evaluated with deadline_expired=True returns 'ready' unchanged. Its own "
            "docstring (:1023-1025) delegates the guarantee to 'the caller'. The caller, "
            "standalone_runtime.await_ready (:3435-3451), tests the clock only in the "
            "while-condition alongside a non-ready verdict and returns "
            "{'state': 'READY'} as soon as readiness is observed, without re-checking the "
            "deadline — and its deadline journal row is written only on the non-ready "
            "branch. So neither the decision function nor its caller fences a readiness "
            "observed at or after the deadline, and no deadline journal row is produced "
            "in that interleaving."),
    }
    print(json.dumps(out, indent=2, sort_keys=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
