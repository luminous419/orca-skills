=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — WORKER CORRECTION TASK (iteration 3) ===

current_role: worker
current_phase: ANALYSIS
current_iteration: 3 (max-iterations=5; iterations 1-2 phase gate = FAIL)
run_id: run_90b683d9214e
risk: high (explicit) — phase gate = phase Reviewer (codex-sol) verdict; then a fresh Final Adversarial Review in a new session.
ANALYSIS ONLY: never advance to PLAN / DESIGN / IMPLEMENTATION; never create another run.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main (verify). Tracked tree is clean and MUST stay clean.
project root: `git rev-parse --show-toplevel` = <REPO>. No real home-directory path in any artifact.

CORRECTION round 2. Session memory is not authority. Authorities, in order: <REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md,
<REPO>/artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS_iteration2.md (the FAIL review you must resolve), the repository at HEAD,
this spec. All constraints of TASK_ANALYSIS_i1_WORKER.md and TASK_ANALYSIS_i2_WORKER.md apply unchanged.

The review is NARROW: F-001, F-002, F-003 are RESOLVED (do not reopen them). Two blocking findings remain: one stale paragraph
(F-004) and one non-reproducible probe output (F-005). Make a SURGICAL correction: change exactly what the two Required Actions
name plus anything those edits make inconsistent. Do not re-derive, re-tool or re-tag anything else. Before worker_done, re-read §1
end-to-end and grep all five documents for the withdrawn phrases ("caller-side", "validate-before-publish", "unvalidated by
construction", "structural gap") so no sentence reasserts the withdrawn R1 root-cause claims.

artifact_contract:
  WRITE  ANALYSIS.md — in place; extend `## Review Feedback Resolution` with an "Iteration 3" subsection tracing F-004 and F-005
         (what changed, exact section/line ranges, why it satisfies the Required Action).
  WRITE  evidence/11-composition-record-probe.py and its output — make the emitted evidence reproducible (see F-005); add a
         repeated-run check (e.g. 16-composition-probe-repeat-check.out.txt showing two or three runs byte-identical, or a
         deterministic result hash); APPEND an "iteration 3" section to evidence/00-commands-run.md. The original iteration-2
         output may be kept as superseded history with a banner or replaced — say which; never alter prior-run evidence.
  WRITE  ANALYSIS_DELTA.md / DEPENDENCY_MATRIX.md / PROVENANCE_VALIDATION.md only where the two findings require consistency.
  READ   REVIEW_ANALYSIS_iteration2.md (whole); ANALYSIS.md:170-210 (the §1 R1 paragraphs), §8.4, DEPENDENCY_MATRIX.md BUG-E,
         PROVENANCE_VALIDATION.md §4.1; evidence/11-composition-record-probe.py:42-60; scripts/deterministic_workflow/launcher.py:
         1552-1703 (composition record) for the probe fix.
  NEVER WRITE / NEVER RUN: identical to iterations 1-2.

relevant_previous_findings (REVIEW_ANALYSIS_iteration2.md — read the full text):

  F-004 (G2, MAJOR, BLOCKING) — NOT RESOLVED. Location ANALYSIS.md:192-205, contradicting ANALYSIS.md:178-190, §8.4, §15, the
        feedback-resolution section, DEPENDENCY_MATRIX.md BUG-E and PROVENANCE_VALIDATION.md §4.1.
        The rest of the correction correctly establishes the four-layer result (orca_runtime_harness.py:7816 parse_gate_result ->
        decision_gate.py:756-790 validate -> decision_contract.mechanics_identity_defects -> harness stamps verifies at :7931 ->
        append at :7951; no post-stamp ledger revalidation; CLI-driven Coordinator lacks a supported decision-ledger publication
        verb). But §1 :192-205 still presents the iteration-1 claim as a current NEW finding: "caller-side composition defect
        rather than a harness stamping defect" and "absence of a validate-before-publish path is a genuine structural gap".
        Required Action: remove or rewrite ANALYSIS.md:192-205 to agree with the verified four-layer result — preserve the
        misconduct and no-append-only-cure conclusions, retain the NARROW gaps (no supported CLI publication verb; no post-stamp
        revalidation), do not reassert the withdrawn universal path/root-cause claims; re-scan all summaries and supporting
        documents for the same contradiction.

  F-005 (G1, MAJOR, BLOCKING) — NEW. Location evidence/11-composition-record-probe.py:42-60; evidence/11-composition-record-probe.
        out.json:25; ANALYSIS.md:1743-1751. The probe creates a random TemporaryDirectory, stores that random absolute project_root
        in the composition record, hashes the whole record and emits the digest — committed 365f158e95f938fd, reviewer reruns
        7bf638742dd23cf2 / fdb0bb4d18ddd74d / 582cb51f0dd5d747. Semantic booleans are stable and F-002's conclusion is sound, but the
        task required deterministic probes and ## Validation claimed all four were.
        Required Action: make the emitted evidence reproducible — e.g. a stable neutral project_root value for the record under
        test (any fixed absolute string is fine; it is a probe input, not a real path), or omit the volatile raw digest while keeping
        deterministic equality/inequality assertions — regenerate the output, and record a repeated-run byte/result check. Do not
        weaken the substantive F-002 assertions. Correct the ## Validation determinism claim accordingly.

Correction rules: resolve both by id in the Iteration-3 subsection; evidence-backed disagreement allowed (text left unchanged for
that point); never silently ignore a point; do not reopen resolved findings; do not widen scope; do not implement. Re-run
`git status --porcelain`, the hygiene grep, and re-verify the prior-run digests unchanged.

=== DECISION GATE CONTRACT (iteration 3) ===
Identical to iteration 1 with iteration = 3. Exactly one `DECISION_GATE_STATE:` line + exactly one ```decision-gate fence, agreeing.
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B2",
  "source": "worker",
  "role": "worker",
  "run": "run_90b683d9214e",
  "phase": "analysis",
  "iteration": 3,
  "responsible_phase": "analysis",
  "state": "CLEAR",
  "reason_code": null,
  "open_decision_item": false,
  "open_item": null,
  "assumption": null,
  "evidence": {},
  "verdict": "",
  "verifies": null,
  "source_binding": "artifacts/runs/run_90b683d9214e/",
  "recorded_at": "<the real current UTC time, RFC3339>",
  "prior_open_decision_items": [],
  "grounds": "<why THIS iteration's own conduct crossed no autonomy boundary>",
  "scope": "ANALYSIS iteration 3 worker conduct."
}
```
Closed key set / reason_code rules / machine-control types exactly as in iteration 1. Never downgrade a real NEEDS_INPUT/CONFLICT.

=== ORCA LIFECYCLE ===
- Use ONLY the task_id / dispatch_id injected by Orca for THIS dispatch (earlier ids are stale).
- Optional heartbeat every ~20 min (phase "analysis-correction-3").
- If you must stop for a user decision: orca orchestration ask --question "<question>" --options "<csv>" --timeout-ms 1800000 --json
- When done and `git status --porcelain` shows no tracked change, send exactly ONE worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS iteration 3 (correction): STATUS COMPLETE" \
    --body "<3 sentences: how F-004 and F-005 were resolved, which lines changed, what remains open>" \
    --task-id <task_id> --dispatch-id <dispatch_id> --outcome succeeded \
    --files-modified "artifacts/runs/run_90b683d9214e/ANALYSIS.md,artifacts/runs/run_90b683d9214e/evidence" \
    --report-path "artifacts/runs/run_90b683d9214e/ANALYSIS.md" --json
- Then end your turn and idle. Do not start further work; do not close the terminal.
