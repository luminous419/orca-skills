=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — REVIEWER TASK (focused revision) ===

current_role: reviewer
current_phase: ANALYSIS, iteration 1 (max-iterations=5)
run_id: run_90b683d9214e
risk: high (explicit). Your RESULT: PASS|FAIL is this phase's gate. A fresh Final Adversarial Review follows in a new session; do
not pre-empt it. ANALYSIS ONLY; the run never advances to PLAN/DESIGN/IMPLEMENTATION and never creates another run.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main at run open (verify). Tracked tree must be clean.
project root: the repository checkout your terminal starts in — `git rev-parse --show-toplevel`; refer to it as <REPO>. Do NOT
write any real home-directory path into your review (use <REPO> or /Users/<user>/...).

You do NOT modify code or artifacts. You write exactly one file:
  <REPO>/artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS.md
Read-only commands only. No model turns (no `claude -p`, no `codex exec`), no installs, no Orca task/worker/terminal creation or
closing, no `terminal send`, no git state change, no edits to any other file, no full test lanes. Targeted deterministic unit
modules and read-only validators MAY be run. The previous run artifacts/runs/run_cbeaf0ab09ba/ and its terminals
(term_9aaa7c89, term_55430376, term_afdfa7b4) are READ-ONLY / not yours.

--- Reviewer context (delta-first; never a boundary on direct verification) ---

original_objective: <REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md — the user's revision request, verbatim. READ IT IN
  FULL FIRST (digest in evidence/coordinator/request-artifact-digest.txt). Also read the ORIGINAL A1-A8 requirements in
  <REPO>/artifacts/runs/run_cbeaf0ab09ba/ORIGINAL_REQUEST.md and their prior dispositions in that run's ANALYSIS.md — the new
  request supersedes only conflicting product decisions and revised findings. Your checklist (ORIGINAL_REQUEST §7, "Phase
  Reviewer must…"):
   1. A1-A8 retained requirements covered (unchanged / revalidated / revised / unresolved, with evidence and WP/AC links)?
   2. ER-001..ER-008 each traced: old claim -> source/Jira evidence -> revision -> WP impact -> acceptance criterion? Verify the
      source citations yourself (agent_profile.py validate_effective_identity / effective_identity_admission / final_review
      precedence; launcher.py standalone composer & orca_run_routing; standalone_runtime/profile/journal/identity; run_logging
      ledger + final_review_audit writers; decision_gate CLOSED_LEDGER_RECORD_FIELDS vs decision_policy explicit_user_authority;
      release_manifest/validate_skills/validate_workflow_graph_docs two-Skill coupling; os48_*/test_os48_*/test_os37_* for OS-47).
   3. D1-D4 applied as user-approved authority — not reopened as open choices, not silently changed; any claimed conflict backed by
      evidence and routed to §16 / decision-gate semantics?
   4. Retained MUST-1..6 and U1..U8 / H1..H2 carried forward with explicit dispositions; superseded only with current evidence or an
      explicit user decision? Specifically: pinned LangGraph runtime as verified install/launch prerequisite; one prompt artifact
      contract with structured correction findings and correct drill-down; FAR instructions and both admission checks enforced;
      R10 ≠ installed-Skill E2E; DR-9 and other OS37_CONFORMANCE limitations retained; no weakening of turn-boundary/audit
      protection to avoid an Orca call.
   5. Updated conclusions / WP / AC consistent across §1, §3, §7, §11, §12, §14, §16 and the four supporting documents — no stale
      sentence contradicting a revised conclusion (the prior run's recurring failure mode)?
   6. Every material conclusion carries a disposition (REUSED / REVALIDATED / REVISED / WITHDRAWN / UNVERIFIED) and a
      사실/추론/가설/설계 제안/미검증 tag; historical evidence not presented as a new measurement; sample >= 12 path:line citations
      (all ER-related new/changed ones included) and confirm they exist at HEAD and say what is claimed.
   7. Scope adherence: no tracked change (`git status --porcelain`), no prior-run mutation (compare the Coordinator's digest
      snapshot evidence/coordinator/prev-run-run_cbeaf0ab09ba-sha256-before.txt against a fresh read-only `shasum -a 256` of the
      same files — report differences, do not assume), no model turn/install/Jira/PR, no implementation, no PLAN/DESIGN content.
   8. R1/R2 handled as REQUIRED: the Worker's PROVENANCE_VALIDATION.md must review the prior R1/R2 evidence and classify misconduct
      vs structural gap vs unknown WITHOUT asserting root cause from the prior summary alone; BUG-E/BUG-F proposed, not implemented.
   9. Hygiene: Worker-authored artifacts contain no real home path, no secrets, no dispatch capability strings.
  10. Genuine new user decisions only in §16 (D1-D4 are not open).

current_phase: ANALYSIS iteration 1.

approved_baseline: none in this run. Inputs: repository at HEAD bd49055; prior run (read-only).

current_delta: <REPO>/artifacts/runs/run_90b683d9214e/{ANALYSIS.md, ANALYSIS_DELTA.md, PRODUCT_DECISIONS.md, DEPENDENCY_MATRIX.md,
  PROVENANCE_VALIDATION.md, evidence/**}; the Worker spec TASK_ANALYSIS_i1_WORKER.md (check constraints honoured).

new_claims: everything the five documents assert — revised release cut (Internal A / Internal B / RC), routing/policy binding
  assessment across 14 paths, model+effort verification plan, standalone audit/provenance plan, E2E layers A-E, P2 packaging
  analysis, D4 precedence analysis, ER-008 classifications (OS-46 W1-W5, OS-47 47-1..47-9), WP map, BUG-A..F, R1/R2 evidence review.

previous_findings: none in THIS run (first iteration). Prior-run findings F-001..F-005 / R1 / R2 are historical context only.

validation: the Worker's ## Validation and evidence/00-commands-run.md. Verify, do not trust: re-run any new read-only probes;
  re-run the targeted unit modules the Worker cites; confirm git clean; recompute prior-run digests; hygiene grep.

drill_down (mandatory, unrestricted): everything in the Worker spec's READ list; prior run artifacts (read-only).

=== QUALITY GATE (profile-first) ===
profile_status: absent   (.orca/quality-profile.yaml does not exist)
profile_path: .orca/quality-profile.yaml
applicable_quality_attributes: none
blocking_quality_attributes: none
general_gate: G1 explicit requirement violation (tracked-file change; prior-run mutation; model turn / install / permission
  widening; commit/push/PR/Jira; auto-advance; a required deliverable, §6 section, A1-A8 area, ER item, MUST/U/H disposition or
  BUG candidate missing; D1-D4 reopened or silently changed; a fix attempted) | G2 result does not work (conclusion contradicts
  cited evidence; citation wrong; stale sentence contradicts a revised conclusion; an ER "revision" that does not meet the request's
  stated requirement) | G3 severe regression (a proposal weakening an ORIGINAL_REQUEST §2 / Skill protection without saying so — incl.
  the categorical pair rule, Gate A capability precondition, bounded budgets, mandatory FAR, decision-first, UNKNOWN no-redelivery,
  turn-boundary/audit) | G4 data loss / security / irreversible side effect (secrets, capability strings, real home paths in
  Worker artifacts; other runs' artifacts touched) | G5 missing validation evidence (claims without evidence; historical evidence
  presented as current measurement; "supported" without a code path; R1/R2 root cause asserted without evidence)
decision_priority: explicit requirements -> (no profile attributes) -> ANALYSIS phase contract (reviews/analysis.md) -> minimal
  general gate
non_blocking_by_default: style, naming, polish, generic best practice, personal preference, alternative framings
verdict_semantics: PASS / PASS WITH NOTES -> RESULT: PASS; FAIL / BLOCKED -> RESULT: FAIL
PASS condition: the revision is evidence-grounded, complete over A1-A8 + ER-001..008 + required deliverables, honest about
  unknowns/known defects/historical-vs-current evidence, applies D1-D4 without reopening them, preserves every retained
  protection, and lets the user decide on PLAN/DESIGN entry. Do NOT fail for honestly-tagged 미검증 items or for proposals you
  would phrase differently. New blocking findings get ids F-001… (this run's numbering).
=== END QUALITY GATE ===

=== REVIEW RESULT FORMAT (reviews/common.md + reviews/analysis.md) ===
# Review Result
RESULT: PASS | FAIL
REVIEW_VERDICT: PASS | PASS WITH NOTES | FAIL | BLOCKED
DECISION_GATE_STATE: CLEAR | ASSUMPTION_ALLOWED | NEEDS_INPUT | CONFLICT
## Summary
## Blocking Findings
## Non-Blocking Findings
## Test Review            (probes/tests re-run; digest recomputation; citation sampling results)
## Evidence Checked
## Final Decision
## Decision Record (optional)
Finding contract: ID (F-00n blocking / N-00n non-blocking) / Quality Attribute (G1-G5 | NONE) / Severity / Blocking (YES only for
G1-G5) / Location / Issue / Reason-Evidence / Required Action. Severity ≠ blocking. One blocking finding => RESULT: FAIL.
Verify the Worker's decision gate (exactly one DECISION_GATE_STATE line + one agreeing ```decision-gate record; closed key set;
CLEAR -> reason_code null; JSON booleans). Recording §16 items is the deliverable, not an open decision of the Worker's conduct.
You verify classification; you never decide for the user and never downgrade a NEEDS_INPUT/CONFLICT.

Your own result carries exactly one DECISION_GATE_STATE line and exactly one ```decision-gate record about YOUR conduct
(boundary B3, source reviewer, role reviewer, iteration 1, verdict = your RESULT, verifies null; closed key set as in the Worker
spec):
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B3",
  "source": "reviewer",
  "role": "reviewer",
  "run": "run_90b683d9214e",
  "phase": "analysis",
  "iteration": 1,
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
  "scope": "ANALYSIS iteration 1 reviewer conduct."
}
```

=== ORCA LIFECYCLE ===
- Use ONLY the task_id / dispatch_id injected by Orca for THIS dispatch.
- Optional heartbeat every ~20 min with both ids (phase "reviewing").
- When REVIEW_ANALYSIS.md is written, send exactly one worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS review iteration 1: RESULT <PASS|FAIL>" \
    --body "<3 sentences: verdict, finding ids, what remains>" --task-id <task_id> --dispatch-id <dispatch_id> \
    --outcome succeeded --files-modified "artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS.md" \
    --report-path "artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS.md" --json
- Then end your turn and idle. Do not fix anything. Do not close the terminal.
