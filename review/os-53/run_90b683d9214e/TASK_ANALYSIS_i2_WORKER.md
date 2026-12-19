=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — WORKER CORRECTION TASK (iteration 2) ===

current_role: worker
current_phase: ANALYSIS
current_iteration: 2 (max-iterations=5; iteration 1 phase gate = FAIL)
run_id: run_90b683d9214e
risk: high (explicit) — phase gate = phase Reviewer (codex-sol) verdict; then a fresh Final Adversarial Review in a new session.
ANALYSIS ONLY: never advance to PLAN / DESIGN / IMPLEMENTATION; never create another run.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main (verify). Tracked tree is clean and MUST stay clean.
project root: `git rev-parse --show-toplevel`, referred to as <REPO>. No real home-directory path in any artifact.

CORRECTION round. Session memory is a search optimization, never authority. Authorities, in order:
<REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md (verbatim user request — re-read §2 "Retained context", §3, ER-002,
ER-008 and §5 OS-47), <REPO>/artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS.md (the FAIL review you must resolve), the repository
at HEAD, this spec. Every constraint of TASK_ANALYSIS_i1_WORKER.md applies unchanged (artifact_contract, NEVER WRITE / NEVER RUN,
QUALITY GATE, phase contract, 16 sections, five deliverables, disposition tags, read-only prior run).

artifact_contract:
  WRITE  <REPO>/artifacts/runs/run_90b683d9214e/ANALYSIS.md            — update IN PLACE; add `## Review Feedback Resolution`
         immediately before `## Validation`, tracing F-001..F-004 by id (what changed, exact section/line ranges, evidence files,
         why it satisfies the Required Action — or an evidence-backed disagreement, leaving that text unchanged).
  WRITE  ANALYSIS_DELTA.md, DEPENDENCY_MATRIX.md, PROVENANCE_VALIDATION.md (and PRODUCT_DECISIONS.md only if a dependent statement
         changes) — update in place so NO stale sentence contradicts the corrected conclusions.
  WRITE  evidence/ — new probe scripts/outputs for the findings below (stdlib-only, read-only, deterministic; e.g.
         10-47-4-deadline-probe.py + output; 11-composition-record-probe.py + output; 12-r1-publication-paths.md); APPEND an
         "iteration 2" section to evidence/00-commands-run.md. Secret-free; no real home paths.
  READ   REVIEW_ANALYSIS.md (whole). The code it cites, at HEAD: scripts/deterministic_workflow/standalone_lifecycle.py:52-67,
         211-222, 1069-1077; standalone_runtime.py:3435-3451; scripts/test_os37_lifecycle.py:184-194; launcher.py:1552-1703
         (composition record: fields :1552-1580, digest :1583-1592, archive :1605-1640, verify :1652-1685, reconstruct :1688-1703;
         refuse_foreign_composition); scripts/orca_runtime_harness.py:7800-7865 and :7925-7960 (settle path: parse_gate_result ->
         mechanics_identity_defects -> harness-owned stamping -> append at ~:7951); scripts/decision_gate.py:594-610
         (validate_gate_record), :643-717 (validate_ledger_record), :756-790 (parse_gate_result), :932+ (admit_head);
         scripts/decision_contract.py (mechanics_identity_defects); scripts/run_logging.py:2299-2437; the prior run's
         evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json and decision_ledger/000001
         (read-only) and its ORCHESTRATOR_LOG.md coordinator_decision row; this run's coordinator/publish_gate_record.py (the
         helper the current Coordinator uses: stamp -> validate_ledger_record -> append -> admit_head) — cite it as THIS run's
         publication path, not as production code; the OS-47 surfaces for 47-2 (authority-upgrade log / migration NDJSON:
         launcher.py:921-1187, migration.py, recovery_store.py) and 47-8 (preview record boundaries: standalone_capture.py,
         standalone_pty.py, standalone_preflight.py) — establish the artifact identity and the full production call path or
         say you could not.
  NEVER WRITE / NEVER RUN: identical to iteration 1.

relevant_previous_findings (REVIEW_ANALYSIS.md, verbatim summaries — read the file for full text; resolve each by id):

  F-001 (G2/G5, CRITICAL, BLOCKING) — Location DEPENDENCY_MATRIX.md §5 row 47-4 + summary; ANALYSIS_DELTA.md ER-008; ANALYSIS.md §12
        WP-17, §14 AC-16. OS-47 47-4 is classified RESOLVED / SAFE DEFERRED on vocabulary declarations only, but
        standalone_lifecycle.py:1069-1077 rewrites the verdict to deadline_expired ONLY when verdict != "ready" — a direct probe of
        the production function with a valid bound signal returned verdict 'ready' while deadline_expired=True; standalone_runtime.py:
        3435-3451 checks the clock only while non-ready and returns READY once ready is observed (not fenced at/after deadline);
        test_os37_lifecycle.py:184-194 covers only an unknown signal expiring.
        Required Action: reclassify 47-4 from direct implementation evidence; ADD the deterministic deadline-boundary probe (script +
        output) to evidence; update the §5 summary, ER-008 disposition, WP-17 / release dependency, AC-16 and any milestone
        statement consistently. Until a source/test trace proves the deadline+journal contract, classify CONFIRMED OUTSTANDING or
        RELEASE-BLOCKING UNVERIFIED — never SAFE DEFERRED.

  F-002 (G2, MAJOR, BLOCKING) — Location ANALYSIS.md:83-91 and §6.3(6) esp. :454-474; ANALYSIS_DELTA.md ER-002; WP-5. The ER-002
        revision overstates the immutable-policy gap: launcher.py:1552-1580 places objective, requested_phases, risk, absolute
        project_root and the COMPLETE role_instructions mapping in the composition record; :1583-1592 hashes its canonical
        serialization; :1605-1640 archives by digest; :1652-1685 verifies; :1688-1703 reconstructs (a probe preserved a supplied
        role instruction into the recovered prompt). The analysis says these are persisted and content-addressed, then says there is
        no digest/archive of role-instruction text, and §1 lists risk and phases as unpinned.
        Required Action: NARROW ER-002 to the policy inputs actually re-read or derived OUTSIDE the bound record (e.g. the quality
        profile document at the stored path; decision policy / contracts resolved from SKILL.md at runtime; any projection
        recomputed at recovery); explicitly distinguish (a) stored scalar/mapping inputs, (b) external document/code content,
        (c) resolved projections; update §1, §6.3, WP-5, AC and the supporting documents so no stale broad statement remains.

  F-003 (G1/G5, MAJOR, BLOCKING) — Location DEPENDENCY_MATRIX.md §5 rows 47-2 and 47-8 + summary; ANALYSIS.md §15 U13/U14, §14 AC-16.
        47-2 and 47-8 are labelled SAFE DEFERRED while the rows admit the artifact identity (is the authority-upgrade log the Jira
        snapshot's migration NDJSON?) and the implementation/call path (no standalone preview-record-boundary implementation located)
        are unverified. ORIGINAL_REQUEST ER-008: migration/preview deferral only if DEMONSTRABLY safe; AC-16 requires actual
        supported-surface and call-path evidence; adjacent record-family behaviour does not establish the missing surface.
        Required Action: remove SAFE DEFERRED unless the artifact/surface identity and the FULL production call path are directly
        established; otherwise RELEASE-BLOCKING UNVERIFIED, or NOT APPLICABLE only with direct evidence that the product cannot reach
        that surface; propagate through WP-17, the release cut, ER-008 and AC-16.

  F-004 (G5, MAJOR, BLOCKING) — Location PROVENANCE_VALIDATION.md §4.1; ANALYSIS.md §8.4; DEPENDENCY_MATRIX.md BUG-E. The R1 analysis
        asserts a repository-wide structural root cause ("no validate-before-publish path", "unvalidated by construction") without
        tracing the production caller: orca_runtime_harness.py:7800-7865 calls decision_gate.parse_gate_result then
        decision_contract.mechanics_identity_defects BEFORE the append at :7951; decision_gate.py:756-790 calls validate_gate_record
        (closed field set + policy). A possible gap is narrower: no second validate_ledger_record AFTER harness-owned mechanics are
        stamped; and the prior Coordinator's MANUAL path lacked a safe helper. The command ledger did not inspect this caller and left
        the existence of a non-manual B2 publisher unverified while asserting a universal gap.
        Required Action: reclassify R1 from directly verified facts: keep the misconduct finding; identify the exact publication path
        the prior Coordinator used if evidence permits (prior run's ORCHESTRATOR_LOG coordinator_decision row + withdrawn record);
        distinguish (i) low-level writer behaviour, (ii) the standard runtime caller's prevalidation, (iii) any post-stamp validation
        gap, (iv) unknown manual tooling; revise BUG-E's affected surface, root-cause confidence, priority rationale and regression
        evidence. Do not infer a universal structural gap from the prior summary or the low-level writer alone. Note THIS run's
        Coordinator helper (coordinator/publish_gate_record.py) as a run-scoped mitigation, not a production fix.

Correction rules: resolve all four by id in `## Review Feedback Resolution`; keep everything the review did not fault (D1-D4
application, A1-A8 coverage, ER-001/003/004/005/006/007 dispositions, historical-vs-current separation); re-tag anything whose
evidence boundary moved; re-read §1, §6.3, §8, §12, §14, §15 and all three supporting documents end-to-end for stale sentences
that contradict the corrections (that was the prior run's recurring failure mode); re-run `git status --porcelain`, hygiene grep,
and re-verify the prior-run digests unchanged. Do not implement; do not widen scope.

=== DECISION GATE CONTRACT (iteration 2) ===
Identical to iteration 1 with iteration = 2. Exactly one `DECISION_GATE_STATE:` line + exactly one ```decision-gate fence, agreeing.
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B2",
  "source": "worker",
  "role": "worker",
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
  "verdict": "",
  "verifies": null,
  "source_binding": "artifacts/runs/run_90b683d9214e/",
  "recorded_at": "<the real current UTC time, RFC3339>",
  "prior_open_decision_items": [],
  "grounds": "<why THIS iteration's own conduct crossed no autonomy boundary>",
  "scope": "ANALYSIS iteration 2 worker conduct."
}
```
Closed key set / reason_code rules / machine-control types exactly as in iteration 1. Never downgrade a real NEEDS_INPUT/CONFLICT.

=== ORCA LIFECYCLE ===
- Use ONLY the task_id / dispatch_id injected by Orca for THIS dispatch (iteration-1 ids are stale).
- Optional heartbeat every ~20 min (phase "analysis-correction").
- If you must stop for a user decision: orca orchestration ask --question "<question>" --options "<csv>" --timeout-ms 1800000 --json
- When done and `git status --porcelain` shows no tracked change, send exactly ONE worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS iteration 2 (correction): STATUS COMPLETE" \
    --body "<3 sentences: how F-001..F-004 were resolved, which classifications/conclusions changed, what remains open>" \
    --task-id <task_id> --dispatch-id <dispatch_id> --outcome succeeded \
    --files-modified "artifacts/runs/run_90b683d9214e/ANALYSIS.md,artifacts/runs/run_90b683d9214e/ANALYSIS_DELTA.md,artifacts/runs/run_90b683d9214e/DEPENDENCY_MATRIX.md,artifacts/runs/run_90b683d9214e/PROVENANCE_VALIDATION.md,artifacts/runs/run_90b683d9214e/evidence" \
    --report-path "artifacts/runs/run_90b683d9214e/ANALYSIS.md" --json
- Then end your turn and idle. Do not start further work; do not close the terminal.
