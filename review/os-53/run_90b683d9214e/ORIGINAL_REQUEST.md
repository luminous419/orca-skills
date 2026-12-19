# ORIGINAL_REQUEST (user, verbatim)

Recorded by the Coordinator at run open (run_90b683d9214e, 2026-12-18T15:03Z). Baseline main bd49055acf1555fc79ae563008aee9b9f6ffd3dc (== origin/main at run open). Previous run: artifacts/runs/run_cbeaf0ab09ba/ (immutable research input).

---

/orca-worker-reviewer-orchestration worker=claude-opus reviewer=codex-sol max-iterations=5 phases=analysis risk=high

# OS-53 — Focused ANALYSIS Revision & Independent Validation

**Purpose:** existing ANALYSIS reuse + targeted revision + fresh independent validation.

**Repository:** `luminous419/orca-skills`

**Issue:** https://luminous419.atlassian.net/browse/OS-53

**Previous baseline:** `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` (historical, not a claim about current HEAD).

**Previous run:** `artifacts/runs/run_cbeaf0ab09ba/` — `ESCALATED / OUT_OF_SCOPE_FINAL_REVIEW_FINDING`.

**Scope:** ANALYSIS ONLY. This self-contained request supplements the existing Skill/runtime contracts; it does not override them or grant new execution authority.

## Execution instructions for the Coordinator

This entire prompt is the authoritative revision request; no separate specification file or user-side file placement is required. Preserve it through the existing official request-artifact mechanism. Each Worker, Phase Reviewer and fresh FAR must directly read the new run's preserved `ORIGINAL_REQUEST.md` (or the installed Skill's official equivalent) and relevant prior evidence. Coordinator summaries do not replace that source. Verify the request artifact is complete and accessible before first dispatch; if an agent cannot read it, use only a supported read-only access or integrity-checked new-run input mechanism. Otherwise fail closed. Never modify the old run or its `ORIGINAL_REQUEST.md` to make the new request accessible.

Perform a focused ANALYSIS revision, not a full repeat. Preserve all existing phase, independence, bounded iteration/repair, decision-first, ownership and mandatory FAR contracts. Stop at ANALYSIS; no new run or subsequent phase without separate user approval.

## 1. Authoritative product decisions (D1–D4)

These decisions are user-approved. Do not reopen them as unresolved choices or silently change them. A newly evidenced conflict with a real constraint must follow the existing decision-gate contract. Technical implementation details not specified below remain proposals, not approvals.

| ID | Decision |
|---|---|
| D1 | Independent Skill name `worker-reviewer-orchestration`; direct Standalone is the default, no `runtime=standalone` required. Existing Orca Skill remains a separate compatibility path. No removal, repository rename, silent runtime switching or historical run migration. |
| D2 | OS-53 product delivery/release requires OS-52 Model Catalog and verified model/effort integration. Cross-command-only MVP is an internal milestone, NOT a product release or OS-53 completion. Unsupported/unverifiable selections fail closed. Formal 1.0/license decisions remain OS-15. |
| D3 | Build-time generation of a self-contained Skill distribution from canonical shared source, using real files, with reproducible content, package validation and existing installation compatibility. Do not default to a third committed mirror. Existing mirrors need not be removed now; independent Python-package conversion is not approved. |
| D4 | Configuration-driven Default Profile; no hard-coded model pair in the deterministic engine. Explicit, partial, omitted-role, named-profile, phase and final-reviewer selections must resolve deterministically. Exact default models, schema version and config paths are not yet approved. |

Target user interface (requirements, not verified model availability):

```
/worker-reviewer-orchestration <request>
/worker-reviewer-orchestration worker=Sonnet <request>
/worker-reviewer-orchestration worker=Fable reviewer=gpt-6-astra-High <request>
```

## 2. Evidence, scope and authority

- Previous run directory is immutable research input. Read available `ORIGINAL_REQUEST.md`, `ANALYSIS.md`, phase reviews (iterations 1–5), `FINAL_REVIEW.md`, `FINAL_RESULT.md`, Decision Ledger, audit, task specs, logs and `evidence/`. Report missing/unreadable files; do not invent them.
- Never resume, repair, mutate, move, delete, republish or relabel the previous run. Do not reuse its identities, ledger sequence, approvals, review verdicts or sessions. Its worker `term_9aaa7c89`, reviewer `term_55430376` and FAR `term_afdfa7b4` remain outside this run's lifecycle authority.
- New run ID, task/dispatch identities, ledger, phase review and fresh FAR. Write only new run-scoped artifacts. Existing source, original request artifact and prior run remain read-only. No tracked changes, commit/push/PR/merge, Jira write, session cleanup, install/upgrade, global config/auth/permission changes, nested runs or phase advancement.
- Normal Worker/Reviewer/FAR calls for this run are authorized. No extra paid model turns or experiments. Existing targeted deterministic tests/validators may be run read-only if the installed contract permits and they cannot modify protected inputs or tracked source; no full CI lane, new tests, or OS-51 rerun/reproduction. Record proposed experiments separately with purpose, CLI/provider, bounded calls/cost, permissions, pass/fail and stop conditions; actual experiments require separate approval.
- Before dispatch check repository/branch/HEAD/origin/main (as locally available), working tree, open PRs if accessible, installed Skill/CLI versions, duplicate non-terminal runs and official ledger writer availability. Known historical versions: Orca 1.4.197, Claude Code 2.1.260, Codex CLI 0.153.2. Never assume unchanged. No automatic checkout/rebase/merge. If baseline differs, assess relevant delta and revalidate affected evidence; refuse/escalate if trustworthy execution or analysis is impossible.
- Record read-only inventories and file digests of previous run inputs and the preserved original request artifact before/after, as available. Do not stop external terminals or alter files to obtain a stable snapshot. Distinguish changes caused by this run from externally changing files; report uncertainty rather than assert immutability without evidence. Keep the new run's evidence separate.
- Reuse the previous 16-section ANALYSIS and its measured 53-row inventory, 9 class-1 rows/5 distinct mechanisms, import closure, fixed-key env reads, reuse matrix, 14 routing paths, prompt/artifact gaps, R10-vs-production distinction, Gate A capability precondition and two-stage admission where valid. Historical evidence is NOT a new run measurement or approval. For material conclusions record old path/section/evidence, baseline, current relevance and disposition: REUSED / REVALIDATED / REVISED / WITHDRAWN / UNVERIFIED. Focus on affected conclusions, not mechanical repetition of the whole investigation.
- Source facts require `path:line` at the stated baseline. Distinguish facts, inference, hypothesis, design proposal and unverified claims. Jira requirements below are a supplied snapshot from the prior user-side review, not a claim that the agents have live Jira access. If there is a genuine discrepancy, disclose it.

### Retained context and requirements coverage

- Read the previous `ORIGINAL_REQUEST.md` for the original A1–A8 analysis requirements and `ANALYSIS.md` for their existing dispositions. The new request supersedes only conflicting product decisions and revised findings; all other original requirements and installed Skill contracts remain applicable. Track A1–A8 and ER-001–008 in the new analysis/delta; distinguish unchanged, revalidated, revised and unresolved requirements with evidence and WP/AC links. Do not repeat historical iteration narratives or redo unaffected investigations solely for coverage.
- Carry forward the previous §8 MUST-1..6 and §15 U1..U8/H1..H2 with explicit dispositions; only supersede a claim when the current evidence or an explicit user decision warrants it. In particular, the pinned LangGraph runtime must be a verified install/launch prerequisite for supported execution and recovery, the prompt must have one artifact contract with structured correction findings and correct drill-down, FAR instructions and both admission checks must be enforced, and OS-37 historical real-agent R10 does not establish a green installed-Skill E2E. Retain the DR-9 post-ready-delivery and other historical conformance limitations until supported by appropriate evidence. Do not weaken turn-boundary/audit protection merely to avoid an Orca call.
- Essential inputs include the previous original request, ANALYSIS and enough evidence to substantiate the affected claims and conduct findings. Identify missing or unstable inputs early. Continue only the portions that can be independently and honestly verified; record unverified claims and material blockers, and do not report a provenance-clean approval candidate if a required evidence/immutability check cannot be established. Follow existing decision/escalation semantics rather than inventing authority or editing the previous run.

## 3. Coordinator conduct — previous FAR findings

**R1 (G1 / MAJOR / blocking):** previous Coordinator hand-transcribed a ledger record without writer-stamped `verifies`, moved the refused record and republished the same sequence. Use only the official writer/publication and validation path; no manual records, fabricated writer fields, relocation, deletion, replacement, replay of published sequences, evidence removal or forced CLEAR. Distinguish rejected/unpublished writes from published immutable records using the actual contract. If there is no compliant recovery path, follow the existing escalation procedure. The known `explicit_user_authority` closed-key mismatch is not permission to bypass validation.

**R2 (G4 / MINOR):** all eleven previous task specs reportedly contained a real home path. Every new agent-facing task spec uses repository-relative or approved neutral path representation, no real user home names, credentials, capability tokens or unnecessary personal data. Preserve canonical execution/worktree and ownership identities internally; redaction must not alter actual target identity. Inspect agent-facing inputs before every dispatch using supported mechanisms. If an agent-facing Task Spec needs a redacted copy, sanitize only the new presentation copy, preserving required integrity links and never altering original evidence. Do not add a production validator during this analysis.

Confirm the writer/validation contract and supported pre-dispatch checks before first dispatch. Review original R1/R2 evidence when available and distinguish Coordinator misconduct, structural runtime/validator gaps and unknown causes. Lessons in model memory are not proof of enforcement. Propose deterministic safeguards as separate bug work, not new code in this run. FAR must cover the full new run's conduct, not merely its last task spec or final document.

## 4. Required independent-review findings (ER-001–008)

For each ID, trace the old claim, relevant source/Jira evidence, revision, work-package impact, and acceptance criterion. These are mandatory analysis requirements; their proposed mechanisms are not pre-approved designs.

### ER-001 — Product delivery scope (D2)

Revise old §§11–14/16 and the release-cut/dependency graph.

Internal A: compliant Standalone cross-command routing, immutable execution/recovery binding, existing admission rules, no unverifiable model declaration.

Internal B: OS-52 catalog, configuration resolution, verified model/effort execution and same-command distinct-model admission.

Product RC requires both plus no-Orca installed-Skill E2E, safety and compatibility.

Do not treat generic `claude` + `codex` as proof of the target model-token interface. OS-52 integration is mandatory for OS-53 completion; neither ticket requires finishing the Orca-only OS-14 driver or upgrading Orca.

### ER-002 — Immutable routing and policy binding

Assess the old role-only `role_key -> profile_digest` proposal against phase-specific routing, explicit overrides, final-review override, correction, downstream revalidation, repair, fresh FAR, preflight, reuse, adoption, resume, watchdog, migration and journal/authority binding. Preserve engine/port contracts where possible, but do not claim a resolver alone is sufficient.

- Distinguish immutable run routing snapshot, effective phase/role resolution, per-dispatch/attempt binding, actual session/process identity, requested configuration and observed identity/effort. Consider driver/command, profile digest, catalog/profile source and resolution provenance, requested and expected model/effort; do not conflate launch expectations with observations.
- Corrections/repair and recovery use the correct historical resolution and dispatch authority, not mutable defaults. Evaluate phase transitions and fresh FAR separately. Bind profile fingerprints, session reuse, archive, journal, authority and migration compatibility; preserve legacy v1/v2/single-profile records, refuse unsupported recovery, no forced historical migration.
- Recheck old §6.3(6): same `project_root` does not prove unchanged policy content. Inspect actual snapshot/digest/archive or refusal semantics for quality profile, decision policy, risk, phases, role instructions, Task/Review contracts. Separate existing protections from required changes. A changed file/config must not silently alter a run's applied policy.

### ER-003 — Model/effort verification vs pair independence

Expand old WP-12/13: verification applies to all materialized model/effort selections, explicit or configured, including cross-command, same-command, phase/final-reviewer roles, fresh, reused and recovered sessions. A different command may satisfy the existing categorical independence rule, but is not proof of actual requested model or effort. Do not alter the independence rule without user approval; effort-only differences never establish distinct underlying models.

- Stage 1: reuse full `validate_effective_identity`, including capability precondition before the admission rule. Required declared model without capability ⇒ `AGENT_MODEL_NOT_SUPPORTED` before Run/session creation under the declaration contract. Same-command equal/no-model pair at MEDIUM/HIGH ⇒ existing refusal. No-capability runs do not reach pending pair verification. Preserve LOW-risk no-review semantics and door parity.
- Stage 2: for capable pending pairs, create/attach both pre-work sessions, positively verify identities, admit pair before first real task delivery; refused ⇒ no task delivery, not a claim no process existed. Require a fail-closed delivery barrier and existing ownership handling. Separately assess model/effort verification for cross-command selections even if pair admission was already settled at Stage 1.
- Bind fresh verification evidence to the actual execution target and check reuse/recovery/staleness. Separate requested launch arguments, CLI-reported identity, actual applied model/effort and independent evidence. Never treat LLM self-description, alias strings, process name, capability declaration alone or verification-before-settlement as pre-delivery verification.
- Investigate typed direct launch, post-ready delivery, structured provider evidence and relevant OS-14 lease/hosted concepts as candidates. Historical CLI observations and Orca-hosted results are not shipped Standalone evidence. No model probe in this run; specify bounded experiments and refusal behavior for unverified combinations.
- OS-52 owns shared catalog/resolution/schema and provider launch/verification contract. OS-53 owns Standalone integration, actual target binding, lifecycle and evidence/recovery integration. Avoid duplicate resolvers or verification policy.

### ER-004 — Standalone FAR audit/provenance

Old §6.3(7), §9.2 and U4: `capture=False` is not valid provenance by itself. Plan a release-blocking Standalone audit/evidence producer or equivalent, preserving existing FAR requirements.

Bind run/task/dispatch, actual delivered Task Spec/prompt, retained redacted input and its verifiable relationship to original payload, delivery digest/evidence, fresh independent reviewer session, execution ownership, model/effort evidence where applicable, reviewed artifact/baseline/commit digest, verdict, settlement and relevant ledger binding.

Preserve redaction and integrity simultaneously; don't equate Orca receipts with Standalone evidence. Identify reusable audit schema and missing producer; do not implement it now.

### ER-005 — Installed-Skill E2E and release criteria

Expand WP-11 into separate evidence layers:

- A: deterministic engine/fixtures
- B: shipped Standalone launcher
- C: actual installed-Skill slash invocation
- D: OS-52 verified integration
- E: negative/recovery/legacy regression

A/B and historical R10 cannot satisfy C/D.

Final RC coverage: clean local POSIX environment with no Orca installation/binary/server/process/session markers or legacy Skill fallback; install only the new Skill and documented dependencies, execute outside repository checkout from supported host without manual state/profile JSON or runtime flag.

Actual Claude/Codex mixed-provider dispatch, default/partial/explicit and supported phase/final model/effort routing, verified same-command distinct-model representative pair, intentional Worker defect → Reviewer FAIL → correction → PASS, fresh FAR, clarification → durable pause → response → resume.

Negative tests for unsupported selections, stale/mismatch/partial evidence, UNKNOWN, duplicate dispatch/settlement, recovery/adoption binding and ownership.

Verify legacy compatibility, package/validators, all six CI jobs on the final reviewed PR SHA, fresh FAR and post-authorized-merge main push CI against the actual merge SHA.

Initial host candidate is Claude Code on macOS/Linux; Codex as an agent driver is distinct from Codex as Coordinator host, which remains unverified. Declare exact supported host/OS/CLI/version scope and do not assume Windows or additional hosts.

Separate fixture evidence from authorized real-agent experiments; do not claim universal support or run experiments now.

### ER-006 — Packaging (D3)

Revise P1/P2/P3 assessment. Existing symlink prohibition does not rule out real-file build-time copy; a Python packaging format is not inherently a third-party runtime dependency.

P2 is chosen; analyze real-file generation from canonical source with explicit per-Skill manifest and import closure, source-to-package digest mapping, deterministic generation, normalized archive metadata, missing/unexpected/stale file detection, generated-artifact reviewability and CI validation of both source and distributions.

Preserve legacy direct-copy installation where supported and document a compatible transition/new generated-install path; do not assume immediate deletion of current mirrors.

Ensure standalone distribution doesn't require Orca imports, legacy Skill or repository source. Identify actual policy conflicts and options without reopening D3 absent a demonstrated conflict. No builder or generated files implemented during ANALYSIS.

### ER-007 — Configuration-driven default routing (D4)

Assess exact current source/Jira precedence; retain explicit named profile > project default_profile > user default_profile > documented compatibility behavior, and explicit role > phase selection > selected defaults.

Preserve the separate Final Reviewer precedence (`final_review.reviewer > explicit reviewer > defaults.reviewer`); do not fold it into generic phase selection. Only omitted roles resolve from defaults.

Preserve whole selected definitions (no partial field merging across sources), closed schema, collision detection, invalid/unknown/missing roles/profile/catalog/model/effort refusal and legacy compatibility.

New product's missing/invalid default fails explicitly; no silent model/provider/effort fallback. Legacy compatibility behavior must remain confined to its explicitly supported legacy path and is not a fallback for the new independent entrypoint.

Apply the same admission and verification to defaults as explicit requests. Provide a valid configurable installation/default setup as a design goal; no hard-coded engine pair. Actual schema/path/default model still to be designed and validated.

### ER-008 — Baseline health and release safety dependencies

Withdraw or justify old `Decision Gate bug blocks nothing` conclusion against Jira requirements.

Treat the closed-key mismatch as a separate P0 safety prerequisite for product delivery: policy-valid NEEDS_INPUT → gate → ledger → clarification → resume must work without schema/evidence bypass.

OS-51 is a separate CI restoration task; trustworthy baseline required before production merges.

Compare actual OS-46/47 requirements below against current source, classify hard/conditional/deferred release dependencies with evidence and limitations; no existing protection regression or silent workaround.

Analysis/design can proceed on a red baseline if safe and truthful, but merge/release cannot claim waived safety or CI completion.

## 5. Jira requirements snapshot (supplied; no live access required)

This section reflects the actual Jira descriptions reviewed before this request. Ticket status alone does not prove current defect presence or closure. Verify against source where available; preserve gaps and distinguish historical evidence from current findings.

### OS-46 — Coordinator turn/API failure recovery

https://luminous419.atlassian.net/browse/OS-46

Out-of-band supervisor works after Coordinator turn/process termination, API/server/connection loss, or Worker failure without normal completion. Detect non-terminal unfinished work lacking an effective progress owner, recover without user message, handle live attributable waiter vs orphan vs scheduled/in-progress/failed recovery vs paused/terminal state, retain durable status/attempt/owner/trigger/checkpoint/retry deadline, fail closed on unreadable ownership/state/liveness.

Repeated/concurrent sweeps and restart must be idempotent; no duplicate deliveries, settlements, tasks, dispatches or waiters. Status questions do not grant authority or change state.

Checkpoints for future fault injection:

- W1: `worker_done` durable
- W2: delivery consumed/acknowledged
- W3: Worker settled/released
- W4: Reviewer task runnable
- W5: exactly one owned Reviewer dispatch

Termination at each adjacent boundary must converge to W5 or legitimate terminal/decision state without manual wake-up. Preserve OS-43/44 protections.

OS-46 owns recovery initiation and convergence; OS-53 owns correct role-aware execution/recovery binding. Assess release-blocking subset vs safe deferrals without claiming full OS-46 already shipped.

### OS-47 — Standalone lifecycle and preflight hardening

https://luminous419.atlassian.net/browse/OS-47

| ID | Jira work item | Release-safety focus |
|---|---|---|
| 47-1 | Distinguish stale process-table observations from recycled/foreign PID; preserve typed unverifiable after signal | Ownership |
| 47-2 | Torn trailing migration NDJSON record; distinguish mid-file corruption/tampering and preserve valid prefix | Migration/recovery |
| 47-3 | Prevent direct interrupt of already-settled dispatch; no COMPLETED regression | Settlement |
| 47-4 | Deadline-expired readiness must not return ready; consistent journal state | Delivery |
| 47-5 | Reject non-positive PID/PGID/SID before ownership record | Process identity |
| 47-6 | Bounded/non-blocking preflight reaping; no unbounded waitpid after EOF | Liveness |
| 47-7 | Validate auth-probe required flags before spawn | Preflight |
| 47-8 | Preserve structured preview record boundaries; partial prefix non-classifiable | Evidence |
| 47-9 | Release distinguishes proven exit from unreadable ownership; identity-fenced reap | Lifecycle |

For every item, check OS-48/current baseline evidence, classify:

- RESOLVED
- CONFIRMED OUTSTANDING
- UNVERIFIED
- NOT APPLICABLE

And separately:

- RELEASE-BLOCKING
- CONDITIONAL
- SAFE DEFERRED

Deferral requires actual supported-surface and call-path evidence, not a weaker label. Treat ownership, settlement, readiness, process identity, bounded reap and truthful release as critical. Migration/preview limitations only justify deferral if demonstrably safe.

Future regressions must prove negative/unknown evidence never becomes absence, ownership, readiness or release success and preserve OS-31/40/42/43/44 contracts.

Jira asks behavior-based regression, mirrors/package/CI six jobs and fresh FAR; do not execute a fix here.

### OS-51 — Restore main CI

https://luminous419.atlassian.net/browse/OS-51

Historical baseline `bd49055...`, PR #40 CI 6/6; main push run 41474604544 (https://github.com/luminous419/orca-skills/actions/runs/41474604544) 5/6 (Python 3.12 / LangGraph absent), `JSONDecodeError` in `scripts/os48_cut_harness.py` metadata read.

Existence-before-complete-publication is a hypothesis, not proven cause.

Separate bounded test-infrastructure fix, deterministic interleaving through actual helper, complete-record publication, preserve failure/cleanup/time bounds, no assertion/skip weakening or blind retry.

Future six-job final SHA CI/fresh FAR and post-authorized-merge main push CI are required. No fix or rerun for this ANALYSIS.

### OS-52 — Model Catalog, Reasoning Effort and Default Agent Routing

https://luminous419.atlassian.net/browse/OS-52

Owns common catalog/schema, alias and fully qualified model ID, effort, explicit/default/phase/final precedence, typed provider launch/verification, immutable resolved routing, v1/v2/wrapper compatibility and configuration-driven extension.

Reject unknown/collision/malformed/unsupported inputs, no raw shell-fragment injection or silent fallback, preserve Gate A/B, reuse/recovery/UNKNOWN and independence contracts.

Standalone-first; Orca-only driver and company PortKey/GLM verification are separate OS-14 scope. Actual host model/effort verification and authorized representative E2E are required, not inferred from help or fake success.

Requested Claude aliases:

- Fable
- Opus
- Sonnet
- Haiku

Requested Codex aliases:

- gpt-6-astra-Low
- gpt-6-astra-Medium
- gpt-6-astra-High
- gpt-6-astra-Extra-High
- gpt-6-astra-Max
- gpt-6-astra-Ultra

They are user-facing requirements, not verified IDs, efforts or account capability. Effort is not independent model identity. Validate installed version and actual evidence separately in future approved experiments.

### OS-53 — Deliver Orca-independent Skill

https://luminous419.atlassian.net/browse/OS-53

Owns entrypoint, standalone default, no Orca dependency, shared phase/role/attempt-aware execution, immutable profile/driver/recovery binding, standalone evidence/audit, independent packaging and installed-Skill integration.

Reuse OS-27/40 graph, OS-37/48 runtime, OS-49 verification protections. Preserve risk/quality, bounded correction/repair, HIGH downstream revalidation, decision-first/human authority, fresh FAR, no duplicate effects and no silent fallback or UNKNOWN redelivery.

One shared resolver and immutable per-dispatch authority with OS-52.

Product completion requires OS-52 verified model/effort integration, required safety dependencies, clean installed-Skill E2E, legacy regressions, documentation and trustworthy CI.

Existing completed foundations stay historical; no auto-close/rename/removal, permission expansion, unsupported platform claims or release approval.

## 6. Work packages, bug candidates and dependency outputs

Reuse prior WP-0..13 where appropriate; map retained/revised/new IDs rather than renumber arbitrarily.

At minimum, trace distinct responsibilities for:

- Baseline CI and Decision Gate bug
- Shared prompt extraction
- One artifact contract/structured findings/drill-down
- FAR instructions
- Role/phase resolver
- Gate A and pre-delivery pair barrier
- Immutable policy/routing and recovery/adoption
- Standalone audit/provenance
- Build generator and manifests/validators
- Independent entrypoint and configurable defaults
- OS-52 catalog/verification for all model-aware roles
- Release-blocking OS-46/47 subset
- Installed-Skill E2E, legacy regression and documentation

Correct old WP-13 same-command-only scope. Avoid circular OS-52/53 dependencies and duplicate implementations.

For each package record owner (existing or proposed ticket), dependency, reused component, changed contract, proposed PR boundary, pass/refusal evidence, parallelism and release-blocking status.

Distinguish ANALYSIS/PLAN/DESIGN entry, production merge prerequisites, internal A/B and product RC.

Update proposed ROADMAP direction to independent-first, historical vs current evidence, actual milestone dependencies and separate company/legacy lane.

Assess overlap with OS-6/11/39 and the separate OS-14/15 scope rather than duplicating or silently closing existing work. No roadmap edit now.

| Candidate | Proposed focus |
|---|---|
| BUG-A | Decision Policy/Gate closed-key mismatch (P0 prerequisite) |
| BUG-B | Standalone Gate A categorical independence enforcement gap |
| BUG-C | Standalone prompt/artifact/correction-context inconsistency |
| BUG-D | Standalone FAR contract and provenance gap |
| BUG-E | Coordinator ledger writer misuse / append-only violation |
| BUG-F | Agent-facing home-directory disclosure |

For each, provide source evidence or unverified cause, affected runtime/host, existing protection impact, overlap with existing tickets (including OS-47), proposed owner/priority/release dependency and regression evidence.

R1/R2 root cause is NOT established by prior summary alone. Propose tickets only; create or edit none.

## 7. Deliverables and fresh validation

In the new run directory, produce `ANALYSIS.md` with the prior 16-section structure (do not duplicate historical review iteration narratives):

1. Executive Summary
2. Current Architecture
3. Orca Dependency Inventory
4. Reuse / Adapt / Extract / Replace / Retain Matrix
5. Standalone Multi-Agent Routing Gap
6. Prompt / Policy / Artifact Consistency Analysis
7. Model Verification Feasibility
8. Recovery and Safety Prerequisites
9. Independent Skill Packaging Gap
10. Alternative Approaches and Trade-offs
11. Proposed OS-52 / OS-53 Scope Boundary
12. Proposed Implementation Work Packages and Dependencies
13. Revised Roadmap Proposal
14. Acceptance Criteria
15. Unverified Claims / Required Experiments
16. Open Decisions Requiring User Authority (D1–D4 resolved; list only genuine new choices)

Supporting artifacts, concise and cross-referenced rather than repeating the main text:

- `ANALYSIS_DELTA.md`: ER-001–008 dispositions, reused/revised/withdrawn/unverified conclusions and changed WP/AC with evidence references.
- `PRODUCT_DECISIONS.md`: D1–D4 explicit authority (this user request), approved constraints and remaining technical choices. Not a replacement for official Decision Ledger.
- `DEPENDENCY_MATRIX.md`: actual Jira requirements, bug candidates, owners/dependencies, internal A/B, merge/release prerequisites.
- `PROVENANCE_VALIDATION.md`: original request and prior-input identity, source baseline/drift, historical vs current evidence, R1/R2 checks and limitations. Use staged/final observations honestly; do not fabricate future FAR results or rewrite immutable evidence to make a digest match.

Existing official phase-review, audit, ledger, FAR and final-result artifacts remain mandatory and follow the installed lifecycle, including correction/repair limits. Supporting documents do not substitute for those records.

Phase Reviewer must independently read the preserved original request and prior relevant evidence; review A1–A8 retained requirements, ER-001–008, D1–D4, retained MUST items and unverified claims, updated conclusions/WP/AC, stale contradictions, source evidence, current limitations and scope adherence.

Revalidate the affected old claims, not merely the delta text. Do not inherit prior PASS or reduce review semantics.

Fresh FAR (not a previous or phase reviewer session) independently verifies all content/architecture and the full new run's conduct: official ledger publication/sequence/fields, every available task spec, reviewer freshness, dispatch identity, audit/provenance, previous input immutability, no unauthorized changes/probes/validation workaround.

Check R1/R2 explicitly. Keep content verdict distinct from global gate. If an out-of-scope Coordinator finding is blocking, follow existing escalation; never force-map it to a Worker phase or invent repair authority. No new run after failure without user approval.

## 8. Final report and stop condition

Report:

- New run ID
- Actual terminal status/reason
- Baseline and limitations
- Phase verdict/iteration count
- FAR/content/global verdict
- Official ledger state
- R1/R2 disposition
- Previous-run and original-request immutability
- D1–D4 and ER-001–008 status
- Key revised conclusions
- OS-52/53 boundary
- WP dependencies and OS-46/47 release blockers
- Proposed bugs
- Future experiments/genuine user decisions
- Artifact paths
- Recommendation for PLAN/DESIGN entry

A provenance-clean analysis is an approval candidate only after all required gates pass; a failed/blocked/escalated run remains exactly that.

**Stop at ANALYSIS regardless of outcome. PLAN/DESIGN requires separate user approval.**
