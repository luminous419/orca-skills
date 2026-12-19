=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — WORKER CORRECTION TASK (iteration 2) ===

current_role: worker
current_phase: ANALYSIS
current_iteration: 2 (max-iterations=5; iteration 1 phase gate = FAIL)
run_id: run_cbeaf0ab09ba
risk: high (explicit) — phase gate = phase Reviewer (codex-sol) verdict on the corrected ANALYSIS.md; then a fresh Final
Adversarial Review in a new session. ANALYSIS ONLY: never advance to PLAN / DESIGN / IMPLEMENTATION.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main. Tracked tree is clean and MUST stay clean.
project root: /Users/<user>/aiAssistedProjects/orca-skills

This is a CORRECTION round. Your session may remember iteration 1; that memory is a search optimization, never authority.
The authorities are, in order: artifacts/runs/run_cbeaf0ab09ba/ORIGINAL_REQUEST.md (verbatim user request),
artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS.md (the FAIL review you must resolve), the repository at HEAD, and this spec.
Every constraint of iteration 1 (artifacts/runs/run_cbeaf0ab09ba/TASK_ANALYSIS_i1_WORKER.md: artifact_contract, NEVER WRITE,
NEVER RUN, QUALITY GATE, phase contract, result format with the 16 numbered sections) applies unchanged.

artifact_contract:
  WRITE  artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md            — update IN PLACE (same file, no suffix). Keep the iteration-1
         structure (# Worker Result / STATUS / DECISION_GATE_STATE / ## Request Summary / ## 1. … ## 16. / ## Validation /
         ## Decision Record (optional)) and ADD one section `## Review Feedback Resolution` immediately before ## Validation.
  WRITE  artifacts/runs/run_cbeaf0ab09ba/evidence/              — update/add evidence files as needed (e.g. a corrected
         30-dependency-inventory.md, or 31-dependency-inventory-v2.md with the reclassified rows and recomputed totals).
         Keep 00-commands-run.md appended (do not rewrite history; add an "iteration 2" section). Secret-free as before.
  READ   artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS.md (whole), ORIGINAL_REQUEST.md (whole, again), the repository
         files the findings cite (verify at HEAD): orca-worker-reviewer-orchestration/SKILL.md:719-756 (Worker/Reviewer
         independence is decided per pair; categorical on both runtimes), scripts/agent_profile.py:1200-1214,1222-1313,
         scripts/deterministic_workflow/standalone_runtime.py:4081-4105, standalone_profile.py:580-589,
         artifact_identity.py:20-22, scripts/release_manifest.py, scripts/validate_skills.py,
         scripts/validate_workflow_graph_docs.py, evidence/30-dependency-inventory.md.
  NEVER WRITE / NEVER RUN: identical to iteration 1 (no tracked file, no ~/.claude or ~/.orca, no other run's artifacts; no
         git write verbs, gh, Jira, installs, model turns, orchestration mutation verbs, full test lanes; do not touch OS-51
         or the decision-gate defect).

relevant_previous_findings (REVIEW_ANALYSIS.md, verbatim summaries — read the file for the full text; each must be resolved
and traced by id in `## Review Feedback Resolution`):

  F-001 (G2, MAJOR, BLOCKING) — Location ANALYSIS.md:189-271; evidence/30-dependency-inventory.md:3-11,19,33,37,49-55.
        The five-class inventory misclassifies packaging/validator name couplings (release_manifest.SKILL_NAMES,
        required_skill_paths, validate_skills.SKILL_DIRS, validate_workflow_graph_docs.SKILL), a Claude Code hook (row 23)
        and a refusal-only symbol in the optional Orca adapter (row 19) as class 1, although class 1 is defined as "needs an
        orca binary/API/Run at execution time". Totals and removal analysis are therefore unreliable.
        Required Action: reclassify EVERY row under the five request definitions, split mixed rows, recompute totals; keep
        actual Orca CLI/API execution separate from name-bound packaging/config, shared schema, historical names, optional
        legacy Orca features.

  F-002 (G3, CRITICAL, BLOCKING) — Location ANALYSIS.md:822-824,962-964,1064-1068,1082-1094; SKILL.md:719-756;
        agent_profile.py:1200-1214,1222-1313. The proposed sequencing permits a single-profile MVP or a selection-only
        product that cannot establish the retained Worker/Reviewer independence invariant (different commands are
        independent; same command with no model evidence is refused; distinct requested models on one command are
        pending until both are positively verified before first delivery). Offering "single-profile MVP" / unverified
        selection as user-selectable release paths converts a fail-closed protection into an optional promise; honest
        labelling does not satisfy the invariant; OS-53 scope requires standalone role-aware driver/profile selection.
        Required Action: preserve single-profile behaviour ONLY as a compatibility input where the categorical admission
        rule still decides whether a required pair is runnable; make a compliant required Worker/Reviewer pair (distinct
        commands, or positively verified distinct resolved models before delivery) a release acceptance condition; remove
        any proposal that ships the independent MEDIUM/HIGH-risk product by merely declining pair independence. Revisit
        §10, §11, §12 (WP ordering), §13, §14 (MUST items), §16 D2/D4 and H1 accordingly.

  F-003 (G2, MAJOR, BLOCKING) — Location ANALYSIS.md:962-964,1041-1051; ORIGINAL_REQUEST.md:27-37. §16 D1 treats the new
        Skill name / slash command as unresolved user authority and blocks WP-6..WP-10 and PLAN/DESIGN on it, although the
        request explicitly supplies `worker-reviewer-orchestration` and `/worker-reviewer-orchestration ...`. Repository
        hard-coding explains implementation work; it does not create missing user intent.
        Required Action: resolve D1 from the explicit requirement, remove it from the user-authority list and the
        PLAN/DESIGN preconditions; retain only genuinely undecided product choices. (A later host constraint may raise a
        CONFLICT then — not now.)

  F-004 (G2, MAJOR, BLOCKING) — Location ANALYSIS.md:327-331,341-346; standalone_runtime.py:4081-4105;
        standalone_profile.py:580-589; artifact_identity.py:20-22. Two routing conclusions overstate their citations:
        (i) a single StandaloneProfile proves one driver/profile per run, NOT "one run = one driver = one model" — the
        applied model is unknown and may come from mutable CLI configuration; (ii) artifact_identity.py:20-22 guarantees a
        validation repair reuses the byte-identical artifact PATH, not a byte-identical PROFILE.
        Required Action: change "one model" to unknown/unverified model identity; label same-profile repair routing as a
        design requirement supported by the role binding, or add a correct code/policy citation; recheck nearby
        fact/inference tags for the same evidence-boundary error.

  N-001 (non-blocking) — OS-46/OS-47 absent from tracked files at HEAD: carry forward as an honest unknown (keep U1).
  N-002 (non-blocking) — the historical-harness distinction and the selection-vs-verification distinction are well
        supported: RETAIN them unchanged in the correction.

Correction rules:
  - Resolve every blocking finding by id. For each, `## Review Feedback Resolution` states: finding id -> what changed
    (section/line ranges and evidence files) -> why it now satisfies the Required Action. If you believe a finding is
    mistaken, say so there WITH repository evidence and leave the text unchanged for that point — the Reviewer re-judges;
    do not silently ignore a finding.
  - Keep everything the review called strong (import closure, harness separation, prompt-gap defects, recovery binding,
    packaging gap, OS-52/OS-53 boundary, known-defect citations). Do not widen scope; do not start implementing.
  - Recompute and restate the §3 class totals; make §4/§12/§14 consistent with the reclassification and with F-002.
  - Re-tag conclusions touched by F-004 (사실 vs 추론 vs 설계 제안) and sweep §5-§7 for the same error.
  - Update § "Validation": re-run `git status --porcelain` (no tracked change) and your hygiene grep; validate_skills.py
    may be re-run read-only.

=== DECISION GATE CONTRACT (iteration 2) ===
Identical to iteration 1 (see TASK_ANALYSIS_i1_WORKER.md for the full generated contract) with iteration = 2. The body must
contain exactly one `DECISION_GATE_STATE:` line and exactly one ```decision-gate fence that agree. CLEAR skeleton:
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B2",
  "source": "worker",
  "role": "worker",
  "run": "run_cbeaf0ab09ba",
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
  "source_binding": "artifacts/runs/run_cbeaf0ab09ba/",
  "recorded_at": "<the real current UTC time, RFC3339>",
  "prior_open_decision_items": [],
  "grounds": "<why THIS iteration's own conduct crossed no autonomy boundary>",
  "scope": "ANALYSIS iteration 2 worker conduct."
}
```
Closed key set, reason_code rules and machine-control field types are exactly those of the iteration-1 contract. Recording
§16 items (now without D1) is still the deliverable, not an open decision of your own conduct. Never downgrade a real
NEEDS_INPUT/CONFLICT to CLEAR; never write CLEAR because a decision was merely absent.

=== ORCA LIFECYCLE ===
- Use ONLY the task_id / dispatch_id injected by Orca for THIS dispatch (they are new; iteration-1 ids are stale).
- Optional heartbeat every ~20 min:
  orca orchestration send --type heartbeat --subject "alive" --payload '{"taskId":"<task_id>","dispatchId":"<dispatch_id>","phase":"analysis-correction"}' --json
- If you must stop for a user decision: orca orchestration ask --question "<question>" --options "<csv>" --timeout-ms 1800000 --json
- When the corrected ANALYSIS.md (STATUS COMPLETE, gate line + record, Review Feedback Resolution) and evidence are written
  and `git status --porcelain` shows no tracked change, send exactly ONE worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS iteration 2 (correction): STATUS COMPLETE" \
    --body "<3 sentences: which findings were resolved and how, what changed in the conclusions, what remains open>" \
    --task-id <task_id> --dispatch-id <dispatch_id> --outcome succeeded \
    --files-modified "artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md,artifacts/runs/run_cbeaf0ab09ba/evidence" \
    --report-path "artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md" --json
- Then end your turn and idle. Do not start further work; do not close the terminal.
