#!/usr/bin/env python3
"""Coordinator helper for run_90b683d9214e: publish ONE agent decision-gate record
through the OFFICIAL ledger writer, with the harness-equivalent stamping, after
validating the fully stamped record. Never edits, moves, deletes or replaces a
published record. A record that fails validation is NOT published (rejected/
unpublished write) and the caller must follow the escalation procedure.

Mirrors orca_runtime_harness.py (settle path, ~L7925-7960):
  harness-owned fields : run, phase, iteration, role, boundary, source, verdict,
                         verifies(=record.get), prior_open_decision_items,
                         recorded_at, source_binding
  setdefault           : responsible_phase, evidence, assumption, open_item
Then validate_ledger_record() on {**rec, sequence, ledger_schema_version} BEFORE
append_decision_ledger_record(); then admit_head() on the read-back ledger.

Usage:
  python3 publish_gate_record.py --run RUN --body PATH --phase analysis --iteration N \
      --role worker|reviewer [--verdict PASS|FAIL] [--responsible-phase analysis] \
      [--expected-round analysis:N] [--skill-tools PATH]
Exit 0 = published and admitted; 2 = validation refused, nothing published;
3 = published but admit_head refused (reported, no mutation).
"""
import argparse, json, sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--body", required=True, help="agent result file containing the ```decision-gate fence")
    ap.add_argument("--phase", required=True)
    ap.add_argument("--iteration", required=True, type=int)
    ap.add_argument("--role", required=True, choices=["worker", "reviewer"])
    ap.add_argument("--verdict", default=None, help="reviewer RESULT (PASS|FAIL); worker records carry ''")
    ap.add_argument("--responsible-phase", default=None)
    ap.add_argument("--expected-round", default=None, help="phase:iteration of the round that just settled")
    ap.add_argument("--skill-tools", default="orca-worker-reviewer-orchestration/tools")
    a = ap.parse_args()

    sys.path.insert(0, a.skill_tools)
    import run_logging, decision_gate  # noqa: E402
    from decision_contract import resolve_policy  # noqa: E402

    pol = resolve_policy()
    body = Path(a.body).read_text()
    gr = decision_gate.parse_gate_result(body, pol)          # exactly one line + one fence, agreeing
    rec = dict(gr.record)
    decision_gate.validate_gate_record(pol, rec)             # agent half
    boundary = "B3" if a.role == "reviewer" else "B2"
    verdict = (a.verdict or "") if a.role == "reviewer" else ""
    rec.update({
        "run": a.run, "phase": a.phase, "iteration": a.iteration, "role": a.role,
        "boundary": boundary, "source": a.role, "verdict": verdict,
        "verifies": rec.get("verifies"), "prior_open_decision_items": [],
        "recorded_at": run_logging.now_iso(), "source_binding": f"artifacts/runs/{a.run}/",
    })
    rec.setdefault("responsible_phase", a.responsible_phase or a.phase)
    if a.responsible_phase:
        rec["responsible_phase"] = a.responsible_phase
    rec.setdefault("evidence", {}); rec.setdefault("assumption", None); rec.setdefault("open_item", None)

    existing = run_logging.read_decision_ledger(a.run, base=Path("."))
    next_seq = (max(r["sequence"] for r in existing) + 1) if existing else 0
    try:
        decision_gate.validate_ledger_record(
            pol, {**rec, "sequence": next_seq,
                  "ledger_schema_version": decision_gate.LEDGER_RECORD_SCHEMA_VERSION})
    except Exception as exc:  # refused BEFORE publication: nothing is written
        print(json.dumps({"published": False, "refused_before_publication": str(exc)}))
        return 2
    pub, seq = run_logging.append_decision_ledger_record(
        a.run, rec, base=Path("."),
        ledger_schema_version=decision_gate.LEDGER_RECORD_SCHEMA_VERSION)
    recs = run_logging.read_decision_ledger(a.run, base=Path("."))
    expected = None
    if a.expected_round:
        ph, it = a.expected_round.split(":")
        expected = (a.run, ph, int(it))
    try:
        head = decision_gate.admit_head(pol, recs, run_id=a.run, expected_settled_round=expected)
    except Exception as exc:  # published and immutable; report, never mutate
        print(json.dumps({"published": str(pub), "sequence": seq, "admit_head_refused": str(exc)}))
        return 3
    print(json.dumps({"published": str(pub), "sequence": seq, "declared_state": gr.declared_state,
                      "head_state": head["state"], "head_role": head["role"], "head_verdict": head["verdict"],
                      "open_items": sorted(decision_gate.open_items(pol, recs))}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
