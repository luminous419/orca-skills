=== ORCA WORKER-REVIEWER ORCHESTRATION — ANALYSIS PHASE — WORKER TASK ===

current_role: worker
current_phase: ANALYSIS
current_iteration: 1 (max-iterations=5)
run_id: run_cbeaf0ab09ba
risk: high (explicit) — phase gate = phase Reviewer (codex-sol) verdict; then a fresh Final Adversarial Review in a new session.
PHASES: analysis (only). This run NEVER advances to PLAN / DESIGN / IMPLEMENTATION. Do not start them.
branch: main, HEAD bd49055acf1555fc79ae563008aee9b9f6ffd3dc == origin/main (the expected OS-53 baseline). Tracked tree is clean.
  Untracked pre-existing files (artifacts/runs/*, five *_help.txt at the repo root) are NOT yours: do not read them as inputs
  unless listed below, do not delete or move them.
project root: /Users/<user>/aiAssistedProjects/orca-skills (work here; do not create worktrees or branches).

Coordinator pre-checks already done (read-only, 2026-12-17): no open PR; no prior OS-53 run in the runtime run-list or in
artifacts/runs/; installed Skill (~/.claude/skills/orca-worker-reviewer-orchestration) == repo Skill (pycache only);
Orca 1.4.197 / Claude Code 2.1.260 / Codex CLI 0.153.2 / Python 3.11.8 / langgraph 0.2.76 present; quality profile ABSENT;
decision ledger sequence 0 published and admitted CLEAR (B1) before this dispatch. You may re-verify these; you do not repeat
the Orca-side checks with mutating commands.

artifact_contract:
  WRITE  artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md           — your Worker Result (format below; update in place, no suffix)
  WRITE  artifacts/runs/run_cbeaf0ab09ba/evidence/             — supporting, reproducible evidence ONLY (all optional but strongly
         recommended): 00-commands-run.md (ledger of every command/probe you ran, with purpose), import-closure outputs
         (e.g. a stdlib-only script + its output that computes the Python import closure of the standalone entrypoint and of
         the Orca entrypoint and lists which modules import `orca_runtime_harness` / `orca_adapter` / call `orca ...`),
         grep tables for `orca` command strings / env vars / hooks / guides, dependency-inventory tables (CSV or MD).
         Secret-free: no tokens, no dispatch capability strings, no auth material, write home paths as /Users/<user>/...
  READ   (required by ORIGINAL_REQUEST §4) docs/DETERMINISTIC_WORKFLOW.md, docs/AGENT_EXECUTION_CONTRACT.md,
         docs/STANDALONE_CLI_ADAPTER_PLAN.md, docs/conformance/OS37_CONFORMANCE.md, docs/COMPATIBILITY.md,
         docs/OS-14-claude-driver-design.md, docs/ROADMAP.md, README.md, INSTALL.md;
         also docs/ORCA_RUNTIME_PRIMITIVES.md, docs/LANGGRAPH_DEPENDENCIES.md, docs/RELEASING.md,
         docs/OS-14-feasibility-evidence-summary.md, docs/OS-14-permission-scope-proposal.md as needed.
         CODE (verify content, call order and CURRENT line numbers yourself; cite path:line as of HEAD bd49055):
           scripts/deterministic_workflow/* (launcher.py, graph.py, routing.py, ports.py, executor.py, state.py,
             standalone_runtime.py, standalone_adapter.py, standalone_profile.py, standalone_drivers.py, standalone_lifecycle.py,
             standalone_journal.py, standalone_identity.py, standalone_preflight.py, standalone_pty.py, standalone_capture.py,
             standalone_env.py, standalone_interrupt.py, orca_adapter.py, fake_adapter.py, pause_*.py, recovery_*.py,
             watchdog_*.py, quiescence.py, turn_boundary.py, checkpoint_store.py, durable_store.py, audit*.py,
             coordinator_liveness.py, lease_keeper.py, migration.py, artifact_identity.py, contracts.py, graph_spec.py),
           scripts/orca_runtime_harness.py, scripts/run_logging.py, scripts/task_context.py, scripts/decision_contract.py,
           scripts/decision_gate.py, scripts/decision_policy.py, scripts/quality_profile.py, scripts/agent_profile.py,
           scripts/skill_policy.py, scripts/clarification_protocol.py, scripts/final_report.py, scripts/e2e_harness.py,
           scripts/os37_r10_* (HISTORICAL experimental harness — classify, do not confuse with the shipped launcher),
           scripts/release_manifest.py, scripts/build_release.py, scripts/verify_package.py, scripts/validate_skills.py,
           scripts/validate_workflow_graph_docs.py, scripts/ci_lane.py, .github/workflows/ci.yml, requirements-langgraph.txt,
           orca-worker-reviewer-orchestration/{SKILL.md,templates/*,reviews/*,tools/*} and orca-worker-reviewer-loop/*
           (the two existing Skills and their tools/ mirrors), .orca/*.example.yaml.
         Read-only runtime facts you MAY collect (no mutation, no model turns): `claude --help`, `codex --help`,
         `orca --version`, `orca orchestration worker-start --help`, `orca agent launch --help` (expected unsupported on
         1.4.197), `python3 scripts/run_workflow.py --help` and its `--check-runtime`, `python3 scripts/validate_skills.py`
         (read-only validator; report its result, do not fix anything it flags).
  NEVER WRITE: any tracked file (production code, tests, Skills, templates, reviews, validators, docs, ROADMAP, CI, manifests),
         ~/.claude/*, ~/.orca/*, global settings/auth/permissions, any OTHER run's artifacts under artifacts/runs/.
         `git status --porcelain` at the end must show NO tracked change; the only additions are under
         artifacts/runs/run_cbeaf0ab09ba/.
  NEVER RUN: git add/commit/push/checkout/reset/clean/stash/branch; gh pr create/merge; Jira changes; pip/npm/brew installs or
         upgrades; any model turn beyond this dispatched session (no `claude -p`, no `codex exec`, no API calls);
         orca orchestration task-create / worker-start / dispatch / run-create / run-use / terminal create / terminal close
         (you are a dispatched worker; nested orchestration is forbidden and must not be bypassed); `orca orchestration reset`.
         Do NOT run the full test suite lanes (hours, host-load sensitive) — this is ANALYSIS; targeted read-only probes only.
         Do NOT fix, work around, skip or re-run the known main CI failure (OS-51, actions run 41474604544) — only cite it.

relevant_previous_findings: none (first iteration, first OS-53 run). Known, SEPARATE defects you must cite but NOT fix or hide:
  (1) main CI failure at bd49055 — OS-51 (scripts/os48_cut_harness.py supervisor metadata publication race);
  (2) Decision Policy/Gate `explicit_user_authority` evidence mismatch (ledger closed field set vs policy boundary-element
      names) — cited in run_8207df293c29 FINAL_RESULT non-blocking recommendations;
  (3) OS-47 standalone hardening open items and OS-46 recovery items in docs/ROADMAP.md.

=== QUALITY GATE (profile-first) ===
profile_status: absent   (.orca/quality-profile.yaml does not exist — only .orca/quality-profile.example.yaml)
profile_path: .orca/quality-profile.yaml
applicable_quality_attributes: none
blocking_quality_attributes: none
general_gate: G1 explicit requirement violation | G2 result does not work | G3 severe regression |
  G4 data loss / security / irreversible side effect | G5 missing validation evidence
decision_priority: explicit requirements (ORIGINAL_REQUEST §1-§8, verbatim below) -> (no profile attributes) ->
  ANALYSIS phase contract (templates/analysis.md) -> minimal general gate
non_blocking_by_default: style, naming, documentation polish, generic best practice
verdict_semantics: PASS / PASS WITH NOTES -> gate PASS; FAIL / BLOCKED -> gate FAIL
=== END QUALITY GATE ===

=== ANALYSIS PHASE CONTRACT (templates/analysis.md) ===
Role: Senior Software Engineer / System Analyst. Make the current state, problems, constraints and risks explicit so that a
later PLAN/DESIGN does not start from a false premise. Analyze from the actual repository (code, config, tests, docs).
Distinguish 사실(코드/문서에서 확인, path:line 인용) / 추론 / 가설 / 설계 제안 / 미검증 on EVERY major conclusion — use these
five tags literally. Do not hide important unknowns. Focus on state/problem/impact, not on finalizing a solution; proposals are
labelled as proposals. A negative or "not supported today" result is a valid result. Do not implement anything.

Specific obligations from ORIGINAL_REQUEST §4-§5 (read the verbatim text below; it is authoritative):
  A1 Orca Dependency Inventory — classify EVERY dependency into the five classes (1 real external Orca runtime dependency;
     2 source-level coupling to Orca modules; 3 shared policy/schema coupling; 4 name-only historical compatibility;
     5 optional legacy Orca-only feature), with source path, function, line, actual call path, removal-needed?, reusable?.
     Cover: SKILL.md + prompts/templates/reviews; CLI entrypoint + launcher; Python import closure (compute it, don't guess);
     Orca command/API calls; Orca env vars/hooks/guides; config/policy resolution; recovery/watchdog/status; audit/decision
     ledger/artifacts; package manifest/mirrors/validators/CI; install/release docs. A file named "orca_*" is NOT evidence
     of a required dependency by itself.
  A2 Reuse of the shared engine/policy — OS-40 graph + AgentExecutionPort, OS-37/48 StandaloneAdapter/StandaloneRuntime:
     what is reusable unchanged vs what changes at the adapter/composition boundary. No new workflow engine, no duplicate
     policy engine. If a graph/state/routing contract lock or validator must change, state why and the minimal scope.
  A3 Prompt/Policy/Artifact contracts — start from launcher.py build_standalone_prompt_composer(), _import_orca_runtime(),
     orca_runtime_harness.py dispatch_context(), decision_contract.py candidate_skill_paths()/resolve_policy(),
     task_context.py, run_logging.py. Where does standalone prompt composition depend on the Orca harness and on the
     existing SKILL.md path? Compare ways to SHARE Task Context / Review Context / Quality Gate / Risk / Decision Contract
     without duplication. Also: WORKER.md/REVIEW.md vs run-scoped phase artifact contract; Final-Reviewer-only contract
     delivery; actual inputs of correction and validation repair; approved baseline + previous findings; project_root /
     worktree / drill-down consistency; policy & quality-profile re-interpretation after recovery; whether audit and
     final-review provenance hold without any Orca command. Separate verified coupling from unverified hypothesis.
  A4 Standalone multi-agent routing — StandaloneRuntime uses ONE profile per run today: analyze role-aware profile/driver
     selection across Initial launch, session_for(), Preflight, Worker, Phase Reviewer, Correction, Downstream revalidation,
     Validation repair, Fresh Final Reviewer, Session adoption, Resume, Watchdog recovery, Profile migration, Journal and
     immutable authority binding. "One profile -> many profiles" alone is NOT completion. How to preserve profile_digest,
     the content-addressed profile archive, durable launch authority and recovery binding; separate single-profile
     compatibility from the versioning of role-aware routing.
  A5 OS-52 Model Catalog vs OS-53 — propose a non-overlapping boundary (catalog/alias/FQ model id/effort/resolution/
     provider launch+verification contract = OS-52; entrypoint/role-aware driver selection/execution+recovery binding/
     packaging+E2E = OS-53). The user-facing names (Fable, Opus, Sonnet, Haiku; gpt-6-astra-Low..Ultra) are requirements,
     NOT verified installed model ids. Compare OS-37 launch_with_prompt (work delivered at process creation) with OS-49
     verification-before-delivery + pair independence. Investigate but do NOT adopt: typed direct CLI launch, post-ready
     delivery, provider-specific structured verification, reuse of OS-14 launch lease / hosted verification. Effort
     difference is never independence evidence. Distinguish launch args / CLI-reported identity / actually applied model /
     server-independent evidence.
  A6 Standalone operation & recovery — actual support today for run status, human clarification, durable pause/resume,
     cancellation, process ownership, watchdog observation, stale run recovery, out-of-band recovery; separate
     responsibilities vs OS-43/46/47 and OS-6; select the OS-47 open items that MUST close before a safe MVP; never
     deprioritize or bypass an existing safety defect.
  A7 Independent install & packaging — release_manifest.py, build_release.py, verify_package.py, validate_skills.py,
     validate_workflow_graph_docs.py, .github/workflows/ci.yml, requirements-langgraph.txt; the two-Skill-fixed manifest/
     validator contract; a machine with ONLY the new Skill installed must reference neither repo source nor the Orca Skill;
     compare single-source-of-truth + mirror-parity options; initial host scope Claude Code (candidate), macOS/Linux and
     Codex host by evidence.
  A8 Order & ticket boundaries — dependencies/reuse across OS-53, OS-52, OS-51, Decision Policy/Gate bug candidate, OS-46,
     OS-47, OS-14; baseline health before merging production changes; OS-14 Orca driver completion / Orca upgrade are NOT
     prerequisites; decompose into independently verifiable work packages; PROPOSE follow-up tickets and a ROADMAP update
     direction (create/modify nothing).

Worker Result format — artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md (headings EXACTLY as listed, in this order):

# Worker Result

STATUS: COMPLETE | BLOCKED
DECISION_GATE_STATE: CLEAR | ASSUMPTION_ALLOWED | NEEDS_INPUT | CONFLICT

## Request Summary
## 1. Executive Summary
## 2. Current Architecture
## 3. Orca Dependency Inventory
## 4. Reuse / Adapt / Extract / Replace / Retain Matrix
## 5. Standalone Multi-Agent Routing Gap
## 6. Prompt / Policy / Artifact Consistency Analysis
## 7. Model Verification Feasibility
## 8. Recovery and Safety Prerequisites
## 9. Independent Skill Packaging Gap
## 10. Alternative Approaches and Trade-offs
## 11. Proposed OS-52 / OS-53 Scope Boundary
## 12. Proposed Implementation Work Packages and Dependencies
## 13. Revised Roadmap Proposal
## 14. Acceptance Criteria
## 15. Unverified Claims / Required Experiments
## 16. Open Decisions Requiring User Authority
## Validation
## Decision Record (optional)

Mapping to the ANALYSIS template sections (so the Reviewer can check the phase contract): Current State = §2; Findings = §3-§13;
Impact Scope / Dependencies-Constraints = §12 (+§8, §9); Risks = §8 and §10; Assumptions / Unknowns = §15; Recommended Next Step
= §14 (acceptance criteria + an explicit statement whether PLAN/DESIGN may be entered, and on what conditions). §16 lists each
item that needs USER authority with: what is decided, why policy cannot decide it, the options, and what it blocks. Recording an
item as "requires user decision" in §16 is the DELIVERABLE of this analysis — it is NOT itself an open decision item of your own
conduct, so it does not by itself make your gate NEEDS_INPUT.
Each major conclusion carries a current source path:line or document section as evidence. Tables are welcome for §3, §4, §5, §12.
## Validation lists the commands you ran (or points to evidence/00-commands-run.md), the `git status --porcelain` result, the
validate_skills.py result (if run), and the secret-hygiene check of your own artifacts.

=== DECISION GATE CONTRACT (generated) ===

Generated from the live schema (decision_gate.py + the decision_policy block of SKILL.md). Do not paraphrase it and do not copy values from any other document.

Your result body MUST contain BOTH of these exactly once, and they
MUST agree:
  1. the declaration line  DECISION_GATE_STATE: <one of ['CLEAR', 'ASSUMPTION_ALLOWED', 'NEEDS_INPUT', 'CONFLICT']>
  2. exactly one fenced ```decision-gate JSON record   <- THIS IS THE AUTHORITY

REQUIRED fields (13):
  ['run', 'phase', 'iteration', 'state', 'reason_code', 'evidence', 'assumption', 'open_item', 'responsible_phase', 'role', 'verdict', 'source_binding', 'recorded_at']
Plus the mechanics fields for your boundary:
  ledger_schema_version=1  boundary='B2'  source='worker'  role='worker'

CLOSED KEY SET. Any key outside this set is a hard rejection:
  ['assumption', 'blast_radius', 'boundary', 'boundary_element', 'citations', 'classification_attempted', 'compliance', 'evidence', 'grounds', 'impact', 'iteration', 'ledger_schema_version', 'long_term_lock_in', 'monetary_cost', 'open_decision_item', 'open_item', 'phase', 'policy_source', 'prior_open_decision_items', 'privacy', 'reason_code', 'recorded_at', 'responsible_phase', 'retraction', 'retraction_condition', 'reversibility', 'role', 'run', 'scope', 'security', 'sequence', 'source', 'source_binding', 'state', 'user_decision', 'verdict', 'verifies', 'what_is_missing', 'why_policy_cannot_decide', 'why_they_cannot_both_hold']

`state` : CLOSED ENUM -> exactly one of ['CLEAR', 'ASSUMPTION_ALLOWED', 'NEEDS_INPUT', 'CONFLICT']

`reason_code` is determined by `state`:
  `CLEAR` -> `reason_code` MUST be JSON null
  `ASSUMPTION_ALLOWED` -> `reason_code` MUST be exactly one of ['repository_policy', 'explicit_requirement', 'phase_contract', 'quality_profile_attribute']
  `NEEDS_INPUT` -> `reason_code` MUST be exactly one of ['ambiguous_requirement', 'missing_user_intent', 'irreversible_action', 'blast_radius_beyond_scope', 'monetary_cost', 'security_impact', 'privacy_impact', 'compliance_impact', 'long_term_lock_in', 'authority_reserved_to_user', 'unclassifiable_decision']
  `CONFLICT` -> `reason_code` MUST be exactly one of ['requirement_contradiction', 'requirement_vs_accepted_decision', 'requirement_vs_safety_floor']

MACHINE-CONTROL fields. These are TOP-LEVEL record keys, NOT nested inside
`evidence`. They carry enum tokens, not prose:
  `ambiguity` : JSON boolean -> true or false (never a string, never a sentence)
  `explicit_requirement_conflict` : JSON array of non-empty text, at least 2
  `reversibility` : CLOSED ENUM -> exactly one of ['reversible_in_run', 'reversible_with_effort', 'irreversible']
  `blast_radius` : CLOSED ENUM -> exactly one of ['current_change', 'module', 'repository', 'external_system']
  `monetary_cost` : JSON boolean -> true or false (never a string, never a sentence)
  `security` : JSON boolean -> true or false (never a string, never a sentence)
  `privacy` : JSON boolean -> true or false (never a string, never a sentence)
  `compliance` : JSON boolean -> true or false (never a string, never a sentence)
  `long_term_lock_in` : JSON boolean -> true or false (never a string, never a sentence)
  `policy_source` : OBJECT -> {"kind": <one of ['file_path', 'requirement_id', 'quality_attribute_id', 'phase_contract_section']>, "locator": "<non-empty text>", "role": <one of ['determines', 'supports']>}
  `explicit_user_authority` : declared ONLY when it applies; admits []

Fields each reason_code additionally requires:
  reason_code `repository_policy` -> also set TOP-LEVEL fields ['policy_source', 'reversibility', 'impact', 'retraction_condition']
  reason_code `explicit_requirement` -> also set TOP-LEVEL fields ['policy_source', 'reversibility', 'impact', 'retraction_condition']
  reason_code `phase_contract` -> also set TOP-LEVEL fields ['policy_source', 'reversibility', 'impact', 'retraction_condition']
  reason_code `quality_profile_attribute` -> also set TOP-LEVEL fields ['policy_source', 'reversibility', 'impact', 'retraction_condition']
  reason_code `ambiguous_requirement` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `missing_user_intent` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `irreversible_action` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `blast_radius_beyond_scope` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `monetary_cost` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `security_impact` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `privacy_impact` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `compliance_impact` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `long_term_lock_in` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `authority_reserved_to_user` -> also set TOP-LEVEL fields ['boundary_element', 'what_is_missing', 'why_policy_cannot_decide']
  reason_code `unclassifiable_decision` -> also set TOP-LEVEL fields ['what_is_missing', 'why_policy_cannot_decide', 'classification_attempted']
  reason_code `requirement_contradiction` -> also set TOP-LEVEL fields ['citations', 'why_they_cannot_both_hold']
  reason_code `requirement_vs_accepted_decision` -> also set TOP-LEVEL fields ['citations', 'why_they_cannot_both_hold']
  reason_code `requirement_vs_safety_floor` -> also set TOP-LEVEL fields ['citations', 'why_they_cannot_both_hold']

HARD RULES:
  * NEVER put a natural-language sentence in a closed-enum field. Legal values
    are the bare enum tokens above and nothing else.
  * Prose belongs in the free-text fields the contract names, never in an enum
    or boolean field.
  * Booleans are JSON true/false, never a quoted string.
  * Enum tokens are lower_snake_case exactly as written.
  * Emit exactly ONE ```decision-gate fence.
  * Never downgrade a real NEEDS_INPUT/CONFLICT to CLEAR to make the gate pass.

SKELETON -- state CLEAR:
```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B2",
  "source": "worker",
  "role": "worker",
  "run": "run_cbeaf0ab09ba",
  "phase": "analysis",
  "iteration": 1,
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
  "grounds": "<why THIS phase's own conduct crossed no autonomy boundary>",
  "scope": "ANALYSIS iteration 1 worker conduct."
}
```
(For ASSUMPTION_ALLOWED / NEEDS_INPUT / CONFLICT use the same mechanics fields and add exactly the fields the chosen reason_code
requires, as listed above.)

=== END DECISION GATE CONTRACT ===

Gate guidance: the request grants read-only analysis authority within the stated limits and explicitly asks you to RECORD items
that need user authority (§16) — recording them is the deliverable, not an open decision of your own. Your gate is CLEAR unless
YOUR OWN conduct in this iteration needs a user decision (e.g. you would have to modify a tracked file, spend a model turn,
install software, widen permissions, or two explicit requirements contradict each other). In that case use NEEDS_INPUT /
CONFLICT with the closed reason codes, STOP, and ask the Coordinator with `orca orchestration ask` instead of proceeding. Never
write CLEAR because a decision was merely absent — assert it with grounds.

=== ORCA LIFECYCLE ===
- Use the task_id / dispatch_id injected by Orca for THIS dispatch. Do not reuse ids from any other prompt.
- Optional heartbeat every ~20-30 min of work (this analysis may take 1-3 hours):
  orca orchestration send --type heartbeat --subject "alive" --payload '{"taskId":"<task_id>","dispatchId":"<dispatch_id>","phase":"analysis"}' --json
- If you must stop for a user decision: orca orchestration ask --question "<question>" --options "<csv>" --timeout-ms 1800000 --json
  (then wait for the reply; resume with --resume <msg_id> on timeout; do not proceed on a timeout).
- When ANALYSIS.md (STATUS COMPLETE, one DECISION_GATE_STATE line, one decision-gate record) and evidence/ are written and
  `git status --porcelain` shows no tracked change, send exactly ONE worker_done:
  orca orchestration send --type worker_done --subject "ANALYSIS iteration 1: STATUS COMPLETE" \
    --body "<3 sentences: what you analyzed, the key conclusions, what remains open for the user>" \
    --task-id <task_id> --dispatch-id <dispatch_id> --outcome succeeded \
    --files-modified "artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md,artifacts/runs/run_cbeaf0ab09ba/evidence" \
    --report-path "artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md" --json
  On a genuine failure use --outcome failed; never encode failure only in prose.
- Then end your turn and idle at the prompt. Do not start further work, do not close the terminal.

=== ORIGINAL_REQUEST (user, verbatim; authoritative requirement) ===
See artifacts/runs/run_cbeaf0ab09ba/ORIGINAL_REQUEST.md — read it IN FULL before starting; it is the same text as the user's
message and governs §1-§8 above. (It is not inlined here to keep this spec within the dispatch size; the file is the authority.)
