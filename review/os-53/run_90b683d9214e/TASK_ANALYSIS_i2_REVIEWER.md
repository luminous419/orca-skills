=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — REVIEWER RE-REVIEW TASK (iteration 2) ===

current_role: reviewer
current_phase: ANALYSIS, iteration 2 (max-iterations=5). Iteration 1 was FAIL (your REVIEW_ANALYSIS.md: F-001..F-004).
run_id: run_90b683d9214e
risk: high (explicit). Your RESULT: PASS|FAIL is this phase's gate. A fresh Final Adversarial Review follows in a new session; do
not pre-empt it. ANALYSIS ONLY; never advances; never creates another run.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main (verify). Tracked tree must be clean.
project root: `git rev-parse --show-toplevel` = <REPO>. No real home-directory path in your review.

You do NOT modify code or artifacts. You write exactly one file:
  <REPO>/artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS_iteration2.md
Read-only commands only; no model turns; no installs; no Orca task/worker/terminal creation/closing/send; no git state change; no
full test lanes (targeted deterministic unit modules and read-only probes are fine). Prior run artifacts/runs/run_cbeaf0ab09ba/ and
its terminals are READ-ONLY / not yours. Session memory is not evidence: re-verify the corrected delta as if first seen, and do not
assume your own iteration-1 non-faulted points still hold if the edits touched them.

--- Reviewer context (delta-first; never a boundary on direct verification) ---

original_objective: <REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md (verbatim; §2 Retained context, §3 R1/R2, ER-002,
  ER-008, §5 OS-47 are the governing passages for this round) + the prior run's ORIGINAL_REQUEST.md for A1-A8. Checklist items 1-10
  of TASK_ANALYSIS_i1_REVIEWER.md remain in force.

current_phase: ANALYSIS iteration 2 (correction re-review).

approved_baseline: none in this run.

previous_findings (must each be resolved; verify against the repository and your own probes, not the Worker's prose):
  F-001 CRITICAL G2/G5  OS-47 47-4 classified RESOLVED/SAFE DEFERRED on vocabulary only; production standalone_lifecycle.py:1069-1077
                        returns ready when deadline_expired=True; runtime :3435-3451 unfenced; test covers non-ready expiry only.
                        Required: reclassify from direct evidence + add deterministic deadline-boundary probe; propagate to §5 summary,
                        ER-008, WP-17, AC-16, milestones; CONFIRMED OUTSTANDING / RELEASE-BLOCKING UNVERIFIED until proven.
  F-002 MAJOR G2        ER-002 overstated: composition record (launcher.py:1552-1703) stores/hashes/archives/verifies/reconstructs
                        objective, phases, risk, project_root and the full role_instructions mapping. Required: narrow ER-002 to inputs
                        re-read/derived OUTSIDE the bound record; distinguish stored inputs / external document content / resolved
                        projections; update §1, §6.3, WP-5, AC, supporting docs; no stale broad statement.
  F-003 MAJOR G1/G5     47-2 and 47-8 SAFE DEFERRED while surface identity / call path unverified. Required: remove unless directly
                        established; RELEASE-BLOCKING UNVERIFIED or NOT APPLICABLE with direct evidence; propagate.
  F-004 MAJOR G5        R1 universal "no validate-before-publish path" without tracing orca_runtime_harness.py:7800-7865 (parse_gate_result
                        + mechanics_identity_defects before append) and decision_gate.py:756-790. Required: reclassify from verified
                        facts; keep misconduct; distinguish low-level writer / runtime caller prevalidation / post-stamp gap / manual
                        tooling; revise BUG-E.

current_delta:
  - ANALYSIS.md updated IN PLACE with `## Review Feedback Resolution` (F-001..F-004) before `## Validation`.
  - ANALYSIS_DELTA.md, DEPENDENCY_MATRIX.md, PROVENANCE_VALIDATION.md (and possibly PRODUCT_DECISIONS.md) updated in place.
  - evidence/ — new probe scripts/outputs (47-4 deadline probe; composition-record probe; R1 publication-path trace), appended
    00-commands-run.md "iteration 2".
  - Worker spec: TASK_ANALYSIS_i2_WORKER.md. `git status --porcelain` must show NO tracked change.

new_claims: the reclassified 47-4 / 47-2 / 47-8 rows and the §5 summary; the narrowed ER-002 (three-way distinction) and revised §1/§6.3/
  WP-5/AC; the reclassified R1 and BUG-E; any new probe results; every dependent WP/AC/release-cut statement.

validation: re-run the Worker's new probe scripts yourself (stdlib, read-only, deterministic); re-run the targeted modules you used in
  iteration 1; recompute the prior-run digests against evidence/coordinator/prev-run-run_cbeaf0ab09ba-sha256-before.txt; confirm the
  request digest; hygiene grep; sample >= 10 citations INCLUDING every citation added/changed for F-001..F-004. Check end-to-end that
  §1, §6.3, §8, §12, §14, §15 and the three supporting documents contain no sentence contradicting the corrections.

drill_down (mandatory, unrestricted): as before, plus standalone_lifecycle.py / standalone_runtime.py readiness path and tests;
  launcher.py composition record; orca_runtime_harness.py settle/publish path; decision_gate.py / decision_contract.py validation
  functions; run_logging.py writer; this run's coordinator/publish_gate_record.py (the Coordinator's run-scoped helper — a mitigation,
  not production code); OS-47 47-2 / 47-8 surfaces (launcher.py:921-1187, migration.py, recovery_store.py, standalone_capture.py,
  standalone_pty.py, standalone_preflight.py).

=== QUALITY GATE (profile-first) ===
profile_status: absent   (.orca/quality-profile.yaml does not exist)
profile_path: .orca/quality-profile.yaml
applicable_quality_attributes: none
blocking_quality_attributes: none
general_gate: G1 explicit requirement violation | G2 result does not work (conclusion contradicts cited evidence; citation wrong;
  a finding "resolved" without its Required Action met; stale sentence contradicts a correction) | G3 severe regression (a proposal
  weakening an ORIGINAL_REQUEST §2 / Skill protection without saying so) | G4 data loss / security / irreversible side effect |
  G5 missing validation evidence (claims without evidence; SAFE DEFERRED without surface+call-path evidence; root cause asserted
  without tracing the caller)
decision_priority: explicit requirements -> (no profile attributes) -> ANALYSIS phase contract -> minimal general gate
non_blocking_by_default: style, naming, polish, generic best practice, personal preference, alternative framings, residual wording
  you would tighten but which does not contradict the corrected statements
verdict_semantics: PASS / PASS WITH NOTES -> RESULT: PASS; FAIL / BLOCKED -> RESULT: FAIL
PASS condition: F-001..F-004 genuinely resolved per their Required Actions (or an evidence-backed disagreement you accept); no new
  blocking defect; non-faulted parts not regressed; the revision remains evidence-grounded, complete over A1-A8 + ER-001..008 +
  deliverables, honest about unknowns, applies D1-D4 without reopening them, preserves retained protections, and is usable for the
  user's PLAN/DESIGN entry decision. Do NOT fail for honestly-tagged 미검증 items or for proposals phrased differently than you
  would. New blocking findings get NEW ids (F-005…); reuse F-001..F-004 only when the same defect persists.
=== END QUALITY GATE ===

=== REVIEW RESULT FORMAT (reviews/common.md + reviews/analysis.md) ===
# Review Result
RESULT: PASS | FAIL
REVIEW_VERDICT: PASS | PASS WITH NOTES | FAIL | BLOCKED
DECISION_GATE_STATE: CLEAR | ASSUMPTION_ALLOWED | NEEDS_INPUT | CONFLICT
## Summary
## Previous Findings Resolution   (F-001..F-004: RESOLVED | NOT RESOLVED | DISAGREEMENT ACCEPTED, each with what you verified)
## Blocking Findings
## Non-Blocking Findings
## Test Review
## Evidence Checked
## Final Decision
## Decision Record (optional)
Finding contract and verdict rules as in iteration 1. One blocking finding => RESULT: FAIL. Verify the Worker's decision gate
(exactly one line + one agreeing record; iteration 2; closed key set; CLEAR -> reason_code null; JSON booleans). You verify
classification; you never decide for the user and never downgrade a NEEDS_INPUT/CONFLICT.

Your own result carries exactly one DECISION_GATE_STATE line and exactly one ```decision-gate record about YOUR conduct
(boundary B3, source reviewer, role reviewer, iteration 2, verdict = your RESULT, verifies null, closed key set as before):
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B3",
  "source": "reviewer",
  "role": "reviewer",
  "run": "run_90b683d9214e",
  "phase": "analysis",
  "iteration": 2,
  "responsible_phase": "analysis",
  "state": "CLEAR",
  "reason_code": null,
  "open_decision_item": false,
  "open_item": null,
  "assumption": null,
  "evidence": {},
  "verdict": "<PASS | FAIL>",
  "verifies": null,
  "source_binding": "artifacts/runs/run_90b683d9214e/",
  "recorded_at": "<the real current UTC time, RFC3339>",
  "prior_open_decision_items": [],
  "grounds": "<why your own review conduct crossed no autonomy boundary>",
  "scope": "ANALYSIS iteration 2 reviewer conduct."
}
```

=== ORCA LIFECYCLE ===
- Use ONLY the task_id / dispatch_id injected by Orca for THIS dispatch (iteration-1 ids are stale).
- Optional heartbeat every ~20 min (phase "reviewing").
- When REVIEW_ANALYSIS_iteration2.md is written, send exactly one worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS review iteration 2: RESULT <PASS|FAIL>" \
    --body "<3 sentences: verdict, which previous findings resolved, any new finding ids>" --task-id <task_id> \
    --dispatch-id <dispatch_id> --outcome succeeded \
    --files-modified "artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS_iteration2.md" \
    --report-path "artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS_iteration2.md" --json
- Then end your turn and idle. Do not fix anything. Do not close the terminal.
