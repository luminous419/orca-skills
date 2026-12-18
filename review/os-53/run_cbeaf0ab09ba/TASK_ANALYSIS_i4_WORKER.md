=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — WORKER CORRECTION TASK (iteration 4) ===

current_role: worker
current_phase: ANALYSIS
current_iteration: 4 (max-iterations=5; iterations 1-3 phase gate = FAIL; after this round ONE iteration remains)
run_id: run_cbeaf0ab09ba
risk: high (explicit) — phase gate = phase Reviewer (codex-sol) verdict; then a fresh Final Adversarial Review in a new
session. ANALYSIS ONLY: never advance to PLAN / DESIGN / IMPLEMENTATION.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main. Tracked tree is clean and MUST stay clean.
project root: /Users/<user>/aiAssistedProjects/orca-skills

CORRECTION round 3. Session memory is not authority. Authorities, in order: ORIGINAL_REQUEST.md,
artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration3.md (the FAIL review you must resolve), the repository at HEAD,
this spec. All constraints of TASK_ANALYSIS_i1_WORKER.md / i2 / i3 apply unchanged.

The review is NARROW and says so: "no new finding ID is required"; F-002/F-003/F-004 are NOT REGRESSED (do not touch them);
N-001/N-002 retained. The underlying evidence for F-001 and most of F-005 is already accepted. What remains are TEXT
CONTRADICTIONS between the corrected parts and nearby conclusions, plus a ledger omission and one unowned barrier. Make a
SURGICAL correction: change exactly what the two Required Actions name and whatever those edits make inconsistent. Do not
re-derive, re-tool or re-tag anything else. Before sending worker_done, re-read §3 and §7.3b end-to-end once, looking only
for sentences that contradict the corrected statements — that is the failure mode of the last two rounds.

artifact_contract:
  WRITE  artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md         — in place. Extend `## Review Feedback Resolution` with an
         "Iteration 4" subsection tracing F-001 and F-005 (what changed, exact section/line ranges, why it satisfies the
         Required Action). Keep earlier resolution text.
  WRITE  artifacts/runs/run_cbeaf0ab09ba/evidence/00-commands-run.md — APPEND an iteration-4 section; within it (or as an
         appended correction note under the iteration-3 section WITHOUT rewriting the original N5 line) record BOTH the
         initial truncated 5-line cross-check result and the rerun that produced the delivered 13-line result. Historical
         lines stay as they were; corrections are appended, not edited.
  READ   REVIEW_ANALYSIS_iteration3.md (whole); scripts/agent_profile.py:1232-1313 (effective_identity_admission —
         note that `independent` is returned both at :1276-1277 (different commands, declaration) and at :1291-1298
         (verified distinct models, post-session), and `refused` both at :1280-1286 / :1300-1309 (declaration-settled) and
         at :1293-1297 / :1311-1313 (after verification/evidence failure)); orca-worker-reviewer-orchestration/SKILL.md:
         739-755 (pending lifecycle); your own §3.1, §3.1a, §3.2, §7.3b, MUST-6 (§8), WP-4a/WP-13 (§12), AC-11 (§14), D2 (§16),
         evidence/32-dependency-inventory-v3.md:151-176, evidence/23-orca-env-reads-v3.md.
  NEVER WRITE / NEVER RUN: identical to iterations 1-3.

relevant_previous_findings (REVIEW_ANALYSIS_iteration3.md — read the full text):

  F-001 (G2, MAJOR, BLOCKING) — NOT RESOLVED. Location ANALYSIS.md:256-313; evidence/32-dependency-inventory-v3.md:151-176;
        evidence/00-commands-run.md iteration-3 N5.
        The row/mechanism distinction (9 classified rows -> 5 mechanisms M1-M5) is correctly established at :258-260 and
        :273-289 and in the v3 inventory, but ANALYSIS.md:308-313 then says "The 9 class-1 mechanisms" and enumerates
        overlapping facets (CLI verb surface, gated audit capture) — the iteration-2 double-counting phrasing reappearing.
        Also the command ledger item N5 records 5 cross-check lines while the delivered tool/evidence has 13; the rerun is
        explained in the evidence but not recorded in the ledger.
        Required Action: replace the stale :308-313 conclusion with the established 9-classified-row / 5-mechanism result
        and its accurate components (facets named as facets of M1-M5, never as additional mechanisms); correct or append the
        command ledger so it records both the initial truncated result and the rerun, without rewriting historical evidence.

  F-005 (G2, MAJOR, BLOCKING) — NOT RESOLVED. Location ANALYSIS.md:817-866 (§7.3b), :939-963 (MUST-6), :1188-1193 (WP-4a/
        WP-13), :1461-1495 (D2); agent_profile.py:1238-1246,1272-1313; SKILL.md:739-755.
        AC-11 and WP-13 now state the correct pre-delivery guarantee, and D2 no longer claims pending verification happens
        before process creation. But §7.3b:855-859 says ALL `independent` and ALL `refused` outcomes are declaration-time
        (before any session/process), and MUST-6:947-958 repeats it — yet effective_identity_admission returns `independent`
        for verified-distinct models after both sessions exist (:1291-1298) and `refused` after verification/evidence
        failure (:1293-1297, :1311-1313). Timing is a property of the EVALUATION STAGE, not of the final state name.
        Additionally WP-4a:1188 and D2:1484-1492 route pending pairs to "WP-13's pre-delivery barrier" while saying WP-13
        does not exist (it waits for OS-52), so D2 option (b) depends on a barrier no listed package owns.
        Required Action: rewrite §7.3b and MUST-6 around TWO EVALUATION STAGES rather than three final-state labels:
          Stage 1 — declaration evaluation (before any Run/session/process): cross-command -> independent; same command
                    with same/no model or unverifiable placement -> refused; same command with distinct requested models ->
                    pending_model_verification.
          Stage 2 — pre-delivery re-evaluation after BOTH sessions exist and both identities were requested+verified:
                    verified-distinct -> independent (deliver); verification failure / equality / stale or mismatched
                    evidence -> refused / model_selection_pair_unadmitted (NO task delivery; no worker-start / dispatch /
                    terminal send); nothing is delivered until admission.
        Align the table's citations (:1276-1277 / :1280-1286 / :1300-1309 for stage 1; :1291-1298 / :1293-1297 / :1311-1313
        for stage 2) and reason codes with those transitions. Then assign the MINIMAL pre-delivery refusal-only barrier
        (the stage-2 "no delivery until admission" check, with no model-verification capability of its own) to an actual
        work package that exists BEFORE WP-13/OS-52 — either a new small WP (e.g. WP-4b) or an explicit sub-item of WP-4a —
        or remove D2 option (b). WP-4a cannot route to a barrier that exists only inside an absent WP-13. Propagate the
        same stage-based wording to AC-11, WP-13 and D2 where they reference it, and to §10/§1 if they restate it.

Correction rules: resolve both findings by id in the Iteration-4 resolution subsection; if you disagree with a point, say so
with repository evidence (the Reviewer re-judges); never silently ignore a point. Do not reopen resolved findings; do not
widen scope; do not implement. Re-run `git status --porcelain` and the hygiene grep; validate_skills.py may be re-run.

=== DECISION GATE CONTRACT (iteration 4) ===
Identical to iteration 1's generated contract with iteration = 4. Exactly one `DECISION_GATE_STATE:` line and exactly one
```decision-gate fence, agreeing. CLEAR skeleton:
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B2",
  "source": "worker",
  "role": "worker",
  "run": "run_cbeaf0ab09ba",
  "phase": "analysis",
  "iteration": 4,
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
  "scope": "ANALYSIS iteration 4 worker conduct."
}
```
Closed key set, reason_code rules and machine-control field types exactly as in iteration 1. Never downgrade a real
NEEDS_INPUT/CONFLICT; never write CLEAR because a decision was merely absent.

=== ORCA LIFECYCLE ===
- Use ONLY the task_id / dispatch_id injected by Orca for THIS dispatch (earlier ids are stale).
- Optional heartbeat every ~20 min with both ids (phase "analysis-correction-4").
- If you must stop for a user decision: orca orchestration ask --question "<question>" --options "<csv>" --timeout-ms 1800000 --json
- When done and `git status --porcelain` shows no tracked change, send exactly ONE worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS iteration 4 (correction): STATUS COMPLETE" \
    --body "<3 sentences: how F-001 and F-005 were resolved, which sections/lines changed, what remains open>" \
    --task-id <task_id> --dispatch-id <dispatch_id> --outcome succeeded \
    --files-modified "artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md,artifacts/runs/run_cbeaf0ab09ba/evidence" \
    --report-path "artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md" --json
- Then end your turn and idle. Do not start further work; do not close the terminal.
