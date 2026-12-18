# Worker Result

STATUS: COMPLETE
DECISION_GATE_STATE: CLEAR

## Request Summary

OS-53 **focused ANALYSIS revision — iteration 2, a CORRECTION round** (ANALYSIS phase only;
PLAN / DESIGN / IMPLEMENTATION are out of scope and were not entered; no new run was created).
Iteration 1's phase gate was **FAIL** on four blocking evidence findings; all four are **accepted and
resolved by new direct evidence** in `## Review Feedback Resolution`, and the conclusions they touch —
OS-47 47-2 / 47-4 / 47-8, the ER-002 policy-binding gap and the R1 / BUG-E root cause — are
reclassified there and in every dependent document. The authoritative request is
`<REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md`, read in full — all 390 lines, §1 … §8;
sha256 `f436907fe9acd1db7c47ddba45a5fc4a52ab600a7a1780d3429b773ef7860404`, equal to the Coordinator's
pre-recorded digest. It asks for **existing-ANALYSIS reuse + targeted revision + fresh independent
validation**, not a repeat: (a) revise the prior analysis for the four user-approved product decisions
**D1–D4** and the eight required independent-review findings **ER-001 … ER-008**; (b) **independently
review the prior run's R1/R2 evidence** as inputs to BUG-E / BUG-F, distinguishing Coordinator
misconduct from a structural runtime/validator gap from an unknown cause; (c) **preserve what remains
valid**. The previous run `artifacts/runs/run_cbeaf0ab09ba/` is immutable research input.

Baseline: `main` @ `bd49055acf1555fc79ae563008aee9b9f6ffd3dc`, verified equal to `origin/main` at the
start **and** the end of this dispatch; tracked tree clean throughout. Repository root is written
`<REPO>`; no real home path appears in any artifact this Worker wrote.

**Evidence tags**, used literally, one per sentence or bullet it opens: **사실** (verified in code or a
document with a `path:line` citation re-read at HEAD `bd49055`), **추론** (inference from verified
facts), **가설** (hypothesis), **설계 제안** (design proposal, never a decision), **미검증**
(explicitly unverified).

**Disposition tags**, on every material conclusion, relative to the prior ANALYSIS: **REUSED** ·
**REVALIDATED** · **REVISED** · **WITHDRAWN** · **UNVERIFIED**. The per-item delta table, the citation
corrections and the A1–A8 coverage matrix are in `ANALYSIS_DELTA.md`; D1–D4 authority and the
remaining technical proposals are in `PRODUCT_DECISIONS.md`; the Jira/WP/BUG matrices are in
`DEPENDENCY_MATRIX.md`; request/input identity, baseline drift and the R1/R2 review are in
`PROVENANCE_VALIDATION.md`. **This is a revision: sections whose conclusions are unchanged state the
disposition and point at the prior text rather than reprinting it.**

---

## 1. Executive Summary

**REVISED — the single biggest change is the release cut, and it is a product decision, not a
finding.** D2 makes OS-52's Model Catalog and **verified** model/effort integration **mandatory** for
OS-53 delivery. The prior analysis's headline — "WP-0..WP-11 is a complete, compliant independent
product" (prior §12) — is **WITHDRAWN**. That scope is now **Internal A**: an internal milestone.
Delivery has three gates — **Internal A** (compliant Standalone cross-command routing, immutable
execution/recovery binding, the existing admission rules invoked whole, no unverifiable model
declaration), **Internal B** (OS-52 catalog, configuration resolution, verified model+effort
execution, same-command distinct-model admission), and **Product RC** (A + B + a no-Orca
installed-Skill E2E + safety + compatibility). **사실 — and generic `claude` + `codex` is not proof of
the target model-token interface**: `DRIVER_KINDS = ("claude", "codex")`
(`standalone_profile.py:40`) names **commands**, and `INSTALL.md:31-35` states that with generic
commands "model selection is the responsibility of each CLI's current configuration; the Skill does not
choose or guarantee a model". A cross-command pair proves **routing**; it can never prove a model
token. (§11, §13, ER-001.)

**REUSED, unchanged, and still the load-bearing safety conclusion — MUST-6 / BUG-B.** **사실** The
Worker/Reviewer independence rule is **categorical** — "it applies to every materialized
Worker/Reviewer pair, **on both runtimes**, at every schema version including v1"
(`agent_profile.py:1200-1204`) — and it has **no invocation site on the standalone door**:
`validate_effective_identity` is called from exactly two production places, `skill_policy.py:590` and
`launcher.py:3018` inside `orca_run_routing`, which only `build_orca_adapter` reaches. A standalone
launch constructs no `RunRouting` at all. **사실** Today's single-profile standalone run puts both
roles on the same command with no model on either side, which the rule answers
`ADMISSION_REFUSED` / `WORKER_REVIEWER_MUST_DIFFER` (`:1283-1286`). **추론** That is a **missing gate
in the currently shipped engine**, not permission — `launcher.py:3011-3014` states "Every validation
the Coordinator's door applies must also land here or the shipped launcher becomes a weaker entrance
into the same runtime." Every clause of the prior §7.3a/§7.3b derivation was re-read at HEAD and holds,
including the two-stage timing and the capability precondition. (§7.3, §8.3.)

**REVISED — a resolver alone binds nothing, and the baseline already contains more than the prior
analysis read.** **사실** `bd49055` is the merge of PR #40, so the OS-14 **launch lease** with its
three driver-local refusal names, revocation and "never authority" rule
(`orca_runtime_harness.py:1008-1200`), **round-scoped target disposal** (`:1256-1300`),
`routing_binding()` (`:3704`) and **`agent_profile.driver_type_id`** — a durable, injective,
round-trip-verified driver **class** identity derived on both doors "before a harness, Run, Task,
Dispatch or terminal exists" (`agent_profile.py:1422-1450`; called at `launcher.py:3030`) — are
**already in the tree the prior analysis measured**. The prior analysis listed the lease only as an
unadopted candidate (prior §7.4 row 4) and did not record that its foundation had landed. **추론** The
old `role_key -> profile_digest` proposal is therefore necessary but **not sufficient**: §5.2 separates
six distinct layers (immutable routing snapshot / effective phase-role resolution / per-dispatch
binding / actual session identity / requested configuration / observed identity+effort), and WP-5 now
**reuses** the in-tree mechanisms instead of proposing a parallel one. (§5, ER-002.)

**REVISED — §6.3(6) "same `project_root` does not prove unchanged policy" is PARTIALLY SOUND, and the
gap is narrower than iteration 1 said.** *(Review finding F-002; established by direct probe,
`evidence/11-composition-record-probe.py`.)* **사실 — (a) the record's own stored inputs ARE bound.**
`objective`, `requested_phases`, `risk`, the absolute `project_root` and the **complete
`role_instructions` mapping, text included**, are placed in the composition record
(`launcher.py:1552-1577`), hashed as one canonical serialisation (`:1585-1592`), archived write-once by
digest (`:1607-1635`), **verified against the bound digest** on load with a typed refusal for a
mismatch (`:1660-1684`), and reconstructed from those same values (`:1688-1702`); the probe confirms the
digest moves when the role text, risk or phases move, and that a tampered archive is refused by name.
**So iteration 1's claim that risk, phases and role-instruction text are unpinned is WITHDRAWN.**
**사실 — (b) what is NOT content-bound is external document and code content:** the quality-profile
**document** under the stored root, re-read on every composer build including the recovery rebuild
(`:2221-2223`), and the decision policy and Task/Review contracts resolved from SKILL.md at runtime
(`orca_runtime_harness.py:169-170` at import; `resolve_policy()` per render). **사실 — (c)** every
`dispatch_context` block and contract projection is **recomputed** from (a)+(b) at each render and
stored nowhere. **추론** So the real gap is that a **valid** external document whose content changed
under an unchanged root is re-read and applied with no refusal by name — while an **invalid** profile
*is* refused pre-dispatch (`INVALID_QUALITY_PROFILE`, `:2224-2229`). Closing exactly (b) is a named
part of WP-5. (§6.3.)

**REVISED — verification is not a same-command problem.** The prior WP-13 was scoped to "same-command
two-model pairs only". **추론** That is the error ER-003 names: a different command satisfies the
categorical **independence** rule but is **no** evidence of the actual requested **model** or
**effort**. Verification applies to **every materialized model/effort selection** — explicit or
configured, cross-command or same-command, phase or final-reviewer role, fresh, reused or recovered
session — with Stage 1 the full `validate_effective_identity` (capability precondition first), Stage 2
the capable pending pairs, a **fail-closed delivery barrier**, and evidence bound to the **actual
execution target**. **사실** `reasoning_effort` appears **nowhere** in `scripts/`, and the count of
`effort` in `agent_profile.py` is **0**; the identity key is the effective `(command, resolved model)`
pair (`:188-190`). **추론** Effort is therefore not a component of identity, and effort-only
differences never establish distinct underlying models. (§7, ER-003.)

**REVISED and sharpened — `capture=False` costs more than the prior analysis recorded.** **사실**
`write_final_review_audit_record` defaults `capture=True` (`run_logging.py:3168`); with
`capture=False` the stored Task Spec **and** the delivery evidence **and** — the part the prior U4
missed — **the repository state** are all replaced by `CAPTURE_DISABLED_ERROR`, because
`_capture_repository_state()` (`:1619-1637`) is `capture`-gated too (`:3244`). So a standalone FAR
record today carries **no reviewed baseline or commit digest**, which ER-004 explicitly requires.
**추론** The record **schema** is reusable — it already carries `reviewer_requested_model`,
`reviewer_resolved_model`, `reviewer_model_state`, `reviewer_model_request_method` and
`reviewer_model_request_evidence` (`:3157-3163`) — and what is missing is a **producer**: WP-16,
release-blocking for Product RC. **No implementation.** (§6.5, §9.2, ER-004.)

**REVISED — packaging: P2, and the reason P2 was rejected does not apply.** D3 chooses build-time
real-file generation. **사실** The prior ground for rejecting it — the release builder raising on
symlinks — is a real refusal, at `scripts/release_manifest.py:158-159`
(`if path.is_symlink(): raise PackageError`), but it forbids a **symlink**, not a generated **real
file**. D3 selects exactly the variant the refusal does not touch. The prior "P1 recommended" and the
§16 D3 decision are **WITHDRAWN**. (§9.3, ER-006.)

**REVISED — configuration-driven defaults have a schema gap, and that is the ER-007 finding.** **사실**
`DOCUMENT_KEYS = ("version", "profiles")` and `PROFILE_KEYS = ("defaults", "phases", "final_review")`
(`agent_profile.py:94-95`) contain **no `default_profile` key at any level**, and
`select_agent_profile(None)` returns `SELECTION_OMITTED` and reads **neither** source file (`:803-805`).
D4's required precedence — explicit named profile > project `default_profile` > user `default_profile`
> documented compatibility — has **no representation in the closed schema today**. **사실** What D4
*does* already have is whole-definition selection: the project-local definition wins **whole** and the
user-global one is "not consulted for fields the winner happens to omit" (`:789-795`, `:816-830`); and
the **separate** final-reviewer order `final_review.reviewer > explicit reviewer= > defaults.reviewer`
(`.orca/agent-profiles.example.yaml:22-31`) is exactly the one D4 requires stay separate. (§6.4,
ER-007.)

**REVISED — "the Decision Gate bug blocks nothing" is WITHDRAWN.** **사실** The closed ledger field set
is the union of 13 required (`decision_gate.py:142-156`), 6 mechanics (`:157-164`) and 21
contract-evidence (`:167-188`) fields, and `explicit_user_authority` is in **none** of them, while
`decision_policy.py:457-461,561-562,871-872,906-918` treats it as a record-level fact. **추론** The
mismatch does not weaken a gate — it makes a **policy-valid record unpublishable**, so the chain
`NEEDS_INPUT → gate → ledger → clarification → resume` cannot complete for any decision grounded in
explicit user authority without the schema or evidence bypass the request forbids. It is now **BUG-A,
a P0 safety prerequisite for product delivery**. It still blocks no ANALYSIS or DESIGN work. (§8.2,
ER-008.)

**REVISED in iteration 2 — three OS-47 items are CONFIRMED OUTSTANDING and RELEASE-BLOCKING, not one,
and two of them reverse an iteration-1 conclusion.** *(Review findings F-001 and F-003; reclassified
from direct implementation evidence, not from vocabulary declarations or an adjacent record family.)*
**사실 — 47-4**: a deterministic probe of the production function returns **`{'verdict': 'ready'}`**
for a genuinely valid ready quorum evaluated with `deadline_expired=True`, because the rewrite to
`deadline_expired` fires **only when** `verdict != "ready"` (`standalone_lifecycle.py:1069-1077`) and
the caller `await_ready` returns READY without re-checking the clock, writing its deadline journal row
on the non-ready branch alone (`standalone_runtime.py:3435-3451`) —
`evidence/10-47-4-deadline-probe.py`. **사실 — 47-2**: the artifact 47-2 names is
**`standalone/profile_migrations.ndjson`** (`launcher.py:1704-1710`), **not** the authority-upgrade log
iteration 1 cited, and its reader discards the valid prefix and returns the same reason code for a
crash-torn tail as for mid-file corruption (`:1713-1741`) — the very defect the sibling reader had
fixed in round-10 item 3 — `evidence/13-47-2-migration-ndjson-probe.py`. **사실 — 47-5** is unchanged
(`standalone_identity.py:233-235`). **추론 — and 47-8 moves to RELEASE-BLOCKING UNVERIFIED**: its
surface, producer and live path are now established, readiness acceptance from a preview is impossible
and the `may_stop` grant is unreachable, but refusal classification over a truncated preview is
untraced (`evidence/15-47-8-preview-surface-trace.md`). **SAFE DEFERRED now applies to 47-1 and 47-9
only.** (§8.2, `DEPENDENCY_MATRIX.md` §5, ER-008.)

**REVISED in iteration 2 — R1's structural root cause was overstated, and the narrowed one is
sharper.** *(Review finding F-004.)* **사실** The standard runtime caller **does** validate before
appending — `parse_gate_result` → `validate_gate_record` (the closed field set and the OS-28 policy),
then `mechanics_identity_defects`, all before the append at `orca_runtime_harness.py:7951` — and the
harness **does** stamp `verifies` (`:7931`), so iteration 1's *"no validate-before-publish path"*,
*"unvalidated by construction"* and its contradiction of the prior Coordinator's disclosure are all
**WITHDRAWN**, and its own U15 is **resolved**: a non-manual B2 publisher exists. **사실** What remains
is narrower and better located: `run_logging.py`'s CLI has **no decision-ledger publication
subcommand** at all (nine verbs, `decision` count 0), while `SKILL.md:3127-3128` explicitly routes a
CLI-driven Coordinator to the coordinator-audit verbs — so an LLM Coordinator outside the Python
harness has **no supported publication path** and must hand-compose, which is exactly what the prior
Coordinator did. The **misconduct** finding and the **terminal-by-construction** derivation are
unchanged. (§8.4, `PROVENANCE_VALIDATION.md` §4.1, `evidence/12-r1-publication-paths.md`.)

**RETAINED — the two R1 conclusions the four-layer trace does NOT disturb.** *(Rewritten in
iteration 3, review finding F-004: this paragraph previously restated the iteration-1 root cause —
"a caller-side composition defect, not a harness stamping defect" and "the absence of a
validate-before-publish path is a genuine structural gap" — which the paragraph above had already
withdrawn. Both claims are gone; what follows is only what survives the trace.)*
**사실 — the misconduct.** The withdrawn record
(`run_cbeaf0ab09ba/evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json`:
22 keys, no `verifies`, `sequence` 1) and the republished record
(`run_cbeaf0ab09ba/decision_ledger/000001/record.json`: 23 keys, `verifies: null`, `sequence` 1,
byte-identical `grounds`) show a published record moved out of `decision_ledger/` and the same
sequence republished, disclosed by the Coordinator itself at `ORCHESTRATOR_LOG.md:5`. No reading of
the append-only contract permits it.
**사실 — no append-only cure, and this never depended on which caller published.** `admit_head`
validates **every** record, not only the head (`decision_gate.py:986-988`), and then requires a gapless
`0..n-1` (`:989-994`, A4-iv); `read_decision_ledger` **surfaces** a malformed published record rather
than dropping it (`run_logging.py:2278-2293`). **추론** So a malformed published record makes every
later `admit_head` refuse **permanently**: a correction must be a new record, but A4 keeps
re-validating the old one, and removing it either leaves a gap or reopens its sequence. The run is
terminal by construction, and what the repository lacks for that state is a **defined escalation**.
**추론 — the two NARROW gaps, and no others.** (iii) no post-stamp `validate_ledger_record` after the
harness stamps its twelve fields (`orca_runtime_harness.py:7921-7951`) — a robustness gap with no
demonstrated failure at HEAD; and (iv) no supported decision-ledger publication verb for a CLI-driven
Coordinator. Both are **BUG-E**, alongside the misconduct. (§8.4,
`PROVENANCE_VALIDATION.md` §4.1, `evidence/12-r1-publication-paths.md`.)

**REUSED — the engine remains runtime-neutral and the reusable core is unchanged.** §3 and §4 carry
the prior inventory, closures, env-read measurements, mirror parity and reuse/adapt verdicts forward
as historical evidence at the same baseline, **not re-measured** in this run. Nothing in this revision
disturbs them.

**설계 제안 — recommendation on PLAN/DESIGN.** §14 recommends conditional entry. **Entry requires
separate user approval and this run does not enter it.**

---

## 2. Current Architecture

**REUSED — unchanged, prior §2.1-§2.5.** Two shipped Skills sharing one policy; only the orchestration
Skill ships code (55 Python files under `tools/`, a byte-identical mirror of `scripts/` plus
`tools/run_workflow.py`); three adapters behind one six-method `AgentExecutionPort` (`ports.py:16-24`);
`langgraph==0.2.76` the only third-party pin; `launcher.run_cli` the one composition root; exactly one
prompt renderer, `orca_runtime_harness.dispatch_context`, used by **both** runtimes.

**REVALIDATED at HEAD — the four facts this revision actually leans on.**

**사실 (§2.5)** `SKILL.md` is the Coordinator's instruction set and it **mandates** Orca: §2 requires
"real Orca orchestration state" and the reading of the Orca binary's version-matched orchestration
guide (`orca-worker-reviewer-orchestration/SKILL.md:45-58`), failing closed with
`STATUS: BLOCKED / REASON: ORCA_ORCHESTRATION_UNAVAILABLE` when they are absent (`:70-78`). Its §4
Runtime Parameters are `worker=`, `reviewer=`, `max-iterations=`, `phases=`, `profile=`, `risk=`
(`:116-124`) — **no `runtime=` axis** — with `DEFAULT_WORKER = claude-glm` and
`DEFAULT_REVIEWER = claude-gemma` (`:136-142`).

**사실 (REVALIDATED, D16)** `grep -c standalone` over `SKILL.md`, `README.md` and `INSTALL.md` is
**0 / 0 / 0**. **추론** The engine therefore still has two consumers with opposite properties: a
runtime-neutral CLI nobody is told to use, and an Orca-mandating prompt that is the only documented
way in. **추론 — under D1 this is the scope of WP-8/WP-9**: a *new* runtime-neutral document whose
default path is standalone, not a flag added to this one, which stays untouched as the compatibility
path.

**사실 (REVALIDATED)** `DEFAULT_WORKER` / `DEFAULT_REVIEWER` are exactly the **hard-coded pair in the
product surface** that D4 forbids in the new product. **추론** They are also *cross-command* and
therefore `independent`, which is why they never exposed the missing standalone gate.

**사실 (NEW at this baseline, REVISED into the architecture picture)** The architecture now also
contains the OS-14 **launch-lease foundation**: driver-local target refusal names and a closed set
(`orca_runtime_harness.py:1008-1013`), a lease whose endpoint path is derived so "two leases can never
collide" (`:1121`), a revocation stamp that is the launch's end and is **never re-exercised**
(`:1131-1138`), an explicit **"Never authority"** rule — "a durable lease whose channel this process
does not hold is" not verification authority (`:1141-1143`) — and round-scoped target disposal keyed
so that `release(handle)` is called for every handle prepared under that key, **exactly** once
(`:1256-1300`). **추론** This is the repository's own answer to "bind an execution fact durably without
letting a durable record become authority", and §5.5 treats it as the substrate for WP-5 rather than
as an unadopted candidate.

---

## 3. Orca Dependency Inventory

**REUSED in full — not re-measured in this run.** The 53-row inventory with `path:line`, symbol, the
mechanical "executes `orca` / needs an Orca Run?" test, class, removal-need and reusability is
`artifacts/runs/run_cbeaf0ab09ba/evidence/32-dependency-inventory-v3.md` (sha256 `f22d7c05…274f033`),
with the prior §3.0 five-class rule, the §3.1 classified-row totals (class 1 = **9 rows**, 2 = 7,
3 = 10, 4 = 19, 5 = 6, and 11 uncounted `—` rows), the §3.1a deduplication to **five distinct
mechanisms** M1–M5, the three computed import closures (**55 / 14 / 54** modules), the **14 `ORCA_*`
fixed-key reads of 9 names** with the measuring tool's residual blind spots enumerated, the
byte-identical mirror, and `standalone_env.py` as a mechanically enforced **anti-dependency**.

**사실 — this is historical evidence at the same baseline, not a measurement of this run.** No closure
tool, env-read tool or inventory sweep was executed in this iteration
(`evidence/00-commands-run.md` §E). Nothing in this revision depends on re-running them: the
conclusions it uses are the *class-1 mechanism set* and the *neutrality of the engine*, both of which
are structural statements the revision re-derives from direct source reads where it needs them.

**REUSED — the conclusions that survive and matter here.**

* **추론** The class-1 surface is **9 classified rows ⇔ 5 mechanisms**: M1 the Coordinator prompt's
  Orca mandate (a *contract*, not code), M2 `harness._exec_orca`, M3 `run_logging._run_orca_json`,
  M4 `turn_boundary._default_runner` (**inside the engine package**), M5 the `ORCA_TERMINAL_HANDLE`
  coupling. Rows 7, 9, 12-capture and 33a are **facets**, never additional mechanisms.
* **추론** **None** of the five is in `graph.py`, `routing.py`, `state.py`, `executor.py`, `ports.py`,
  `contracts.py` or any `standalone_*` module.
* **추론** Packaging and validator couplings are **class 4** — name-bound; the work they imply is
  *packaging*, not *Orca removal*. **REVISED only in character by D3**: under P2 that work becomes
  *generation* rather than *renaming a third mirror*, and §9.3 says so.

**REVALIDATED spot checks this run did make**, because later sections cite them: `SKILL_NAMES` is a
literal 2-tuple (`release_manifest.py:11-15`); `SKILL_DIRS` is the same 2-tuple
(`validate_skills.py:35-39`); the `standalone` counts are 0/0/0 (D16); and `grep -rln 'OS-46|OS-47'`
over tracked `*.md`/`*.py`/`*.yml` excluding `artifacts/` still returns **zero** hits (D17).

---

## 4. Reuse / Adapt / Extract / Replace / Retain Matrix

**REUSED — the prior §4 matrix stands, verdict for verdict.** 설계 제안; "Extract" means *move to a
runtime-neutral home without forking*, and duplicating any of these would create the second policy
engine the request forbids. The matrix's own two conclusions are reused: exactly **one** engine module
changes semantically (`StandaloneRuntime`); `dispatch_context` is **moved**, not forked; the
categorical independence rule is **called** from a second door, not copied; and the `ports.py`
SHA-256 digest locks need **no** change because the seam is below the port.

**REVISED — four rows, and nothing else.**

| row | prior verdict | revision | why |
|---|---|---|---|
| `release_manifest` / `build_release` / `verify_package` | **ADAPT** (`SKILL_NAMES` → a set) | **ADAPT + GENERATE** | D3/P2: `SKILL_NAMES` becomes data **and** a build-time real-file generation step with a source→package digest map is added. The symlink refusal (`release_manifest.py:158-159`) constrains the mechanism, not the goal. (§9.3) |
| `StandaloneProfile` + loader | REUSE, extended additively by one OS-52-owned field | **REUSE, extended additively — by a model field *and* an effort field** | ER-003/D4: the launch contract must carry effort too, and `reasoning_effort` appears nowhere in `scripts/` today. Still OS-52-owned; still additive through the loader's closed key set. |
| Launch authority / profile archive / migration | **ADAPT** (N role profiles need N bindings or a composition digest) | **ADAPT, reusing the OS-14 lease/durable-cell mechanisms** | §5.5: the lease, its revocation semantics, `routing_binding()` and `driver_type_id` are in-tree at this baseline; WP-5 extends them rather than inventing a parallel binding. |
| Agent profile — the routing schema | REUSE as the catalog substrate ("no effort axis and no alias resolution") | **REUSE as the catalog substrate — and the *document* schema must gain a default-profile key** | ER-007: `DOCUMENT_KEYS`/`PROFILE_KEYS` (`:94-95`) cannot express "which profile is the default". A closed-schema extension, OS-52-owned. |

**REUSED unchanged:** OS-40 graph/routing/state/executor/contracts/graph_spec (REUSE unchanged);
`AgentExecutionPort` + the five sibling ports (REUSE unchanged, digest locks valid);
`StandaloneAdapter` (REUSE, one call site adapted); `StandaloneRuntime` (**ADAPT** — the one real
engine change); the nine PTY/capture/lifecycle/identity/journal/preflight/driver modules (REUSE
unchanged); `standalone_env` (**RETAIN verbatim**); the prompt composer (ADAPT + fix three defects);
`dispatch_context` (**EXTRACT**); `task_context` / `workflow_contract` / `artifact_identity` (REUSE
unchanged); decision contract/gate/policy/skill_policy (REUSE; one constant parameterised); quality
profile (REUSE; config dir renamed with a compatibility read); **the categorical independence rule**
(REUSE unchanged, and **INVOKE from the new door** — two call sites, no change to the rule);
`OrcaAdapter` + `OrcaRuntimeHarness` (**RETAIN as the compatibility path**); `validate_skills.py` and
`validate_workflow_graph_docs.py` (ADAPT); `ci_lane.py` + `ci.yml` (REUSE, extended);
orchestration `SKILL.md` (**REPLACE for the new product, RETAIN as-is for compat**); loop `SKILL.md`
(RETAIN); `os37_r10_*` (**RETAIN as historical evidence**, never cited as entrypoint E2E);
`fake_adapter` (REUSE).

**추론 — consistency with §3 is preserved.** Every ADAPT above that concerns packaging or a validator
acts on a **class-4 name coupling**; the only verdicts that remove a class-1 mechanism from the new
product's path remain `dispatch_context`'s EXTRACT and the §9.2 decision that the new Skill's turn
boundary and run logging must not reach M3 / M4.

---

## 5. Standalone Multi-Agent Routing Gap

### 5.1 The fact — REUSED, REVALIDATED

**사실** `StandaloneRuntime.__init__` takes exactly one `profile: StandaloneProfile`
(`standalone_runtime.py:250-267`, the session constructor; the runtime's own
`__init__`/`session_for`/`adopt_session` at `:4081-4143` pass `profile=self.profile`
unconditionally — REUSED from the prior §5.1, which read the same code). `build_standalone_runtime`
and `build_standalone_adapter` each take one `profile_spec`; `run_cli` reads one
`--standalone-profile`. **추론** One **driver/profile per run**: a Worker and a Phase Reviewer in the
same standalone run cannot be different binaries.

**REUSED — what it does NOT prove.** It does **not** establish "one model". `StandaloneProfile` cannot
express a model at all (the `model_selector` field was removed in OS-49 review M4 and its absence is
test-locked), so the model a standalone dispatch runs on is **unknown and unverified** — it comes from
the CLI's own mutable configuration, exactly as `INSTALL.md:31-35` says. The prior withdrawal of
"one run = one driver = one model" stands.

### 5.2 REVISED — the six layers, and why a resolver alone is not sufficient

**추론 — the prior analysis collapsed six different things into one seam.** ER-002 requires they be
distinguished; this is the revision's core structural change in §5.

| # | layer | what it is | bound by, today |
|---|---|---|---|
| L1 | **immutable run routing snapshot** | the role→(driver, profile, model, effort) mapping fixed at run open and never re-derived | **nothing on the standalone path.** On the Orca path, `orca_run_routing` materialises a `RunRouting` (`launcher.py:2998-3000`) and `harness.routing_binding()` (`orca_runtime_harness.py:3704`) writes the cell. 사실 |
| L2 | **effective phase/role resolution** | which entry L1 yields for *this* phase and role | `materialize_run_routing` + the profile's resolution order, Orca path only. 사실 |
| L3 | **per-dispatch / per-attempt binding** | the durable record that *this* dispatch ran under *that* resolution | the launch-authority record binds **one** `profile_digest` and one `prompt_composition_digest` per `(run_id, thread_id)`, create-once and exact-match; the OS-14 lease binds a launch's target and revokes it at the launch's end. 사실 |
| L4 | **actual session / process identity** | which process, on which tty, in which incarnation | `standalone_identity.OwnershipRecord` + `fence()` = `session_id:process_incarnation`. 사실, and the strongest layer. |
| L5 | **requested configuration** | what argv/flags were composed and what the user asked for | `standalone_drivers.*.argv`, `profile.required_flags`. 사실 |
| L6 | **observed identity + effort** | what the CLI reported, and what was *applied* | `standalone_drivers.py:345-365` validates `message.model`'s shape, rejects placeholders and requires a positive API-round-trip marker. **No effort axis exists anywhere** (`reasoning_effort` count in `scripts/` = 0). 사실 |

**추론 — the consequence.** The prior proposal supplies **L2** and part of **L3**. L1 does not exist
standalone; L5 and L6 are not reconciled with each other anywhere; and the request's warning not to
"conflate launch expectations with observations" is precisely the L5/L6 boundary. **A resolver alone
is therefore not sufficient, and the prior analysis's claim that the seam is "the minimal change" is
REVISED**: minimal for L2, insufficient for the ER-002 obligation.

### 5.3 REVISED — the fourteen call paths

**사실/추론 per path.** The prior table was headed "the thirteen call paths" over 14 rows; this states
**14** consistently, and adds the paths ER-002 names that the prior table folded or omitted.

| # | call path | role visible? | role-aware today? | what it needs beyond L2 |
|---|---|---|---|---|
| 1 | initial launch | yes | **no** — one `--standalone-profile` | L1: N profile sources + the snapshot |
| 2 | `session_for()` | **yes** — `intent["role"]`, `intent["round_kind"]` | **no** | the resolver (L2). 사실: `StandaloneAdapter.start` already forwards the whole intent, and `ActionIntent` already carries `role` + `round_kind` |
| 3 | **preflight** | yes, per session | per-profile already | a per-profile preflight cache keyed by **profile digest**, not per run |
| 4 | Worker | yes | no | nothing beyond #2 |
| 5 | Phase Reviewer | yes | no | nothing beyond #2 |
| 6 | **correction** (`round_kind="CORRECTION"`) | yes | no | must resolve to the **recorded** Worker resolution, never a current default |
| 7 | **downstream revalidation** (`round_kind="REVALIDATION"`) | yes | no | the **recorded** reviewer resolution; a HIGH-risk revalidation must not silently re-resolve |
| 8 | **validation repair** (`repair_attempt>=1`) | yes | no | the **same** resolution as the attempt it repairs. 사실-grounded: `executor.py:133-139`'s `PREPARE_REPAIR` re-dispatches "The SAME role, the SAME phase and the SAME round", so a **role-keyed** resolver satisfies it by construction |
| 9 | **fresh Final Reviewer** | yes | no | **its own** resolution, evaluated **separately** from phase selection — D4 keeps the final-reviewer precedence distinct |
| 10 | **session adoption** (`adopt_session`) | yes | no | the **recorded** resolution of that intent |
| 11 | **resume** | run-level only | **no** — one digest | per-role digests, or one composition digest over the role→profile map; legacy v1/single-profile records keep resuming untouched |
| 12 | **watchdog recovery** | run-level only | **no** | same as #11 |
| 13 | **profile migration** | thread-level | **no** | per-role migration, or **refuse** per-role migration in v1 — never a forced historical migration |
| 14 | **journal / immutable authority binding** | run + thread | **no** | L3: the routing digest in the authority record, plus the journal's own per-dispatch resolution provenance |

**추론 — the two that most constrain the design.** Paths 6/7/8/10/12 must all resolve the **recorded
historical** resolution and the **recorded dispatch authority**, never a mutable default — otherwise a
correction can run on a different model than the attempt it corrects. Path 9 must be evaluated
separately, because folding the fresh FAR into generic phase selection would violate D4's separate
final-reviewer precedence.

### 5.4 REUSED — the minimal seam, and what it is not

**설계 제안 (REUSED).** Replace `StandaloneRuntime`'s single `profile` with an injected resolver
`resolve(intent) -> StandaloneProfile`, defaulting to "always return the single profile" so every
existing single-profile run stays byte-identical; `session_for` and `adopt_session` call it instead of
reading `self.profile`.

**추론 (REUSED).** It is minimal because no new data has to flow (`StandaloneAdapter.start` already
hands `session_for` the whole intent), no policy module reads a driver axis
(`test_os37_driver_isolation.py` proves that mechanically), and the `ports.py` digest lock is
untouched. **설계 제안 (REUSED, now underlined)** "one profile → many profiles" is explicitly **not**
the deliverable; without §5.5 a role-aware run would lose its create-once authority binding and its
recovery determinism, which is strictly worse than today.

### 5.5 REVISED — preservation, reusing what is already in the tree

**사실 (the constraint, REUSED).** `profile_digest` is `sha256(canonical profile JSON)[:16]`; the
archive is `standalone/profiles/<digest>.json`; the authority record binds **one** `profile_digest` so
that "a recovery rebuilds the runtime from `profiles/<digest>.json` — the thread's OWN profile — and
never from the mutable, run-global `profile.json`"; and `check_standalone_authority` refuses a
mismatch *before any claim*.

**설계 제안 A (REUSED) — the role→profile map becomes the bound artifact.** Archive each role's profile
content-addressed exactly as today, and add **one** `routing_digest` over the canonical
`{role_key: profile_digest}` mapping to the authority record. Create-once and exact-match are
preserved (any changed role profile changes the digest and is refused); content-addressed recovery is
preserved; migration migrates the **map**. Cost: an authority-schema version bump, with the
one-`profile_digest` shape kept as the **compatibility case** — the existing
`_is_legacy_omitted_thread_authority` pattern and the `read_authority_upgrades` reconciliation show the
repository already has a durable, idempotent record-upgrade mechanism. **설계 제안 B (REUSED,
rejected)** per-role authority files: it multiplies the create-once surface and makes "is this run
bound?" a composite question, reopening the first-writer race the current design closed.

**REVISED — three additions ER-002 requires, each reusing an in-tree mechanism.**

1. **사실 → 설계 제안: bind the driver's durable class, not only its profile.**
   `agent_profile.driver_type_id` (`:1422-1450`) already yields a stable, non-secret, cross-process
   type identifier accepted **only if it round-trips** — rejecting a runtime-built class, a `<locals>`
   qualname, and a `__main__`-resolved class in a successor — and it is explicitly "a REFUSAL, never a
   fallback". `orca_run_routing` already derives it on the Orca door at `launcher.py:3030`, "before a
   harness, Run, Task, Dispatch or terminal exists". **추론** The standalone door must derive it on the
   same terms, or the routing digest binds a string a different capable class could reproduce.
2. **사실 → 설계 제안: the lease is the model for a per-launch target binding that is *not* authority.**
   `orca_runtime_harness.py:1141-1143` states the rule outright — a durable lease read back from a
   record "proves that a launch was" made and is **not** verification authority — and `:1131-1138`
   makes revocation the launch's end, never re-exercised, with a superseding create minting a **new**
   token and revoking the old. **추론** That is exactly the property L3 needs and exactly the trap
   ER-003 warns about (never treat a recorded capability declaration as pre-delivery verification).
   WP-5 should extend this, not re-derive it.
3. **설계 제안: the journal records resolution provenance per dispatch**, separating L5 (requested
   argv/configuration), L6a (CLI-reported identity) and L6b (applied model+effort with independent
   evidence) — so a recovered or adopted dispatch can be checked for **staleness** rather than trusted.

**미검증 (U3, REUSED).** Whether `read_authority_upgrades` /
`_reconcile_authority_upgrades_locked` (`launcher.py:921-1187`) generalise as-is to a
`profile_digest → routing_digest` upgrade, or need their own mechanism, is **not established**;
reading the upgrade-id derivation against a two-profile case was not attempted here.

---

## 6. Prompt / Policy / Artifact Consistency Analysis

### 6.1 REUSED — where standalone prompt composition depends on the Orca harness

**사실 (REUSED)** `build_standalone_prompt_composer` calls `_import_orca_runtime()` and then
`harness.dispatch_context(...)` (`launcher.py:2238`, REVALIDATED); `_skill_md_path()` returns
`harness.SKILL_MD_PATH`, resolved through `decision_contract.candidate_skill_paths()` whose
repository-layout fallback names the **existing** Skill and whose override env is `ORCA_SKILL_DIR`.
**추론 (REUSED)** The dependency is **name-bound, not runtime-bound**, and is removed by
parameterising one constant — the installed-layout candidate already resolves `<skill root>/SKILL.md`.

### 6.2 REUSED — sharing the five contract blocks without duplication

**사실 (REUSED)** All five blocks come from one function, `dispatch_context`, over
`build_task_boundary`, `build_reviewer_context`, `build_quality_gate_context`, `build_risk_context`,
`build_agent_routing_context` and `decision_contract.contract_projection(resolve_policy())` +
`render_worker_contract`; its own docstring states why both roles must come from **one** resolution.
**설계 제안 (REUSED)** **O1 — extract to a runtime-neutral module — remains recommended**; O2 (keep the
deferred import) would make the new Skill ship a module named `orca_runtime_harness`, and O3 (fork)
creates the two drifting prompt contracts the docstring exists to prevent.

### 6.3 REVISED — the seven consistency questions

**(1)–(5): REUSED, REVALIDATED, unchanged.** **사실** The prompt names `WORKER.md` / `REVIEW.md` "in
the working directory" (`launcher.py:2259,2268,2278`, REVALIDATED) while the **same prompt's**
artifact contract names `artifacts/runs/<run_id>/<PHASE>.md` and `REVIEW_<PHASE>.md`
(`task_context.py:297-336` → `artifact_identity.py:127-160`), and **nothing in production reads either
file** — two artifact contracts in one prompt (MUST-2). **사실** The Final Reviewer receives the
ordinary Phase Reviewer's context block, because `dispatch_context` computes
`is_reviewer = role.endswith("reviewer")` and the composer's `else` branch renders one instruction for
both (MUST-5). **사실** The composer never passes `findings=`, `resolutions=` or `evidence=`
(`launcher.py:2238-2245`, REVALIDATED), so a standalone **content correction** receives no structured
reviewer findings, no `approved_baseline` and no previous-finding resolutions — while a **validation
repair** does carry its structured defect through `render_repair_instruction` (MUST-3). **사실**
`drill_down` is hard-coded to `(str(PROJECT_ROOT),)` (`orca_runtime_harness.py:1822`, REVALIDATED —
the prior citation said `:1821`) while `--project-root` reaches only the quality-profile resolution
(MUST-4). All four are **BUG-C**.

**(6) REVISED — SOUND → PARTIALLY SOUND, and NARROWED in iteration 2.** This is the §6.3 change
ER-002 asks for. *(Review finding **F-002**: iteration 1 grouped the record's own stored fields with
the genuinely unbound inputs and so overstated the gap. The three categories below are established by
direct probe — `evidence/11-composition-record-probe.py` and its `.out.json`.)*

**사실 — (a) STORED SCALAR AND MAPPING INPUTS: fully bound.** `prompt_composition_record`
(`launcher.py:1552-1577`) places `objective`, `requested_phases`, `risk`, the **absolute, resolved**
`project_root` and the **complete `role_instructions` mapping — text included** — into the record.
`prompt_composition_payload` (`:1580-1582`) is its canonical serialisation and
`prompt_composition_digest` (`:1585-1592`) hashes **that whole serialisation**;
`persist_standalone_prompt_composition` (`:1607-1635`) archives it write-once by digest and revalidates
an existing archive through the production loader; `load_standalone_prompt_composition` with a digest
reads the archive and **verifies it against the bound digest**, refusing a missing, unreadable or
mismatching archive by the typed name `STANDALONE_PROMPT_COMPOSITION_MISSING` (`:1660-1684`); and
`composer_from_composition` (`:1688-1702`) rebuilds the renderer **from those same stored values**.
The probe confirms each step on the production functions: the role-instruction text is inside the
digested payload; the digest changes when the role text, the risk or the phases change; an archive
round-trip returns the role text unchanged; and a **tampered archive is refused by name**.
**추론 — therefore the executive summary's and §6.3's iteration-1 claim that risk, phases and
role-instruction text are not pinned is WITHDRAWN. They are pinned**, by storage, digest, archive,
verification and reconstruction alike.

**사실 — (b) EXTERNAL DOCUMENT AND CODE CONTENT: only a PATH is bound.** `project_root` is a stored
scalar (category a), but the **quality-profile document** under it is not: `build_standalone_prompt_composer`
calls `quality.resolve_quality_profile(root)` (`launcher.py:2221-2223`) on **every** composer build —
including the recovery rebuild at `:1688-1702` — and the record carries **no digest, copy or archive of
that document's bytes** (the probe finds no `quality`/`policy`/`contract`/`skill` field among the
record's seven keys). Likewise the **decision policy and the Task/Review contracts** are resolved at
runtime, not bound: `SKILL_MD_PATH = resolve_skill_md()` and
`REVIEWER_VERDICT_CONTRACT = load_workflow_output_contract(SKILL_MD_PATH)` execute at
`orca_runtime_harness.py:169-170`, i.e. **at module import**, and `resolve_policy()` is called per
render inside `dispatch_context`.

**사실 — (c) RESOLVED PROJECTIONS: recomputed at every render, stored nowhere.** `render()`
(`launcher.py:2231-2245`) recomputes the five contract blocks through `dispatch_context` —
task boundary, reviewer context, quality gate, risk, agent routing — plus
`decision_contract.contract_projection(resolve_policy())` and `render_worker_contract`, on every
dispatch. No projection is stored or digested.

**추론 — the gap, stated as narrowly as the evidence now allows: it is exactly (b), and (c) only
insofar as it derives from (b).** A **valid** quality-profile document whose **content** changed under
an unchanged `project_root` between launch and recovery is **re-read and applied**, with no refusal by
name — and the same holds for the SKILL.md-resolved policy and contracts. **사실 — and one real
protection inside (b) must be credited:** an **invalid** profile is refused pre-dispatch with
`INVALID_QUALITY_PROFILE` before any process exists (`launcher.py:2224-2229`). So the gap is
"a changed-but-valid external document is applied silently", not "policy inputs are unbound".

**설계 제안 — closing it.** Digest the **(b)** inputs into the composition record and refuse a mismatch
**by name** on recovery, exactly as the composition digest already does for **(a)**. This separates
**existing protection** — the stored-field binding, the content-addressed archive, the
digest verification, `refuse_foreign_composition` / `standalone_recovery_composition`, and the
invalid-profile refusal — from the **required change**, which touches only (b). Named in WP-5.
**미검증** Whether every (b) input is cheaply digestible at composition time, and what the correct
refusal is for a *legitimately* edited profile, is not established here (watch item W-3).

**(7) REVISED and sharpened — see §6.5.**

### 6.4 NEW — configuration-driven default routing, assessed (ER-007)

**사실 — the current source precedence, read at HEAD.**

| axis | current behaviour | citation |
|---|---|---|
| profile **source** | project-local `.orca/agent-profiles.yaml` **then** user-global `~/.orca/agent-profiles.yaml`; `select_agent_profile` walks them one at a time and **stops at the first source containing the name** | `agent_profile.py:816-830` |
| cross-source merging | **none, by design.** "First source wins, and it wins WHOLE … not consulted for fields the winner happens to omit" | `:789-795` |
| phase worker | explicit `worker=` > `phases.<phase>.worker` > `defaults.worker` | `.orca/agent-profiles.example.yaml:24-25` |
| phase reviewer | explicit `reviewer=` > `phases.<phase>.reviewer` > `defaults.reviewer` | `:25-26` |
| **final reviewer** | **`final_review.reviewer` > explicit `reviewer=` > `defaults.reviewer`** — a *different* order, "on purpose" | `:22-27` |
| omitted `profile=` | `SELECTION_OMITTED` — the legacy path, which reads **neither** source file | `agent_profile.py:803-805` |
| legacy routing | `validate_effective_identity` returns early for a legacy routing | `:1550-1551` |
| document schema | `DOCUMENT_KEYS = ("version","profiles")`; `PROFILE_KEYS = ("defaults","phases","final_review")`; closed, with `version in SUPPORTED_SCHEMA_VERSIONS` enforced and an unknown version refused | `:94-95`, `:712-718` |

**추론 — what D4 already has.** Whole-definition selection, the closed schema, source precedence, the
separate final-reviewer order and refusal on an unknown version/profile are **already implemented and
already match D4's requirements**. Only omitted roles resolve from defaults, which is also what D4
requires.

**사실 — what D4 does not have: the `default_profile` key.** There is **no `default_profile` at any
level** of the closed schema, and omitting `profile=` does not consult a configuration file at all.
D4's required precedence *explicit named profile > project `default_profile` > user `default_profile` >
documented compatibility behaviour* therefore has **no representation in source today**. **추론** This
is the ER-007 finding: a **closed-schema extension** — a new document-level key, resolved under the
existing source precedence, selected whole, with collision detection and explicit refusal on
missing/invalid/unknown — is the work, and it is **OS-52-owned schema** consumed by **OS-53**
(WP-14 → WP-9).

**추론 — two constraints that follow.** (i) The new entrypoint must **fail explicitly** on a
missing/invalid default: no silent model, provider or effort fallback, and the legacy
profile-omitted behaviour (`:1550-1551`) must stay confined to the **explicitly supported legacy
path** — it is not a fallback for the new entrypoint. (ii) **Defaults get the same admission and
verification as explicit requests**: a configured pair is a *materialized* pair, so Gate A's stage 1
and the stage-2 barrier apply unchanged. **설계 제안** A valid configurable installation default is a
design goal; **no hard-coded engine pair**, which `DEFAULT_WORKER`/`DEFAULT_REVIEWER`
(`SKILL.md:136-142`) currently are in the product surface. **미검증** The exact schema version, the
config paths and the default models remain future design — D4 reserves all three.

### 6.5 REVISED — audit and final-review provenance without an Orca command (ER-004)

**사실 (REUSED)** `audit.py`, `audit_wrapper.py`, `standalone_journal.py`, `artifact_identity.py`,
`checkpoint_store.py`, `durable_store.py` and `runtime_state.py` are plain-filesystem, stdlib-only and
carry no Orca symbol; AC-37-12 is met by a stranger-process re-read.

**사실 (REVALIDATED, and the mechanism is exactly as the prior run described it)**
`write_final_review_audit_record` (`run_logging.py:3145-3205`) is itself Orca-free; its Orca contact is
a **flag-gated capture**. With `capture=True` it reaches `capture_stored_task_spec` (`:1574`) and the
delivery-evidence capture, which execute the `orca` CLI; with `capture=False` it records
`CAPTURE_DISABLED_ERROR` (`:1103`) instead (`:3196-3201`). The only CLI path is `--no-capture`
(`:3889` → `:4040`).

**사실 — the sharpening the prior U4 missed.** `_capture_repository_state()` (`:1619-1637`), which
returns `{head_commit, branch, dirty}`, is **also** `capture`-gated (`:3244`). So a standalone
(`--no-capture`) audit record carries **no reviewed baseline, branch or commit digest** — a binding
ER-004 names explicitly alongside the Task Spec and the delivery evidence.

**추론 — therefore `capture=False` is not provenance.** It is a *writable record with its provenance
fields filled by an error string*. Equating it with evidence would equate "we chose not to look" with
"there was nothing to find.

**설계 제안 — WP-16, a release-blocking standalone audit/evidence producer**, reusing the existing
schema and binding, per ER-004: run / task / dispatch; the **actual delivered** Task Spec or prompt;
the **retained redacted input and its verifiable relationship to the original payload**; the delivery
digest/evidence; the **fresh independent reviewer session**; execution ownership; model/effort evidence
where applicable; the reviewed artifact, **baseline and commit digest**; the verdict; the settlement;
and the relevant ledger binding. **사실** The model-provenance fields already exist in the signature
(`:3157-3163`), so the **schema is reusable and the producer is what is absent**. **추론** Redaction
and integrity must hold **simultaneously** — a redacted copy must still link verifiably to the
original — and **Orca receipts are not standalone evidence**. **No implementation in this run.**

**사실 (REUSED caveat)** The Skill's `## Final Result` template still requires an
`## Orca Orchestration State` section (`SKILL.md:2264`, REVALIDATED) — a *reporting-layer*, not an
*execution-layer*, Orca dependency, which the new Skill's document replaces.

---

## 7. Model Verification Feasibility

### 7.1 REUSED — the four layers, kept apart

**사실 (REUSED)** Four different things: (1) **launch arguments** composed; (2) **CLI-reported
identity**; (3) the **actually applied** model; (4) **server-independent evidence**. **사실 (REUSED)**
`agent_profile.py:119-122` names the evidence vocabulary — closed, ordered, six members, `verified` the
only admissible evidence of model identity, and "an unverified model never proves Worker/Reviewer
independence". **REVISED only in that the request adds a fifth axis**: **effort**, which rides on
layers 1/3/4 and is **never** an identity axis.

### 7.2 REUSED — what exists where

**사실 (REUSED)** On the **Orca** path: Gate A at profile validation, Gate B before both delivery acts,
the pre-pass `verify_model_identity`, pair admission, the reuse gate's model conditions and ledger
model provenance. On the **standalone** path: **nothing** — no `MODEL_SELECTION_*`, no evidence state,
no pair admission; `StandaloneProfile` cannot express a model; the whole `model_selection_*` vocabulary
exists in **no `standalone_*` module**.

**사실 — REVALIDATED and extended.** `reasoning_effort` appears **nowhere** in `scripts/`, and the
count of `effort` in `agent_profile.py` is **0**. So the effort axis is absent on **both** paths, not
only standalone — which is OS-52's WP-15, not an OS-53 gap.

### 7.3 REUSED unchanged — the categorical rule and its two evaluation stages

**This subsection's every clause was re-read at HEAD and holds. It is REUSED verbatim in substance and
is not restated at the prior §7.3a/§7.3b length; what follows is the operative summary with the
revalidated citations.**

**사실** The rule is **categorical, on both runtimes, at every schema version including v1**
(`agent_profile.py:1200-1204`), and it is **not the first check**.
`validate_effective_identity` (`:1530-1609`) does two things in a fixed order: **first** the
**capability precondition** (`:1553-1564`) — if any required entry declares a model and
`MODEL_SELECTION_VERIFIED_CAPABILITY` is **not** in `model_capabilities`, it raises
`AGENT_MODEL_NOT_SUPPORTED` and the admission rule is **never reached**; **only then** (`:1566+`) does
it call `effective_identity_admission`. `model_capabilities` defaults to **empty** and "both real
production doors … pass nothing" (`:1541-1547`). The capability is granted **iff** `select_and_verify`
is callable on the driver (`:1345-1369`), and **no production driver supplies it** — `SKILL.md:712-717`
states the same in the Skill's own words, and calls it "설계된 fail-closed 동작", not an omission.
A legacy routing returns early (`:1550-1551`).

**사실** Past the precondition, `effective_identity_admission` (`:1222-1313`) is **pure** over
`(command, model, model_evidence_state)` and has exactly three answers: Row 1, two different commands
⇒ `independent` (`:1276-1277`); Row 9, an `unverifiable` placement ⇒ `refused` /
`AGENT_MODEL_NOT_SUPPORTED` (`:1279-1281`); Rows 4/8, either side with **no** model ⇒ `refused` /
`WORKER_REVIEWER_MUST_DIFFER` (`:1283-1289`); Rows 2/3, both `verified` ⇒ `independent` if the
resolved models differ, `refused` if equal (`:1291-1299`); Rows 3'/7, both `requested` ⇒
**`pending_model_verification`** if the declared models differ, `refused` if equal (`:1300-1309`);
everything else — failed, `mismatch`, `stale`, partial ⇒ `refused` (`:1311-1313`).
`ADMISSION_PENDING_VERIFICATION` is "**NOT a pass** … an OBLIGATION that something able to observe
resolved models must discharge, on RESOLVED values, **BEFORE the first delivery of either role**"
(`:1242-1246`).

**추론 — timing belongs to the evaluation STAGE, not to the state name.** The same name comes out at
two lifecycle points (`independent` at `:1276-1277` **and** `:1291-1298`; `refused` in four places
across both), so only the pair **(stage, state)** fixes when a decision was taken and what its failure
guarantees.

* **Stage 1 — declaration evaluation**, before any Run, Task, Dispatch, session or agent process
  exists, performed by calling `validate_effective_identity` **whole**, never
  `effective_identity_admission` alone. **On a stage-1 refusal nothing is created**;
  `agent_profile.py:1240-1241`'s "whenever the declaration alone settles it" is what scopes that
  guarantee to this stage.
* **Stage 2 — pre-delivery re-evaluation**, reached **only** by a pair that left stage 1 as `pending`
  — hence, by the precondition, **only a capable placement**. `SKILL.md:739-756` fixes the order:
  *create/attach BOTH sessions → request + positively verify (worker) → request + positively verify
  (reviewer) == pair admission → deliver the first task*, and states that a role-level barrier cannot
  substitute because "Worker dispatch는 Reviewer session이 존재하기 전에 일어나므로, Worker 쪽
  barrier에는 비교할 counterpart가 없다". A delivery attempted without the counterpart's verified
  record is refused `model_selection_pair_unadmitted`, at which point "`worker-start`/`dispatch`/
  `terminal send`는 하나도 실행되지 않는다". The guarantee is **no task delivery** — **not** that no
  process existed, and nothing here claims it is. A path that cannot hold both sessions open **refuses
  the route** rather than degrading it (`:753-755`).

**사실** Applying the rule to today's standalone path yields **`refused`**, not "undeclarable": one
profile per run puts both roles on the same command, and the profile cannot carry a model, so
`declaration_evidence_state("")` is `none` (`:1340-1343`) and `:1283-1289` returns
`WORKER_REVIEWER_MUST_DIFFER`. **추론** With no invocation site on the standalone door, that refusal
never happens — **BUG-B**, a missing gate in the shipped engine.

**사실** The invariant is satisfiable cheaply, and D1's own interface does it: Row 1 settles
independence on the **command** alone, `DRIVER_KINDS = ("claude","codex")` supports both, and
`INSTALL.md:22-30`'s model-pinned wrappers (`claude-opus`, `codex-sol`) are distinct commands too.
**추론 — but under D2 that is Internal A, not a release.** Cross-command routing proves independence;
it proves nothing about the model token the user typed.

### 7.4 REVISED — verification applies to ALL materialized selections

**추론 — the prior WP-13's "same-command two-model pairs only" is the scope error ER-003 names.** The
categorical rule and the model-verification obligation answer **different questions**. A cross-command
pair is `independent` without any model evidence — so the *independence* question is closed — but the
*"did this dispatch run the model and effort that was requested?"* question is **wide open** on exactly
the same run. D2 makes the second question part of delivery.

**설계 제안 — the revised obligation, as WP-13 + WP-15.**

| selection | independence settled by | model/effort verification still required? |
|---|---|---|
| cross-command, no model declared (Internal A) | Row 1, stage 1 | **no** — nothing was requested, and `INSTALL.md:31-35` says the CLI's own configuration decides. The product must **say** so, not imply a guarantee. |
| cross-command **with** a declared model/effort (Internal B) | Row 1, stage 1 | **yes** — independence is settled, the *selection* is not. This is the case the prior WP-13 omitted. |
| same-command, distinct declared models | stage 1 `pending` → stage 2 | **yes**, and it is the pair-admission precondition |
| same-command, equal or absent models | stage 1 `refused` | n/a — nothing is created |
| phase roles **and** the final reviewer | per role | **yes, per role** — the final reviewer is a materialized selection with its own precedence |
| **reused** or **recovered** sessions | the recorded resolution | **yes** — evidence must be bound to the **actual execution target** and checked for staleness; a prior dispatch's verified record is not this dispatch's |
| configured **defaults** | same rule as explicit | **yes** — a configured pair is a materialized pair (§6.4) |

**설계 제안 — the mechanics.** Stage 1 = `validate_effective_identity` **whole**, capability
precondition included (WP-4a). Stage 2 = the capable pending pairs only (WP-4b). A **fail-closed
delivery barrier** refuses rather than degrades. The four layers of §7.1 are recorded **separately**
per dispatch — requested launch arguments, CLI-reported identity, applied model+effort, independent
evidence — and **never collapsed**: an LLM's self-description, an alias string, a process name, a
capability declaration alone, or verification-before-settlement is **never** pre-delivery verification.

**사실 — the candidates, REUSED, investigated and NOT adopted.** (i) **Typed direct launch** — a
declared model-shaped flag in `required_flags`, asserted present in the installed binary's help at
preflight; supported in shape by `standalone_preflight.py:411-430`'s `profile_flag_unsupported`
refusal; **미검증** whether each installed CLI's model flag exists, is spelled as assumed, and accepts
these aliases — **no probe was run**. (ii) **Post-ready delivery** — both modes are implemented and
wired, but DR-9 records that **neither installed CLI declares it**; adopting it needs a CLI with a
wait-for-input state. (iii) **Provider-specific structured verification** — `standalone_drivers.py`
already validates `message.model`'s shape, rejects placeholders and requires a positive
API-round-trip marker (`:345-365`); **미검증** whether the field reflects the **applied** model rather
than the requested one (U5) — **this is the crux**. (iv) **OS-14 lease / hosted verification** —
**REVISED**: its foundation is in-tree at this baseline, so §5.5 reuses its *binding* and *revocation*
semantics; but `docs/OS-14-claude-driver-design.md:2098-2104`'s "Standalone-only is never Orca
integration" stands, and **hosted verification itself is not adopted**. **사실** Historical CLI
observations and Orca-hosted results are **not** shipped-Standalone evidence.

**사실 — effort is never independence evidence.** The identity key is the effective
`(command, resolved model)` pair (`agent_profile.py:188-190`), and `reasoning_effort` appears nowhere
in `scripts/`. **추론** Two `gpt-6-astra-*` levels are one model at two efforts and must never be
reported as two models. *(Citation corrected: the prior analysis cited `:186-191` as saying "there is
deliberately no effort component"; that line says there is deliberately no
`WORKER_REVIEWER_MODEL_MUST_DIFFER` **reason code**. The effort conclusion is 추론 from the identity
key plus the measured absence of any effort axis, and is required outright by ORIGINAL_REQUEST §4
ER-003 and §5 OS-52.)*

**설계 제안 — ownership, with no duplicate resolver.** **OS-52** owns the shared catalog, resolution,
schema and the **per-provider launch + verification contract**. **OS-53** owns Standalone integration,
the **actual target binding**, the lifecycle, and the evidence/recovery integration. One shared
resolver; one verification policy; consumed in one direction. (§11.)

**No model was probed, launched or named in this ANALYSIS.** Bounded experiment specifications are in
§15.

---

## 8. Recovery and Safety Prerequisites

### 8.1 REUSED — what standalone operation supports today

**REUSED, prior §8.1, unchanged.** Run status **partial** (no single per-run status verb); human
clarification **yes, opt-in**; durable pause/resume **yes** (OS-31, digest-fenced); cancellation
**yes**; process ownership **yes — the strongest area**; watchdog observation **yes**; stale-run
recovery **yes, LangGraph-conditional**; out-of-band recovery **yes** (a stranger process can
`rediscover`, and `recover` works with the watchdog stopped).

### 8.2 REVISED — responsibility split, and BUG-A's promotion

**추론 (REUSED)** OS-43 owns the Supervisor core and is implemented; OS-6 (Progress/Idle/Nudge,
`docs/ROADMAP.md:197`, Milestone 3, **planned**) is the natural owner of a human-facing per-run
status/nudge surface.

**REVISED — OS-46 and OS-47 are now classified, not deferred.** The prior analysis declared them
unscopeable (U1) and selected its MUST items from the repository's own records instead. **사실** U1
**revalidates**: zero tracked hits at HEAD. **추론** But ORIGINAL_REQUEST §5 supplies the item lists,
so classification is now possible against source, with UNVERIFIED where source does not answer:
`DEPENDENCY_MATRIX.md` §4 (OS-46 W1–W5) and §5 (OS-47 47-1..47-9).

**REVISED in iteration 2 (review findings F-001 and F-003) — THREE items are CONFIRMED OUTSTANDING and
RELEASE-BLOCKING, not one**, and each is now reclassified from **direct implementation evidence**
rather than from a vocabulary declaration or an adjacent record family:

* **47-5** — `make_record` (`standalone_identity.py:213`) validates `pid`, `pgid`, `sid` **only** as
  `isinstance(..., int)` (`:233-235`), with **no positivity check**, so `pid=0` / `pid=-1` constructs
  an ownership record; the positivity requirement lives downstream in `identity_complete`
  (`:302-312`), a comparison helper rather than the construction gate. **미검증 (U9)** whether
  `identity_complete` fences every consumer, `may_killpg` (`:331`) included.
* **47-4** *(iteration 1 said RESOLVED / SAFE DEFERRED — WITHDRAWN)* — a deterministic probe of the
  production function (`evidence/10-47-4-deadline-probe.py`) returns **`{'verdict': 'ready'}`** for a
  genuinely valid ready quorum evaluated with `deadline_expired=True`, because `may_send_prompt`
  rewrites the verdict **only when** `verdict != "ready"` (`standalone_lifecycle.py:1069-1077`) and
  delegates the guarantee to *"the caller"* (`:1023-1025`); the caller `await_ready`
  (`standalone_runtime.py:3435-3451`) checks the clock only in the while-condition beside a non-ready
  verdict and returns `{'state': 'READY'}` at `:3451` under the sole post-loop guard
  `verdict['verdict'] != 'ready'` — no clock re-check — while the deadline journal row is written on
  the non-ready branch alone. **Both halves of the Jira requirement — verdict and journal consistency
  — are unmet on that interleaving**, and `test_os37_lifecycle.py:184-194` covers only an unknown
  signal expiring.
* **47-2** *(iteration 1 said RESOLVED for the wrong artifact — WITHDRAWN)* — the artifact identity is
  now **established**: the runtime has a dedicated **`standalone/profile_migrations.ndjson`**
  (`launcher.standalone_migration_log_path:1704-1710`), distinct from `authority_upgrades.ndjson`.
  Its reader `read_standalone_migrations` (`:1713-1741`) splits with `protocol_lines`, which pops only
  an **empty** final piece, so a crash-torn fragment survives as a line — and then **RAISES**
  `STANDALONE_MIGRATION_REFUSED` on the first unparsable entry, **discarding the valid prefix** and
  returning the **same reason code** for a torn tail as for mid-file corruption
  (`evidence/13-47-2-migration-ndjson-probe.py`). The sibling authority-upgrade reader had **exactly
  this defect fixed** in round-10 item 3 (`:921-968`, `:928-934`), so the repository documents the
  defect class and closed it in one reader only.

**추론 — and 47-8 moves to RELEASE-BLOCKING UNVERIFIED** (`evidence/15-47-8-preview-surface-trace.md`):
the `screen_preview` surface, its producer (`standalone_drivers.py:696`, truncating at `:733-740`) and
its live production path (`standalone_runtime.py:3400`) are now **established**; readiness acceptance
from a preview **cannot happen** (`decide_readiness` takes no `supplementary` parameter, `:408-413`)
and the `may_stop` grant is **not reachable** (no production caller); but refusal classification over a
truncated preview is **untraced**, and one untraced live sub-path is not the demonstration ER-008 and
AC-16 require.

**REVISED — BUG-A is a P0 prerequisite, not a bystander.** The prior "**blocks nothing**" conclusion is
**WITHDRAWN**; see §1 and `DEPENDENCY_MATRIX.md` BUG-A. **사실** OS-51 remains a separate CI-restoration
task, not reproduced or re-run here; **추론** analysis and design may proceed on a red baseline if safe
and truthful, but **merge/release may never claim waived safety or CI completion**.

### 8.3 REUSED — MUST-1 … MUST-6, with dispositions

| item | disposition | note |
|---|---|---|
| **MUST-1** — "no LangGraph ⇒ no recovery" must be a **refusal at install/launch**, not a discovery at crash time | **REUSED** | 사실: `docs/conformance/OS37_CONFORMANCE.md:195-197` states a standalone deployment without the pinned runtime "gets no recovery. The recovery path refuses by name before any claim." Reaffirmed as a **verified install/launch prerequisite for supported execution *and recovery***. |
| **MUST-2** — one artifact contract in the prompt | **REUSED** | §6.3(1); BUG-C(ii) |
| **MUST-3** — structured findings reach the correction Worker | **REUSED** | §6.3(3); BUG-C(iii). A correctness prerequisite for the bounded correction loop, not polish. |
| **MUST-4** — `drill_down` follows the launch's project root | **REUSED**, citation corrected to `:1822` | §6.3(5); BUG-C(i) |
| **MUST-5** — the Final Reviewer receives the FAR contract | **REUSED** | §6.3(2); BUG-C. FAR instructions stay enforced. |
| **MUST-6** — the standalone door **enforces** the categorical rule at **both** stages | **REUSED unchanged — the load-bearing item** | §7.3; BUG-B. Stage 1 = `validate_effective_identity` **whole** (capability precondition first) = WP-4a; stage 2 = the refusal-only barrier for capable placements = WP-4b; the verification legs that make stage 2 reachable = WP-13. **Calling `effective_identity_admission` without the precondition in front of it would be exactly the partial bypass this item forbids.** |

**REUSED — the SHOULD items**, unchanged: DR-9 `post_ready_delivery` real-CLI behaviour (not
established, not needed while `launch_with_prompt` is the shipped mode); DR-2/DR-10's one-instruction
unsafe window (already fail-closed to BLOCKED); the inherited-`HOME` config reachability leg; and the
Orca path's `build_state`/`capabilities()` reconciliation.

**사실 — nothing here deprioritises or routes around a safety defect.** OS-51 was not reproduced,
worked around, skipped or re-run; BUG-A was confirmed and left in place; MUST-1 raises rather than
lowers the standalone bar; and §8.2 **promotes** rather than defers.

### 8.4 REVISED — the decision-record publication path (BUG-E)

*(**Rewritten in iteration 2**, review finding F-004. Iteration 1 asserted a repository-wide
structural root cause from the low-level writer alone, without tracing the production caller.
The four-layer trace is `evidence/12-r1-publication-paths.md`.)*

**사실 — layer (i), the low-level writer.** `append_decision_ledger_record`
(`run_logging.py:2299-2338`) allocates the next free sequence, publishes one immutable record by
a staged `os.replace`, never edits a published record, and retries on collision. Onto the
caller's record it stamps exactly **two** fields: `sequence` (`:2324`) and
`ledger_schema_version` (`:2325`). It calls no validator, and it cannot — the module has **zero
imports from elsewhere in `scripts/`** by design (`:16-28`, because the installed Skill's
`tools/` copy never ships `scripts/`). **추론 — and iteration 1's error was to promote a true
statement about the WRITER into a statement about PUBLICATION.** A writer that does not validate
is unremarkable when its callers do.

**사실 — layer (ii), the standard runtime caller PREVALIDATES.**
`OrcaRuntimeHarness._judge_settlement` (`orca_runtime_harness.py:7800-7865`), reaching the
append at `:7951`, first refuses a body that declares no gate result (`:7808-7814`), then calls
`decision_gate.parse_gate_result` (`:7816`) — which reconciles the single `DECISION_GATE_STATE`
line against the single fence and calls **`validate_gate_record`**, enforcing the closed field
set and the OS-28 policy (`decision_gate.py:756-790`, `:594-610`) — and then
`decision_contract.mechanics_identity_defects` (`:7845-7851`), whose `_mechanics_form_defects`
treats **absence and out-of-domain alike** for `ledger_schema_version`, `boundary`, `source` and
`role` as FORM defects (`decision_contract.py:617-663`). A defect list containing anything but
FORM is `GATE_INPUT_UNBOUND` and **nothing is published** (`:7853-7865`).
**추론 — therefore iteration 1's "publication is unvalidated by construction" is FALSE for the
production path and is WITHDRAWN**, together with "no validate-before-publish path".

**사실 — a non-manual B2 publisher EXISTS.** Every non-test caller of the writer across
`scripts/` and `orca-worker-reviewer-orchestration/tools/` is exactly three:
`run_logging.open_decision_ledger:2418` (B1 run-entry, composed from the module's own template,
which carries `"verifies": None` at `:2411`), `orca_runtime_harness._judge_settlement:7951`
(**B2/B3**, prevalidating), and `e2e_harness.py:1052` (an evidence harness, not a shipped
Coordinator path). **추론** Iteration 1's U15 — "whether any non-manual publisher exists for a
B2 record" — is **RESOLVED: it does**, and asserting a universal gap while that question stood
open is precisely the defect F-004 names.

**사실 — the harness STAMPS `verifies`, so the prior disclosure was accurate.**
`record.update({... "verifies": record.get("verifies") ...})` at `orca_runtime_harness.py:7931`
**creates the key**, valued `None` when the agent omitted it. Neither prevalidation step
*requires* `verifies`: it is a *mechanics* field, hence outside
`REQUIRED_LEDGER_RECORD_FIELDS`, and `_mechanics_form_defects` does not check it (the token
appears once in the whole of `decision_contract.py`, at `:770`, in an unrelated comment). So the
production guarantee that the key is present is the **stamp**, not a check. **추론** Iteration 1
called the prior Coordinator's *"the harness stamps it; I did not"* unsupported, on the strength
of the writer alone. Measured against the harness it is **accurate**, and that contradiction is
**WITHDRAWN**.

**사실 — layer (iii), the narrow residual gap.** After the stamping (`:7921-7946`) and the four
`setdefault`s (`:7947-7950`) there is **no second `decision_gate.validate_ledger_record`** before
the append. The record's as-published shape is therefore guaranteed by the **completeness of the
stamping set** rather than by a check over the stamped result. **추론** At HEAD that set does
cover every mechanics field, so this is a **robustness gap with no demonstrated failure**, and
nothing here claims otherwise.

**사실 — layer (iv), the gap that is real.** `run_logging.py`'s CLI exposes nine subcommands
(`:3813-3975`): `orchestrator-event`, `timing-event`, `timing-dispatch-start`, the three
`final-review-audit-*` verbs, `coordinator-audit-write`, `coordinator-audit-read` and
`run-status`. `grep -cE 'add_parser\(\s*"decision'` returns **0** — there is **no
decision-ledger publication subcommand**. And `SKILL.md:3127-3128` explicitly addresses
*"CLI로 직접 orchestration을 운전하는 Coordinator"* — a Coordinator driving orchestration through
the CLI rather than the Python harness — naming `coordinator-audit-write` /
`coordinator-audit-read` for the **coordinator audit**, with **no equivalent for the decision
ledger**. **추론 — this is the precise structural gap, and it is narrower and better located
than iteration 1's.** The decision ledger is the only one of the module's three append-only
record families with no CLI publication verb, so an LLM Coordinator outside the Python harness
has **no supported publication path** for a B2/B3 record and must hand-compose one, with
neither layer (ii)'s prevalidation nor layer (iii)'s stamping. That is the path the prior
Coordinator used, in its own words — *"my first manual transcription into
decision_ledger/000001"* (`run_cbeaf0ab09ba/ORCHESTRATOR_LOG.md:5`).

**사실 — the terminal-by-construction consequence is UNCHANGED**, because it never depended on
the caller question. `admit_head` validates **every** record, not only the head
(`decision_gate.py:986-988`), and then requires a gapless `0..n-1` (`:989-994`, A4-iv);
`read_decision_ledger` **surfaces** a malformed published record rather than dropping it
(`run_logging.py:2278-2293`). **추론** So a malformed published record makes every later
`admit_head` refuse **permanently**, and there is **no append-only cure**: a correction must be a
new record, but A4 keeps re-validating the old one, and removing it either leaves a gap or
reopens its sequence. The run is terminal by construction, and what the repository lacks is a
**defined escalation** for that state.

**설계 제안 — the safeguards, proposed as separate bug work and NOT implemented here.** A
supported publication path for a CLI-driven Coordinator that validates the **fully stamped**
record before publishing and refuses without writing; a post-stamp re-validation on the harness
path; and a named terminal status for "this run's ledger carries a malformed published record",
so the correct outcome is reached by escalation rather than by a move. **Lessons in model memory
are not proof of enforcement.**

**추론 — classification for BUG-E, revised.** The **misconduct** finding is unchanged: moving a
published record and reusing its sequence is permitted by no contract reading. The **structural**
half is narrowed to (iv) plus (iii). Neither excuses the misconduct, and the **affected surface**
is narrowed from "every run on either runtime" to Coordinators publishing outside
`_judge_settlement`, plus (iii) on the harness path. Full evidence in
`PROVENANCE_VALIDATION.md` §4.1 and `evidence/12-r1-publication-paths.md`.

**사실 — THIS run's publication path, noted as run-scoped.**
`artifacts/runs/run_90b683d9214e/coordinator/publish_gate_record.py` does
`parse_gate_result` → `validate_gate_record` → harness-equivalent stamping →
**`validate_ledger_record` on the fully stamped record** → append → `admit_head`, exiting 2
without publishing on a validation refusal and exiting 3 without mutating when `admit_head`
refuses. **추론** It closes (iii) and (iv) **for this run only**: an untracked run-scoped
artifact, not production code, not shipped in either Skill, covered by no test or CI job, and
**not evidence that the product has such a path**.

### 8.5 NEW — agent-facing artifact hygiene (BUG-F's structural half)

**사실** 11 of the prior run's task specs each contain one real home path; this run's 2 contain none
(independently counted, `evidence/00-commands-run.md` C5/C6). **추론** No pre-dispatch hygiene check
for agent-facing task specs exists at HEAD — none was located — so the only control is Coordinator
discipline, which is a **structural gap with a conduct trigger**. **Per the request, no production
validator is proposed for implementation during this analysis**; BUG-F proposes the ticket only, and
requires that canonical execution/worktree and ownership identities be preserved internally, that
redaction **never** alter actual target identity, and that a sanitized presentation copy preserve its
integrity links while the original evidence is never altered.

### 8.6 REVALIDATED — the CI surface

**사실** `.github/workflows/ci.yml` defines **two lanes** — "langgraph installed" (`:27`) and
"langgraph absent" (`:84`) — each over `python-version: ["3.11","3.12","3.13"]` (`:35`, `:89`),
i.e. **six jobs**, each running validator + workflow-graph-docs + deterministic tests + package
verification + archive build + whitespace. **추론** "All six CI jobs on the final reviewed PR SHA" and
"post-authorized-merge main push CI against the actual merge SHA" are therefore precise, checkable
obligations. **미검증 (U7)** The matrix was not run here, and main CI is failing at this baseline
(OS-51).

---

## 9. Independent Skill Packaging Gap

### 9.1 REUSED — the two-Skill-fixed contract

**사실 (REVALIDATED)** `release_manifest.py:11-15`: `ORCHESTRATION_SKILL_NAME` plus a literal 2-tuple
`SKILL_NAMES`; `INCLUDED_ROOTS` is built from it; `required_skill_paths` returns the `tools/` payload
**only** for the orchestration name. `validate_skills.py:35-39`'s `SKILL_DIRS` is the same 2-tuple,
and ~16 assertions are *pairwise* ("`orca-worker-reviewer-loop` must not contain X").
`validate_workflow_graph_docs.py:16` hard-codes one `SKILL.md` path.

**추론 (REUSED — and this is the sharpest packaging fact)** The consequence for a third Skill is worse
than a validation failure: it is **silence**. A directory not in `SKILL_NAMES` is not in
`INCLUDED_ROOTS`, so `release_files` never walks it and `packaged_skill_files` never sees it — the new
Skill is simply **absent from the release archive and nothing fails**. **추론** Under D3/P2 this
hardens into a requirement: generation must make a **missing, stale or unexpected** generated file
**fail the build**, never be silent.

### 9.2 REUSED — can a machine with ONLY the new Skill installed run it?

**추론 from 사실 (REUSED)** Yes for the engine, no for the Coordinator, today: the engine's closure is
self-contained in the flat `tools/` layout; `candidate_skill_paths` resolves `<skill root>/SKILL.md`
from the installed layout; `INSTALL.md` already documents the entrypoint as living inside the Skill —
**but** the Stop-hook registration names the old Skill in three of its four candidate roots, and the
Coordinator contract itself requires Orca.

**설계 제안 (REUSED) — two class-1 mechanisms the new Skill must not route into.**
`turn_boundary._default_runner` (M4) and `run_logging._run_orca_json` (M3) both ship **inside** the
engine payload. The new Skill's **turn boundary** must derive its verdict from run-scoped state rather
than from an Orca listing, and its **final-review audit** must be written from a non-Orca input source
— which is **REVISED**: the prior answer "with the capture disabled" is no longer acceptable on its
own, because §6.5 shows `capture=False` discards the baseline/commit digest too. **WP-16 supplies the
non-Orca source; `capture=False` is not the answer.** **추론** Neither is a code removal; both are
composition choices the new Coordinator contract must state — and neither weakens turn-boundary or
audit protection to avoid an Orca call.

**사실 (D3 requirement, explicit)** The standalone distribution must require **no Orca import, no
legacy Skill and no repository source**. The import closure already supports this for the engine; the
Stop-hook roots, the `decision_contract` constant and the validators are the name-bound remainder.

### 9.3 REVISED — P2 is chosen; the options table is rewritten

**사실 — the prior rejection of P2 was based on a correct fact with the wrong consequence.**
`release_files` raises `PackageError(f"symlinks are not allowed: …")` at
`scripts/release_manifest.py:158-159`. **추론** That forbids a **symlink**; it says nothing about a
**real file** written into the Skill tree by a build step. D3 selects exactly the real-file variant.
The prior "P2 is blocked" and "P1 recommended" are **WITHDRAWN**, and §16 D3 is **WITHDRAWN as a
decision**.

**설계 제안 — what P2 must therefore deliver (WP-6).**

| requirement | why | existing substrate |
|---|---|---|
| real-file generation from **canonical** shared source | D3: one source of truth, no third committed mirror | the mirror-parity tests already AST-recompute the closures |
| **explicit per-Skill manifest + import closure** | so the packaged set is declared, not inferred | `required_skill_paths`, `DECISION_CONTRACT_CLOSURE`, `ORCA_RUNTIME_CLOSURE` |
| **source → package digest map** | so a reviewer can prove a generated file is its source | content addressing is already the repository's idiom |
| **deterministic generation** | regenerating twice is byte-identical | — |
| **normalized archive metadata** | reproducible archives | `build_release`/`verify_package` |
| **stale / missing / unexpected detection that FAILS** | §9.1's silence defect | `verify_source_tree`'s "unexpected Skill package files" raise |
| **generated-artifact reviewability** | a generated dir is not reviewable in a diff — the prior P2 objection, which stands as a *cost*, not a blocker | the digest map is the mitigation |
| **CI validation of BOTH source and distributions** | a generator that is only validated on source proves nothing about the archive | the six-job matrix already runs validator + package + archive |
| **legacy direct-copy install preserved**, with a documented compatible transition | D3: existing mirrors need not be removed now | `cp -R` install model, `INSTALL.md` |

**사실** P3 remains unapproved: D3 says independent Python-package conversion **is not approved**, and
`docs/STANDALONE_CLI_ADAPTER_PLAN.md:30-31` records that changing the standard-library policy "is a
project-policy decision this work does not make." **추론 — but the prior framing is REVISED**: a Python
packaging format is not *inherently* a third-party runtime dependency. The point is moot under D3 and
is recorded only so a future reader does not inherit an argument that was stronger than its evidence.

**추론 — no actual policy conflict with D3 was found.** The symlink refusal does not reach a real-file
copy; the standard-library policy is untouched by a generated layout; the `cp -R` install model
survives because the generated tree **is** real files. D3 is therefore not reopened. **미검증**
Whether the archive-metadata normalisation currently in `build_release` is sufficient for byte-stable
reproducibility across hosts.

**No builder, no generated file and no manifest change was implemented in this run.**

### 9.4 REUSED — host scope

**사실/추론 (REUSED, REVALIDATED)** Install target `~/.claude/skills` (`INSTALL.md:9`) and a
Claude-Code-specific Stop hook ⇒ **Claude Code on macOS/Linux** is the evidence-supported initial host
candidate; POSIX runtime envelope with Windows/ConPTY named follow-up scope. **Codex as an agent
driver** is supported (`DRIVER_KINDS`); **Codex as Coordinator host** is **미검증 (U6)** — nothing in
this repository installs or loads a Skill into Codex. **No Windows and no additional host is claimed.**

---

## 10. Alternative Approaches and Trade-offs

**REUSED — the five shapes and their verdicts.** **A1** (new Skill directory, new runtime-neutral
`SKILL.md`, shared engine, role-aware resolver, **and the categorical rule enforced on the standalone
door**) remains **recommended**. **A2** (add `runtime=` to the existing `SKILL.md`) rejected — the
request says the user must not have to say it, and the Orca mandate would have to be conditional
throughout 3257 lines. **A3** (Coordinator-only, shelling out to the old Skill's `tools/`) rejected —
it violates the only-the-new-Skill-installed requirement. **A4** (a **per-dispatch** composition root,
the R10 shape) rejected — it puts the graph's `EXECUTE_INTENT` step outside the production path and
loses the single ledger, authority and journal per run. **A5** (a second standalone-native policy
engine) rejected — forbidden.

**REVISED — A1's cost line.** The prior A1 row listed "three code mirrors (§9.3 P1)" as a cost. Under
D3 that becomes **a build generator plus a digest map plus CI validation of the distributions** — a
different cost, lower in repository weight and higher in build-system surface.

**REUSED — the risk trade-offs inside A1**, with two revisions.

* *Mirror drift* → **REVISED**: under P2 the risk shifts from *drift between committed copies* to
  *generator correctness and reproducibility*, mitigated by the source→package digest map and by
  validating both source and distributions in CI.
* *Prompt-contract drift between the Orca and standalone paths* — **REUSED**: mitigated **only** by
  §6.2 O1 (extract, do not fork).
* *Authority-schema change* — **REUSED as the highest-blast-radius item**, because it touches the
  create-once binding every recovery reads; mitigated by keeping the new key **additive and optional**
  so a v1 record stays valid. **REVISED**: it now also carries the §6.3(6) policy-content binding **for the
  (b) external document inputs** — a narrower addition than iteration 1 implied, since (a) is already
  bound by digest, archive and verification.
* *A weaker second door* — **REUSED, unchanged**: mitigated **only** by MUST-6, calling
  `validate_effective_identity` **whole** at both stages. **There is no "label it and ship"
  mitigation.**
* *Shipping selection without verification* — **REVISED**: under D2 this is no longer a trade-off at
  all. It is excluded for the **product**, and Internal A's honest description is that it makes **no
  model guarantee** rather than that it verifies one.

---

## 11. Proposed OS-52 / OS-53 Scope Boundary

**설계 제안 — REVISED to match D2/D4 and ER-003's widened verification.** One ticket owns each
artifact; they meet at one injected object; neither owns the other's half.

### OS-52 — the shared catalog, resolution and provider contract (owns WHICH model/effort, and WHAT PROVES IT)

1. the catalog: alias → fully-qualified model id, per provider;
2. the **reasoning-effort** vocabulary and its per-provider spelling (**사실**: absent from `scripts/`
   entirely today);
3. the resolution order, including the **separate** final-reviewer precedence, and — **NEW** — the
   **`default_profile`** schema key and its project/user precedence (§6.4, WP-14);
4. the **provider launch contract**: which argv/flags carry a model and an effort, declared per driver;
5. the **provider verification contract**: what counts as evidence that the requested model *and
   effort* were applied, in the four layers of §7.1, and what the refusal is when it is absent;
6. the additive `StandaloneProfile` field(s) carrying a resolved model **and effort**, through the
   loader's closed key set;
7. extending `agent_profile.py`'s v2 `{command, model}` block with the effort axis;
8. **rejection** of unknown / collision / malformed / unsupported inputs, with **no raw shell-fragment
   injection** and **no silent fallback**, preserving Gate A/B, reuse/recovery/UNKNOWN and the
   independence contracts.

### OS-53 — the independent product (owns WHO RUNS WHERE, and that it SURVIVES and is EVIDENCED)

1. the new Skill directory, name and slash command, and a runtime-neutral `SKILL.md` whose **default**
   path is standalone with no `runtime=` required;
2. the entrypoint and its surface, including **configured defaults** consumed from OS-52's schema;
3. the **role-aware driver/profile selection seam** (§5.4) and its single-profile default;
4. the **execution and recovery binding** (§5.5) — routing digest, per-role archives, driver class
   identity, policy-content binding **for the (b) external document inputs**, migration, adoption,
   resume, watchdog — **reusing** the OS-14
   lease/durable-cell mechanisms already in tree;
5. the §6 prompt/artifact fixes and the §6.2 O1 extraction;
6. the **standalone audit/evidence producer** (§6.5, WP-16);
7. packaging, manifest, validators, CI and install/release docs under D3/P2 (§9);
8. the layered Orca-free E2E through the **shipped entrypoint** (§3 of `DEPENDENCY_MATRIX.md`), with
   the R10 harness cited as prior evidence only.

### The seam

**설계 제안** OS-52 supplies and OS-53 consumes **one object with one method** —
`resolve(intent) -> StandaloneProfile`, equivalently `role_key -> (driver, profile, model, effort)`.
OS-53 defines the seam and its default; OS-52 defines what fills it. **추론 — and one verification
policy, not two**: OS-52 defines what counts as evidence; OS-53 binds it to the actual execution
target and journals it. Duplicating either would be the second policy engine the request forbids.

### Non-overlap check (추론)

| concern | owner | why not the other |
|---|---|---|
| alias `Fable` → a model id | OS-52 | OS-53 never names a model |
| effort `gpt-6-astra-High` | OS-52 | and it is **not** an independence axis |
| the `default_profile` schema key | OS-52 | it is a catalog/schema fact |
| *consuming* that key at the entrypoint | OS-53 | it is a product surface |
| "the Worker runs on the Worker's profile" | OS-53 | OS-52 never touches `session_for` |
| the routing digest + driver class identity in the authority record | OS-53 | they bind an **execution** fact |
| "this dispatch really ran on model X at effort Y" | OS-52 defines the evidence; **OS-53 binds and journals it** | the journal is execution state |
| packaging the catalog file | OS-53 | it is a file in the Skill |

**추론 — ordering, REVISED.** OS-53 can start now and can reach **Internal A** before OS-52 exists —
cross-command role-aware routing, settled entirely in stage 1, needing no model evidence. What it may
**not** do is **ship as a product**: D2 makes OS-52's catalog and verified integration mandatory for
OS-53 completion. **사실** Neither ticket requires finishing the Orca-only OS-14 driver or upgrading
Orca. **추론 — no circular dependency**: OS-52 → (catalog, schema, provider contract) → OS-53 →
(seam, binding, lifecycle, evidence), consumed in one direction, with WP-4/WP-6/WP-12 parallelisable
from day one.

---

## 12. Proposed Implementation Work Packages and Dependencies

**설계 제안 — the full table, with owner, dependency, reused component, changed contract, PR boundary,
pass/refusal evidence, parallelism and release-blocking status, is `DEPENDENCY_MATRIX.md` §2.** It is
not duplicated here. This section states the id map and the three things a reader must not miss.

**The id map.** **Retained unchanged:** WP-0, WP-1, WP-2, WP-3, WP-4, WP-4a, WP-4b, WP-7, WP-8, WP-10,
WP-12. **Revised:** WP-5 (14 paths, six layers, OS-14 reuse, policy-content binding **scoped to the (b)
external document inputs**), WP-6 (P1 → P2
generator), WP-9 (configurable defaults), WP-11 (one E2E → five layers), **WP-13 (the scope correction
— verification for *all* materialized selections, not same-command only)**. **New:** WP-14
(configuration resolution / default-profile schema), WP-15 (verified model+effort execution), WP-16
(standalone FAR audit producer), WP-17 (release-blocking safety subset — **revised in iteration 2** to name OS-47 **47-2**, **47-4**, **47-5** and the unverified half of **47-3** as release-blocking, and **47-8** as release-blocking unverified). **No id was renumbered.**

**추론 — the distinct responsibilities the request asks be traced**, each mapped to exactly one owner:
baseline CI → WP-0 (OS-51); the Decision Gate bug → BUG-A (its own ticket, **P0**); shared prompt
extraction → WP-1; one artifact contract / structured findings / drill-down → WP-2; FAR instructions →
WP-3; role/phase resolver → WP-4; Gate A + the pre-delivery barrier → WP-4a / WP-4b; immutable
policy/routing and recovery/adoption → WP-5; standalone audit/provenance → WP-16; build generator and
manifests/validators → WP-6 / WP-7; independent entrypoint and configurable defaults → WP-9 / WP-14;
OS-52 catalog and verification for **all** model-aware roles → WP-12 / WP-13 / WP-15; the
release-blocking OS-46/47 subset → WP-17; installed-Skill E2E, legacy regression and documentation →
WP-11 / WP-10.

**사실 — OS-14's Orca-driver completion and an Orca upgrade are NOT prerequisites for any package.**
No WP needs `orca agent launch`, `worker-start --model` or a hosted verification channel. WP-5's
contact with OS-14 is **reading mechanisms already merged at this baseline**, not waiting on delivery.

**추론 — overlap with the adjacent tickets, without duplicating or silently closing anything.** OS-51
gates **merges** only. OS-27/OS-40/OS-37/OS-48/OS-49 are **reused foundations**, historical, with no
auto-close, rename or removal. OS-15 holds 1.0/license. **OS-6** (`docs/ROADMAP.md:197`, planned) is
the natural owner of a per-run status/nudge surface, which is **not** needed for Internal A.
**미검증** OS-11 and OS-39 could not be read at this baseline, so their overlap is **not assessable**
and **no closure is proposed**; the same applies to the boundary between OS-46's recovery initiation
and OS-53's role-aware binding, which `DEPENDENCY_MATRIX.md` §4 states as an ownership split rather
than a shipped claim.

---

## 13. Revised Roadmap Proposal

**사실 (REUSED, REVALIDATED in kind)** `docs/ROADMAP.md` is materially out of date: it describes
exactly two Skills, its "Current Status" is explicitly "as of the OS-20 roadmap baseline", and
OS-42/43/44/46/47/48/49/51/52/53 appear **zero** times while OS-37/42/43/44/48/49 are demonstrably
implemented (14 `test_os48_*` and 13 `test_os49_*` modules present at HEAD).

**설계 제안 — direction only; no document is modified by this analysis.** The prior seven-point
direction is **REUSED** with three revisions.

1. **Record what shipped** — add OS-37/42/43/44/48/49 with their real status; move "Current
   Architecture" to three variants once OS-53 lands. *(REUSED.)*
2. **Add an "Independent product" milestone** — with the §11 boundary stated **in the roadmap itself**
   so the two tickets cannot re-merge. **REVISED**: it must record the **three gates** — Internal A,
   Internal B, Product RC — because a roadmap that says "OS-53 = role-aware routing" invites exactly
   the reading D2 forbids.
3. **Promote the standalone runtime out of the non-goals' shadow** — the Non-Goals section still
   forbids coupling workflow policy to a named command, which the §11 boundary keeps true (the catalog
   is **data**, the policy is not); the roadmap should say so explicitly, because OS-52 will otherwise
   look like a violation. *(REUSED.)* **REVISED addition**: D4's "no hard-coded model pair in the
   deterministic engine" is the same principle, and `DEFAULT_WORKER`/`DEFAULT_REVIEWER`
   (`SKILL.md:136-142`) are the existing product-surface exception.
4. **Keep the unclaimed things unclaimed** — the GLM/Gemma result stays a historical point
   verification; `post_ready_delivery`, the twelve-case matrix and the fully-green Orca-free terminal
   status stay **not established** until WP-11 produces evidence. *(REUSED.)*
5. **Record the open defects as roadmap-visible items** — **REVISED**: OS-51, **BUG-A as a P0 safety
   prerequisite**, BUG-B..BUG-F, and MUST-1..MUST-6 — MUST-6 in particular, because a missing gate in
   the **currently shipped** engine is not only a requirement on the new product.
6. **Do not renumber or restate Jira.** *(REUSED.)*
7. **State the release cut explicitly** — **REVISED to the three gates**, with "**independent-first**"
   as the direction, **historical vs current evidence** distinguished, the **actual milestone
   dependencies** named, and a **separate company/legacy lane** for the Orca-only OS-14 driver and the
   PortKey/GLM verification work.

**설계 제안 — follow-up tickets to PROPOSE (create nothing).** F-1 extract the shared prompt contract ·
F-2 the standalone prompt/artifact defects (MUST-2/3/4) · F-3 the Final-Reviewer contract (MUST-5) ·
F-4 **BUG-A**, the Decision Policy/Gate closed-key mismatch, **now P0** · F-5 roadmap currency ·
F-6 a per-run `status` verb (OS-6 work) · F-7 the Orca path's `build_state`/`capabilities()`
reconciliation · **F-8 (new) BUG-E layer (iii)** — a post-stamp `validate_ledger_record` on the
harness publication path, and a defined terminal status for a poisoned ledger · **F-9 (new) BUG-F** — agent-facing artifact hygiene ·
**F-10 (new)** OS-47 **47-5**, non-positive PID/PGID/SID at `make_record` · **F-11 (new)** OS-47 **47-4**, a valid ready quorum returns `ready` with `deadline_expired=True` and writes no deadline journal row (`standalone_lifecycle.py:1069-1077` + `standalone_runtime.py:3435-3451`) · **F-12 (new)** OS-47 **47-2**, the migration-log reader discards the valid prefix and cannot distinguish a crash-torn tail from mid-file corruption (`launcher.read_standalone_migrations:1713-1741`), the defect its sibling reader already had fixed · **F-13 (new)** BUG-E layer (iv), no supported decision-ledger publication path for a CLI-driven Coordinator (`run_logging.py` CLI has no `decision-*` subcommand; `SKILL.md:3127-3128` routes around it).

**No roadmap edit, no ticket creation and no ticket closure occurred.**

---

## 14. Acceptance Criteria

**설계 제안 — what a later PLAN/DESIGN must satisfy.** AC-1 … AC-10 are **REUSED** from the prior
analysis and are not restated at length: the five-class inventory with no name-only dependency and a
computed closure (AC-1); no new workflow or policy engine (AC-2); the prompt's dependencies and the
shared blocks (AC-3); role-aware selection assessed at **all fourteen** call paths with a named
preservation mechanism for each binding (AC-4); a non-overlapping OS-52/53 boundary with the four
model layers kept apart (AC-5); the operational capabilities assessed with **no safety defect
deprioritised** (AC-6); the manifest/validator contract and host scope (AC-7); the dependency analysis
with OS-14/Orca-upgrade **not** prerequisites (AC-8); the five evidence tags throughout, a negative
result reported as a result (AC-9); artifact discipline (AC-10).

**AC-4 is extended** by §5.2's six layers and by §6.3(6)'s policy-content binding **for the (b) external
document inputs only** — the record's own (a) stored fields are already bound; **AC-7 is extended** by
§9.3's nine P2 requirements.

**AC-11 (REUSED unchanged — the retained independence invariant, evaluated in TWO STAGES).** The
product may not be released at MEDIUM/HIGH risk unless its required Worker/Reviewer pair is admitted by
the existing categorical rule, **reused and not re-implemented**, at **both** stages. Timing is a
property of the stage, not of the state name. **Stage 1** — declaration evaluation, over declared
values only, **before any Run, Task, Dispatch, session or agent process is created**, performed by
calling **`validate_effective_identity` whole** (`agent_profile.py:1530-1609`) and **never**
`effective_identity_admission` alone: **1a** the capability precondition (`:1553-1564`) refuses any
required role declaring a model with no `MODEL_SELECTION_VERIFIED_CAPABILITY` as
`AGENT_MODEL_NOT_SUPPORTED`; **1b** then the admission rule. On refusal **nothing is created**.
**Stage 2** — pre-delivery re-evaluation, after BOTH sessions exist and both identities were requested
and verified, **before the first task delivery of either role**: deliver only on `independent`
(`:1291-1298`); otherwise the delivery is refused `model_selection_pair_unadmitted`. The guarantee
there is **no task delivery**, **not** that no process existed. The stage-2 barrier is
release-blocking in its own right (WP-4b) and must not be deferred into WP-13. **No release option
consists of declining, labelling or deferring the invariant, and no release option may call
`effective_identity_admission` without the precondition in front of it.** A single profile is a legal
*input* judged by the rule, never a release path.

**AC-12 (NEW — the three release gates).** Internal A, Internal B and Product RC are evidenced
**separately**, with layered evidence A–E, and **A/B + historical R10 may never satisfy C/D**.
Internal A is never described as a product release or as OS-53 completion. Product RC additionally
requires the full coverage list of `DEPENDENCY_MATRIX.md` §3 — including a clean no-Orca POSIX host,
install **outside** the checkout, no manual state/profile JSON or runtime flag, mixed-provider
dispatch, a verified same-command distinct-model pair, defect→FAIL→correction→PASS, a fresh FAR,
clarification→pause→resume, the negative tests, legacy compatibility, **all six CI jobs on the final
reviewed PR SHA**, and **post-authorized-merge main push CI on the actual merge SHA**.

**AC-13 (NEW — verification covers ALL materialized selections).** Model **and effort** verification
applies to every materialized selection — explicit or configured, cross-command or same-command, phase
or final-reviewer, fresh, reused or recovered. Requested launch arguments, CLI-reported identity,
applied model+effort and independent evidence are recorded **separately** and never collapsed. Evidence
is bound to the **actual execution target** and checked for reuse/recovery staleness. An LLM's
self-description, an alias string, a process name, a capability declaration alone, or
verification-before-settlement is **never** pre-delivery verification. **Effort-only differences never
establish distinct underlying models**, and the independence rule itself is **not altered** without
user approval. Unverified combinations are **refused**, never degraded.

**AC-14 (NEW — configuration-driven default routing).** Precedence is *explicit named profile > project
`default_profile` > user `default_profile` > documented compatibility behaviour*, and *explicit role >
phase selection > selected defaults*, with the **final-reviewer precedence kept separate**
(`final_review.reviewer > explicit reviewer= > defaults.reviewer`) and **not folded** into generic
phase selection. Only omitted roles resolve from defaults. Selected definitions are preserved **whole**
— no partial field merging across sources. The schema is **closed**; collisions are detected; invalid,
unknown or missing roles/profile/catalog/model/effort are **refused**; a missing or invalid default
**fails explicitly** with **no silent model/provider/effort fallback**; and legacy compatibility
behaviour stays confined to its explicitly supported legacy path and is **never** a fallback for the
new entrypoint. Defaults receive the **same admission and verification** as explicit requests. No
hard-coded engine pair.

**AC-15 (NEW — standalone FAR audit/provenance).** A release-blocking standalone audit/evidence
producer exists and binds run/task/dispatch, the **actual delivered** Task Spec or prompt, the retained
redacted input **and its verifiable relationship to the original payload**, the delivery
digest/evidence, the **fresh independent** reviewer session, execution ownership, model/effort evidence
where applicable, the reviewed artifact plus **baseline and commit digest**, the verdict, the
settlement and the relevant ledger binding. **`capture=False` is not provenance**, redaction and
integrity hold simultaneously, and **Orca receipts are not standalone evidence**. All existing FAR
requirements are preserved.

**AC-16 (NEW — baseline health and release safety).** **BUG-A is closed** before any package that must
record a decision ships: a policy-valid `NEEDS_INPUT` → gate → ledger → clarification → resume path
works **without** a schema or evidence bypass. The OS-46/OS-47 items classified RELEASE-BLOCKING in
`DEPENDENCY_MATRIX.md` §4/§5 are closed — at this baseline **47-2, 47-4, 47-5 and the unverified half
of 47-3**, with **47-8** release-blocking unverified until its one untraced sub-path is traced — with
**behaviour-based** regression proving that negative or unknown evidence never becomes absence,
ownership, readiness or release success, and preserving the OS-31/40/42/43/44 contracts. For 47-4 and
47-2 specifically, the regression must assert that the exact probe cases in `evidence/10-` and
`evidence/13-` now fail closed: a valid ready quorum at or past the deadline must not yield `ready` and
must leave a consistent journal row, and a crash-torn migration-log tail must preserve the valid prefix
and be distinguishable from mid-file corruption. **A deferral rests on actual supported-surface and
call-path evidence, never on a weaker label** — so an item whose decisive behaviour is untraced is
**RELEASE-BLOCKING UNVERIFIED**, an item whose probe contradicts the requirement is **CONFIRMED
OUTSTANDING**, and **SAFE DEFERRED is reserved for items that are RESOLVED with direct call-path
evidence**. A production change does not merge onto a red baseline, and **no merge or release
claims waived safety or CI completion**.

### May PLAN or DESIGN be entered?

**설계 제안 — YES, conditionally. This is a recommendation only; entry requires separate user approval,
and this run does not enter PLAN, DESIGN or IMPLEMENTATION.**

The factual baseline is sufficient to design against: the reusable core is measured, the one real
engine gap is located at a named seam, the six binding layers are separated, the packaging mechanism is
decided, the routing precedence is read and its schema gap identified, and the model question is split
into selection, verification and effort. **The conditions are:**

1. **No new user decision blocks entry.** D1–D4 are decided; §16 records **no** genuine new choice,
   only one decision-gate matter and watch items. This is a change from the prior analysis, which
   required three decisions first.
2. **No production change merges onto a red baseline.** WP-0 (OS-51) gates **merges**; design and plan
   work may proceed on `main` now. **BUG-A gates any package that must record a decision.**
3. **PLAN/DESIGN carries §15's unverified claims forward as unverified**, and must not resolve U1 by
   guessing OS-46/OS-47 contents, nor U2/U5 by reading code.
4. **No condition may be met by weakening AC-11, AC-13 or AC-16.**

---

## 15. Unverified Claims / Required Experiments

**REUSED, REVALIDATED where stated.**

**미검증 — U1. OS-46 and OS-47 do not appear in any tracked file at `bd49055`.** **REVALIDATED** this
run: `grep -rln 'OS-46|OS-47'` over tracked `*.md`/`*.py`/`*.yml` excluding `artifacts/` returns
**zero** hits. *Consequence, REVISED:* the item lists now come from ORIGINAL_REQUEST §5, so
classification is possible — but it is classification of a **supplied snapshot** against source, never
a claim of live Jira access. *To close:* authoritative ticket contents, or authorised Jira access.

**미검증 — U2. Whether the installed CLIs accept the requested model/effort selections.** `Fable`,
`Opus`, `Sonnet`, `Haiku`, `gpt-6-astra-Low..Ultra` appear nowhere in this repository, and
`reasoning_effort` appears nowhere in `scripts/`. **No model probe was run.** *(Experiment E1.)*

**미검증 — U3. Whether the authority-upgrade mechanism generalises to a routing digest.**
`read_authority_upgrades` / `_reconcile_authority_upgrades_locked` (`launcher.py:921-1187`) implement a
durable, idempotent, lock-held upgrade for the legacy omitted-thread case. **가설** the same mechanism
carries a `profile_digest → routing_digest` upgrade. Not attempted. *To close:* read the upgrade-id
derivation against a two-profile case — a **read**, not an experiment.

**미검증 — U4 (residual). What a standalone `input.md` should contain** instead of an Orca-retained
spec, and whether the redaction contract transfers unchanged. **REVISED**: the mechanism half is now
resolved (§6.5) and the **repository-state loss** is newly identified; what remains is a **design
decision in PLAN**, not a further read.

**미검증 — U5. Whether `message.model` reflects the APPLIED model.** The driver validates the field's
shape, rejects placeholders and requires a positive API-round-trip marker
(`standalone_drivers.py:345-365`) — which proves the field exists and can be read, **not** that its
value is what the server used. **This cannot be settled by reading code** and is the crux of OS-52's
verification contract. *(Experiment E2.)*

**미검증 — U6. Codex CLI as a Coordinator host.** **REUSED.** *(Experiment E3.)*

**미검증 — U7. The six-job CI matrix at this baseline.** Not run here; main CI is failing (OS-51).
*To close:* WP-0.

**미검증 — U8. Whether the validators' check count survives a third Skill.** The pairwise
`must not contain` assertions have no declared answer for a third document. *To close:* WP-7.

**NEW, from this revision.** **U9** — whether `identity_complete` (`standalone_identity.py:302-312`)
fences **every** consumer of a non-positive pid/pgid/sid admitted by `make_record` (`:233-235`),
`may_killpg` (`:331`) included. **U10** — whether **every** post-EOF preflight reap path is bounded
(`standalone_preflight.py:226`'s unconditional `os.waitpid(pid, 0)` was read in isolation, not traced
to its guard). **U11** — whether an interrupt **targeting an already-settled dispatch** is refused
(the no-`COMPLETED`-regression half is established; the refusal half is not). **U12** — whether the
`required_flags` check (`:411-430`) precedes **spawn** on every call path.

**RESOLVED in iteration 2 — U13, U14 and U15 are closed by direct reads, and two of them reversed a
conclusion.** **U13** (which NDJSON 47-2 names) is **answered**: `standalone/profile_migrations.ndjson`,
`launcher.standalone_migration_log_path:1704-1710` — a different artifact from the authority-upgrade log
iteration 1 cited, and its reader lacks the torn-tail protection
(`evidence/13-47-2-migration-ndjson-probe.py`). **U14** (whether a preview-record-boundary surface
exists) is **answered**: the `screen_preview` tier, its producer and its live call path are established
(`evidence/15-47-8-preview-surface-trace.md`); what replaces U14 is the narrower **U16** below.
**U15** (whether a non-manual B2 publisher exists) is **answered: it does** —
`orca_runtime_harness._judge_settlement:7951`, which prevalidates
(`evidence/12-r1-publication-paths.md` §0, §2).

**NEW in iteration 2.** **U16** — whether a structured record cut by the preview's `text[-2000:]` /
`raw[-2000:]` truncation is treated as **non-classifiable** on the refusal path, or whether a pattern
straddling the cut can make a refusal fire or fail to fire (`standalone_lifecycle.py:915-960`
scans bytes, not records, so there is no boundary check to point at — which is consistent with 47-8
describing a missing behaviour, but is **not** established here). **U17** — whether a documented
escalation procedure for an already-poisoned decision ledger exists; none was located in `SKILL.md`,
and a failed grep is not proof of absence.

Each of U9–U14 and U16 is a **read**, not an experiment; U17's answer may require the Skill author.

**가설 — H1 (REUSED, RESTATED).** A cross-command role-aware standalone product (Internal A) **can be
built, can pass layer-B evidence and can be honestly described** before OS-52 exists, because Row 1
settles independence on the command alone and needs no model evidence. **REVISED in what it claims**:
an **internal milestone**, never a product release (D2). Grounded in the rule's first branch and the
R10 mixed claude/codex run; **not demonstrated** through the shipped entrypoint — that is WP-11.

**가설 — H2 (REUSED).** The `ports.py` SHA-256 digest locks survive every change proposed here,
because the seam is inside `StandaloneRuntime`, below the port. Read, not re-run against a modified
tree.

### Bounded experiment specifications — proposals; **each requires separate approval and none was run**

| id | purpose | CLI / provider | bounded calls / cost | permissions | pass / fail | stop condition |
|---|---|---|---|---|---|---|
| **E1** (U2) | replace "the user asked for these names" with "these ids and efforts exist on this host" | installed `claude` and `codex` | prefer a `--help` / list verb: **0 model turns**. If a list verb is absent, at most **1 minimal non-interactive turn per provider** (≤2 total) | existing CLI auth only; no new credential, no network egress beyond the provider | **pass**: the exact flag spelling and the exact ids/efforts are recorded. **fail**: no listing surface ⇒ record "not determinable without a model turn" | stop at the **first** provider that needs a paid turn; return for approval rather than continuing |
| **E2** (U5) | establish whether `message.model` reports the **applied** model | one provider | request model **A**, observe the field; then an **independent (layer-4)** confirmation. **2 minimal turns max** | as E1 | **pass**: field value and independent evidence agree for a deliberately non-default A. **fail/inconclusive**: they disagree or no layer-4 source exists ⇒ the verification contract must not rely on the field | stop after the **first** disagreement; **never** iterate across models |
| **E3** (U6) | whether Codex can host a Skill at all | Codex CLI | **0 model turns** — documentation and local inspection only | read-only | **pass**: a skill/prompt-loading mechanism is identified. **fail**: none ⇒ scope the MVP to Claude Code | stop at the documentation answer; do not attempt an install |
| **E4** (U7) | the six-job matrix on a candidate SHA | GitHub Actions | 1 CI run | repository CI | **pass**: 6/6. **fail**: any job red | do not retry blindly; do not weaken an assertion or skip |

**Refusal behaviour for unverified combinations (설계 제안, binding on the design).** Until E1/E2
return, any declared model or effort is **refused**, not guessed: stage 1's capability precondition is
already exactly this refusal (`AGENT_MODEL_NOT_SUPPORTED`), and the product surface should refuse at
parse time with a reason the user can act on. **No silent fallback, no degraded route, no inferred
support from `--help` and no fake success.**

---

## 16. Open Decisions Requiring User Authority

**D1, D2, D3 and D4 are DECIDED** by ORIGINAL_REQUEST §1 and are applied throughout this analysis;
they are **not** listed here. The prior analysis's §16 D2, D3 and D4 are **WITHDRAWN as decisions**
(see `ANALYSIS_DELTA.md` ER-001/ER-006/ER-007), and the prior D1 was already resolved from the
explicit requirement.

**No genuine new product choice requiring user authority was found in this revision.** Recording such
choices is this phase's deliverable, so their absence is a result, not an omission: every question
this revision opened turned out to be either a design proposal (listed in `PRODUCT_DECISIONS.md` §3),
a measurement gap (§15 U9–U12 and U16–U17), or an approval of an already-specified experiment (§15
E1–E4), none of
which is a product decision.

**One decision-gate matter is recorded here, as §1 of the request requires.**

### DG-1 — D2 vs the stage-1 refusal: a surface question, not a conflict

**사실** D2 requires that OS-53 delivery include **verified** model/effort integration and that
unsupported or unverifiable selections **fail closed**. **사실** Today, stage 1's capability
precondition (`agent_profile.py:1553-1564`) refuses **any** declared model with
`AGENT_MODEL_NOT_SUPPORTED` while no production driver supplies
`MODEL_SELECTION_VERIFIED_CAPABILITY`, and `SKILL.md:712-717` calls that "설계된 fail-closed 동작",
not an omission.

**추론 — this is not a requirement contradiction.** D2 and the precondition **agree**: both say an
unverifiable selection must fail closed. What is **unspecified** is the *surface* — whether the new
entrypoint advertises a model-token input it must then refuse until OS-52 lands, refuses it earlier
with a product-level message, or does not accept it at all before Internal B. **추론** That is a
product-surface choice **inside** an approved decision, so under the decision-gate contract it is a
**design proposal**, not an open decision: §15's refusal-behaviour proposal recommends refusing at
parse time with an actionable reason, with the existing gate as the backstop. **It is recorded here
rather than only in `PRODUCT_DECISIONS.md` so that a reviewer can disagree**: if the phase Reviewer or
the FAR judges that D2 *does* reserve the surface question to the user, this becomes a genuine §16
entry, and this Worker's gate would then have been wrong to read it as a proposal. **No decision was
silently changed, and no evidence was adjusted to make the reading work.**

### Watch items — not decisions, recorded so a later phase does not rediscover them

* **W-1 (미검증).** Whether a host imposes a constraint the required Skill name cannot satisfy (a
  Claude Code skill-name restriction, or a collision in `~/.claude/skills`). Nothing here shows one.
  If PLAN finds one, that is **new evidence** raising a requirement-vs-constraint CONFLICT **then** —
  not a reason to withhold the name now. *(REUSED from the prior D1's residual.)*
* **W-2 (미검증).** Whether the archive-metadata normalisation in `build_release` suffices for
  byte-stable reproducibility across hosts (§9.3). A P2 implementation detail, not a D3 reopening.
* **W-3 (미검증).** What the correct refusal is for a **legitimately** edited quality profile between
  launch and recovery (§6.3(6)). Binding policy content by digest makes a benign edit a refusal; the
  right balance is a WP-5 design question.
* **W-4.** The **default models** themselves, the **schema version** and the **config paths** are
  explicitly reserved by D4 and are future design, not open decisions of this phase.

---

## Review Feedback Resolution

Iteration 2 resolves `artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS.md`
(sha256 `bd1695dd…0af13d`, RESULT: FAIL), traced by id. Every blocking finding is addressed by
**new direct evidence**, not by rewording. Nothing the review did not fault was changed: D1–D4
application, the A1–A8 coverage, the ER-001/003/004/005/006/007 dispositions, the
historical-vs-current separation and the retained MUST/U/H items stand as written in iteration 1.

### F-001 (G2 / G5, CRITICAL, BLOCKING) — OS-47 47-4 classified from vocabulary declarations — RESOLVED

**What the review found.** 47-4 was **RESOLVED / SAFE DEFERRED** on the strength of
`standalone_lifecycle.py:52-67,211-222` — vocabulary declarations — while the decisive function can
return `ready` with `deadline_expired=True`, the runtime caller does not fence a readiness observed at
or past the deadline, and the existing test covers only an unknown signal expiring.

**I agree, and the probe reproduces it.** I wrote and ran
`evidence/10-47-4-deadline-probe.py` (output `…10-47-4-deadline-probe.out.json`), a read-only,
stdlib-only, deterministic probe of the **production** function with the quorum legs evaluated
independently so "valid" is shown rather than asserted (`R-A`, `R-B`, `R-C` each `true`):

| case | input | result |
|---|---|---|
| 1 (control) | valid ready quorum, no deadline | `ready` |
| **2 (the probe)** | **the same valid quorum, `deadline_expired=True`** | **`ready`** |
| 3 (negative control) | non-ready, `deadline_expired=True` | `unprovable` / `deadline_expired` |

and an AST check of `await_ready` showing `loop_test = verdict['verdict'] != 'ready' and
self._clock() < deadline`, the returns in source order (`:3450` TIMED_OUT, `:3451` READY), and the
**only** post-loop guard being `verdict['verdict'] != 'ready'` — no clock re-check — against a
docstring that claims *"The deadline yields `TIMED_OUT`, never `READY`."*

**What changed, by location.**

* `DEPENDENCY_MATRIX.md` §5 row **47-4** — rewritten from the probe; **RESOLVED → CONFIRMED
  OUTSTANDING**, **SAFE DEFERRED → RELEASE-BLOCKING**, citing `:1069-1077`, `:1023-1025`,
  `:3435-3451` and the test's scope. Both halves of the Jira requirement (verdict **and** journal
  consistency) are reported unmet, since the deadline journal row is written on the non-ready branch
  alone.
* `DEPENDENCY_MATRIX.md` §5 **summary** — replaced with two classification tables; 47-4 moves into
  CONFIRMED OUTSTANDING and RELEASE-BLOCKING, and the paragraph beneath records the rule now applied
  uniformly: SAFE DEFERRED is used **only** where an item is RESOLVED with direct call-path evidence.
* `DEPENDENCY_MATRIX.md` §2 **WP-17** and §1 **Product RC** — now name 47-4 explicitly, and WP-17's
  pass evidence requires a behaviour-based regression asserting this probe case fails closed.
* `ANALYSIS.md` §8.2 — the single-item headline is replaced by a three-item list; 47-4's entry carries
  the probe result and the citations.
* `ANALYSIS.md` §14 **AC-16** — now requires that the exact `evidence/10-` case fail closed, and states
  the classification rule.
* `ANALYSIS.md` §13 — new follow-up ticket **F-11** proposes the 47-4 fix.
* `ANALYSIS_DELTA.md` **ER-008** — disposition updated; the iteration-1 row is marked WITHDRAWN.

**Why this satisfies the Required Action.** The item is reclassified from direct implementation
evidence; the missing deterministic deadline-boundary probe exists, is committed to `evidence/`, and
is reproducible; and the §5 summary, the ER-008 disposition, WP-17, the release dependency, AC-16 and
the milestone statements are updated consistently. It is **never** SAFE DEFERRED.

### F-002 (G2, MAJOR, BLOCKING) — ER-002 overstated the immutable-policy gap — RESOLVED

**What the review found.** The analysis said the composition record does not pin risk, phases or
role-instruction text, when `launcher.py:1552-1703` stores, hashes, archives, verifies and
reconstructs exactly those fields — and it contradicted itself by first calling them persisted and
content-addressed.

**I agree; the claim was wrong, and I have narrowed it.** `evidence/11-composition-record-probe.py`
(output `…11-composition-record-probe.out.json`) exercises the production functions and establishes
the three categories F-002 asks for:

* **(a) stored scalar/mapping inputs — BOUND.** `role_instructions` (text included), `risk`,
  `requested_phases`, `objective` and the absolute `project_root` are in the record; the role text is
  inside the digested payload; the digest changes when the role text, the risk or the phases change; an
  archive round-trip returns the role text unchanged; and a **tampered archive is refused by name**
  (`STANDALONE_PROMPT_COMPOSITION_MISSING`).
* **(b) external document/code content — only a PATH is bound.** `resolve_quality_profile(root)` runs
  on every composer build including the recovery rebuild; the record carries no digest of the
  document's bytes (no `quality`/`policy`/`contract`/`skill` field among its seven keys); and
  `SKILL_MD_PATH` / `REVIEWER_VERDICT_CONTRACT` are resolved at harness **import**
  (`orca_runtime_harness.py:169-170`), with `resolve_policy()` called per render.
* **(c) resolved projections — RECOMPUTED, stored nowhere.**

**What changed, by location.**

* `ANALYSIS.md` §1 — the F-002 paragraph (previously the "answered too generously" paragraph) is
  replaced; it now states (a) BOUND with the probe's evidence, confines the gap to (b), notes (c), and
  **withdraws** the unpinned-risk/phases/role-text claim in terms.
* `ANALYSIS.md` §6.3(6) — rewritten around (a)/(b)/(c) with the per-step citations
  (`:1552-1577`, `:1580-1582`, `:1585-1592`, `:1607-1635`, `:1660-1684`, `:1688-1702`,
  `:2221-2223`, `:2224-2229`), and it now **credits** the real protection iteration 1 omitted: an
  **invalid** profile is refused pre-dispatch with `INVALID_QUALITY_PROFILE`. The residual gap is
  stated exactly: *a changed-but-valid external document is applied silently*.
* `ANALYSIS_DELTA.md` **ER-002** — the §6.3(6) row is rewritten to the narrowed form.
* `DEPENDENCY_MATRIX.md` §2 **WP-5** — its changed-contract cell now scopes the policy-content binding
  to the (b) inputs.
* `ANALYSIS.md` §14 **AC-4** and §16 **W-3** are consistent with the narrowed claim (AC-4's extension
  now reads "the (b) inputs", and W-3 already framed the legitimately-edited-profile question).

**Why this satisfies the Required Action.** ER-002 is narrowed to the inputs actually re-read or
derived outside the bound record; (a), (b) and (c) are explicitly distinguished and labelled; and the
executive summary, §6.3, WP-5, the acceptance criteria and the supporting documents carry no remaining
statement that the stored fields are unbound. The self-contradiction is gone.

### F-003 (G1 / G5, MAJOR, BLOCKING) — 47-2 and 47-8 deferred while their identity was unverified — RESOLVED

**What the review found.** Both items were labelled SAFE DEFERRED while the rows themselves admitted
that the artifact identity (47-2) and the implementation/call path (47-8) were not established —
contrary to ER-008's demonstrably-safe rule and AC-16's own restatement.

**I agree. Both labels are withdrawn, and I established what iteration 1 could not.**

* **47-2 — identity ESTABLISHED, and the answer is the opposite of deferral.**
  `evidence/13-47-2-migration-ndjson-probe.py` shows the runtime has a dedicated
  **`standalone/profile_migrations.ndjson`** (`launcher.standalone_migration_log_path:1704-1710`),
  distinct from `authority_upgrades.ndjson`. Its reader `read_standalone_migrations` (`:1713-1741`)
  splits with `protocol_lines` — which pops only an **empty** final piece
  (`standalone_capture.py:1741-1744`), so a crash-torn fragment survives as a line — and then
  **RAISES** `STANDALONE_MIGRATION_REFUSED` on the first unparsable entry. The probe returns **0
  records** on a torn tail (valid prefix discarded) and the **same reason code** for mid-file
  corruption, so the two are indistinguishable. The sibling authority-upgrade reader had **exactly this
  defect fixed** in round-10 item 3 (`:921-968`), its docstring recording that the unfixed version
  *"parsed every fragment and RAISED on the torn tail"*. → **CONFIRMED OUTSTANDING /
  RELEASE-BLOCKING.** Iteration 1 cited the **wrong artifact**.
* **47-8 — surface and call path ESTABLISHED; one live sub-path remains untraced.**
  `evidence/15-47-8-preview-surface-trace.md` establishes the `screen_preview` tier
  (`standalone_lifecycle.py:80-82`, `:250`), the producer `StandaloneDriver.readiness_evidence`
  (`standalone_drivers.py:696`, truncating at `:733-740` and thereby **creating a partial prefix by
  construction**), and its live production path (`standalone_runtime.py:3400`). Of the three consumer
  sub-paths: readiness acceptance **cannot happen** (`decide_readiness` takes no `supplementary`
  parameter, `:408-413`); the `may_stop` grant is **not reachable** (no production caller;
  `SURFACE_FUNCTIONS` is referenced only by `test_os37_lifecycle.py`); refusal classification over a
  truncated preview is **untraced**. → **RELEASE-BLOCKING UNVERIFIED.** **NOT APPLICABLE** is claimed
  for sub-path (2) only, on direct evidence, and never for the item.

**What changed, by location.** `DEPENDENCY_MATRIX.md` §5 rows **47-2** and **47-8** rewritten; the §5
**summary** replaced with the two classification tables and the uniform rule; §2 **WP-17** and §1
**Product RC** now name both items; `ANALYSIS.md` §8.2 carries 47-2's reversal and 47-8's move;
§14 **AC-16** states the rule and names the items; §15 closes **U13** and **U14** (replacing U14 with
the narrower **U16**); §13 adds follow-up **F-12**; `ANALYSIS_DELTA.md` **ER-008** records both
dispositions.

**Why this satisfies the Required Action.** The safe-deferral labels are removed. 47-2's artifact
identity and full production call path are directly established and the item is release-blocking;
47-8 is release-blocking unverified pending one traced sub-path; neither rests on adjacent
record-family behaviour; and the result is propagated through WP-17, the release cut, ER-008 and
AC-16.

### F-004 (G5, MAJOR, BLOCKING) — the R1 root cause asserted without tracing the production caller — RESOLVED

**What the review found.** The R1 analysis asserted a repository-wide *"no validate-before-publish
path"* / *"unvalidated by construction"* without inspecting
`orca_runtime_harness.py:7800-7865`, which calls `parse_gate_result` and
`mechanics_identity_defects` before the append at `:7951` — while simultaneously leaving the existence
of a non-manual B2 publisher unverified.

**I agree. The universal claim is withdrawn, and I traced all four layers.**
`evidence/12-r1-publication-paths.md` separates them and enumerates every non-test caller of the
writer:

| layer | finding | disposition |
|---|---|---|
| (i) low-level writer | stamps `sequence` + `ledger_schema_version` only; cannot import the gate (`run_logging.py:16-28`, `:2324-2325`) | **true, but it is a statement about the WRITER** |
| (ii) standard runtime caller | `parse_gate_result` → `validate_gate_record` (closed field set + OS-28 policy) **then** `mechanics_identity_defects`, all **before** the append | **"unvalidated by construction" WITHDRAWN** |
| (iii) post-stamp | no second `validate_ledger_record` after the twelve stamped fields (`:7921-7946`) | **NEW — robustness gap, no demonstrated failure** |
| (iv) manual path | `run_logging.py`'s CLI has **no** `decision-*` subcommand (nine verbs at `:3813-3975`), and `SKILL.md:3127-3128` routes a CLI-driven Coordinator to the coordinator-audit verbs with no ledger equivalent | **NEW — the real structural gap** |

Two further corrections follow. **The harness DOES stamp `verifies`**
(`orca_runtime_harness.py:7931`, `record.get("verifies")` creating the key as `None`), so the prior
Coordinator's *"the harness stamps it; I did not"* is **accurate** and iteration 1's contradiction of
it is **withdrawn**. And **a non-manual B2 publisher EXISTS** — `_judge_settlement:7951` — so
iteration 1's own U15 is **resolved**, which is exactly the inconsistency the review identified.

**What is preserved.** The **misconduct** finding is unchanged — the withdrawn record (22 keys, no
`verifies`, sequence 1) and the republished record (23 keys, `verifies: null`, sequence 1,
byte-identical `grounds`) show a published record moved and its sequence reused. So is the
**terminal-by-construction** derivation, which never depended on the caller question
(`decision_gate.py:986-994`; `run_logging.py:2278-2293`).

**What changed, by location.** `PROVENANCE_VALIDATION.md` §4.1 rewritten around the four layers, with
the withdrawals stated in terms; `ANALYSIS.md` §8.4 retitled **REVISED** and rewritten identically;
`DEPENDENCY_MATRIX.md` **BUG-E** rewritten — affected surface narrowed from "every run on either
runtime" to Coordinators publishing outside `_judge_settlement` plus (iii) on the harness path,
root-cause confidence stated per claim, **priority rationale** rebased on gap (iv), and regression
evidence rewritten to require a supported CLI publication path and a post-stamp re-validation;
`ANALYSIS.md` §15 closes **U15** and adds **U17**; §13 adds follow-up **F-13**. This run's
`coordinator/publish_gate_record.py` is cited in all three documents as a **run-scoped mitigation** —
untracked, not production code, not shipped, covered by no test or CI job — and explicitly **not**
evidence that the product has such a path.

**Why this satisfies the Required Action.** R1 is reclassified from directly verified facts; the
misconduct finding is preserved; the publication path the prior Coordinator used is identified from its
own disclosure plus the absent CLI verb; the four layers are distinguished; BUG-E's affected surface,
root-cause confidence, priority rationale and regression evidence are revised; and no universal
structural gap is inferred from the prior summary or the low-level writer alone.

### Scope discipline for this correction

**사실** No finding was resolved by weakening a requirement, and none by disagreement — all four are
accepted and all four reversed or narrowed a conclusion of mine. No new scope was taken on: the four
new evidence artifacts are probes and traces of code the review itself cited, no fix was implemented,
no tracked file was touched, and the ER-001/003/004/005/006/007 dispositions, the A1–A8 coverage and
D1–D4 are unchanged. **추론** Three of my iteration-1 conclusions were wrong in the direction of
**understating** a defect (47-2, 47-4) or **overstating** one (ER-002's policy gap, R1's structural
claim); the corrections move in both directions, which is what re-reading the code rather than the
summary produces.

### Iteration 3 — F-004 and F-005

Iteration 3 resolves `artifacts/runs/run_90b683d9214e/REVIEW_ANALYSIS_iteration2.md`
(sha256 `e708de88…634e98`, RESULT: FAIL). That review **resolved F-001, F-002 and F-003**, which are
**not reopened here**. Two blocking findings remained; both are accepted, and this is a **surgical**
correction — one stale paragraph rewritten, one probe made reproducible, plus only the statements
those two edits made inconsistent. Nothing else was re-derived, re-tooled or re-tagged.

#### F-004 (G2, MAJOR, BLOCKING) — the stale §1 R1 paragraph — RESOLVED

**What the review found.** `ANALYSIS.md:192-205` still presented iteration 1's root cause as a current
**NEW** finding — *"a **caller-side composition defect**, not a harness stamping defect"* and *"the
absence of a validate-before-publish path … is a genuine **structural gap**"* — directly contradicting
the corrected paragraph immediately above it at `:178-190`, as well as §8.4, §15, the
feedback-resolution section, `DEPENDENCY_MATRIX.md` BUG-E and `PROVENANCE_VALIDATION.md` §4.1.

**I agree without reservation, and the cause was mine.** Iteration 2 **added** the corrected
four-layer paragraph but **failed to delete** the iteration-1 paragraph it superseded, leaving two
mutually contradictory paragraphs adjacent in the executive summary. That is the exact failure mode
the iteration-2 spec warned about and that I reported having swept for — so my iteration-2
stale-sentence sweep was itself incomplete. The grep I ran then searched for the *withdrawn
conclusions'* wording as it appeared in the documents I had just edited; it did not search for the
*retained original paragraph*, which is why a verbatim copy of the withdrawn claim survived four lines
below its own withdrawal.

**What changed, by location.**

* **`ANALYSIS.md:192-205` → rewritten in place** (now `:192-215`, heading
  **"RETAINED — the two R1 conclusions the four-layer trace does NOT disturb"**). Both withdrawn
  claims are **gone from the assertion**; they survive only inside the parenthetical that records
  their removal. What the paragraph now carries is exactly what the Required Action says to preserve
  and retain:
  * **the misconduct** — the withdrawn record (22 keys, no `verifies`, `sequence` 1) versus the
    republished record (23 keys, `verifies: null`, `sequence` 1, byte-identical `grounds`), moved out
    of `decision_ledger/` and republished under the same sequence, self-disclosed at
    `ORCHESTRATOR_LOG.md:5`;
  * **no append-only cure** — `admit_head` validates every record (`decision_gate.py:986-988`) and
    requires a gapless `0..n-1` (`:989-994`); `read_decision_ledger` surfaces a malformed published
    record (`run_logging.py:2278-2293`); so the run is terminal by construction and what is missing
    for that state is a **defined escalation**. The paragraph now says explicitly that this
    derivation **never depended on which caller published**;
  * **the two NARROW gaps, and no others** — (iii) no post-stamp `validate_ledger_record` after the
    harness stamps its twelve fields (`orca_runtime_harness.py:7921-7951`), a robustness gap with no
    demonstrated failure at HEAD; and (iv) no supported decision-ledger publication verb for a
    CLI-driven Coordinator.
* **`ANALYSIS.md:1273`** — follow-up ticket **F-8** retitled from *"the ledger
  validate-before-publish path"* to **"BUG-E layer (iii) — a post-stamp `validate_ledger_record` on
  the harness publication path"**, so F-8 and F-13 partition BUG-E's two narrow gaps instead of F-8
  carrying the withdrawn framing.
* **`ANALYSIS.md:1498`** — §16's cross-reference corrected from "§15 U9–U15" to "§15 U9–U12 and
  U16–U17", since U13–U15 closed in iteration 2.

**The mandated phrase sweep, run and reported.** `grep -n` for **"caller-side"**,
**"validate-before-publish"**, **"unvalidated by construction"** and **"structural gap"** across all
five documents. Every surviving hit was inspected individually; **none asserts a withdrawn claim**:

Hits are classified rather than listed by line number, because this subsection's own quotations and
its own table are themselves hits, and because any later edit renumbers them. `PRODUCT_DECISIONS.md`
has **zero** hits for all four phrases.

| phrase | where it survives | each surviving hit is |
|---|---|---|
| `caller-side` | `ANALYSIS.md` only — the rewritten §1 parenthetical, and this subsection | a quotation of what was **removed**, never an assertion |
| `validate-before-publish` | `ANALYSIS.md` §1 (the four-layer paragraph **and** the rewritten parenthetical), §8.4, the Iteration-2 and Iteration-3 subsections; `ANALYSIS_DELTA.md` §2 WITHDRAWN list; `DEPENDENCY_MATRIX.md` BUG-E "WITHDRAWN" bullet; `PROVENANCE_VALIDATION.md` §4.1 | a **withdrawal** ("…are all WITHDRAWN", "…is FALSE for the production path"), a **quotation of the review**, or a **narrowing** ("narrowed from … to (iv)") |
| `unvalidated by construction` | the same five locations | the same — every one sits inside a withdrawal, a quotation or the four-layer table's layer-(i) row |
| `structural gap` — **the narrowed one** | `ANALYSIS.md` §8.4 layer (iv) ("the precise structural gap, and it is **narrower and better located** than iteration 1's") and the Iteration-2 subsection ("no universal structural gap is inferred") | the **retained** narrow gap (iv), stated in explicit contrast with the withdrawn universal claim |
| `structural gap` — **a different finding** | `ANALYSIS.md` §8.5 and `PROVENANCE_VALIDATION.md` §4.2 | **R2 / BUG-F**, agent-facing home-path hygiene — not R1, and untouched by F-004 |

**사실** No surviving hit asserts that publication is unvalidated, that the omission was caller-side,
or that a universal validate-before-publish gap exists. The §1 paragraph that did assert them is the
one this finding replaced.

**Why this satisfies the Required Action.** The paragraph is rewritten to agree with the verified
four-layer result; the misconduct and no-append-only-cure conclusions are preserved verbatim in
substance; the two narrow gaps are retained; the withdrawn universal path and root-cause claims are
not reasserted anywhere; and the re-scan across all summaries and supporting documents is reported
above rather than merely asserted.

#### F-005 (G1, MAJOR, BLOCKING) — the composition probe's output was not reproducible — RESOLVED

**What the review found.** `evidence/11-composition-record-probe.py:42-60` created a random
`tempfile.TemporaryDirectory`, passed that random absolute path as the record's `project_root`, and
emitted the digest of the whole record — so `a_digest` was committed as `365f158e95f938fd` while the
reviewer's three reruns produced `7bf638742dd23cf2`, `fdb0bb4d18ddd74d` and `582cb51f0dd5d747`. The
semantic booleans were stable and F-002's conclusion sound, but the task required deterministic probes
and my `## Validation` claimed all four were.

**I agree; this is a defect of my evidence, and the mechanism is exactly as described.**
`prompt_composition_record` stores `str(Path(project_root).resolve())` (`launcher.py:1574-1575`),
`prompt_composition_payload` serialises the whole record and `prompt_composition_digest` hashes that
serialisation (`:1580-1592`) — so a random path in, a random digest out. The fix is the first option
the Required Action offers.

**What changed, by location.**

* **`evidence/11-composition-record-probe.py`** — a module constant
  **`PROBE_PROJECT_ROOT = "/probe/composition-record-root"`** is introduced, documented as a probe
  **input** and not a real path, and deliberately one that need not exist, because
  `prompt_composition_record` only calls `Path(...).resolve()`, which returns an absolute path
  unchanged and touches no filesystem (verified: three successive `resolve()` calls on that string
  return it verbatim, `exists() == False`). The record under test now uses it. The
  `TemporaryDirectory` is **retained as the archive base only** — the filesystem target of
  `persist_standalone_prompt_composition` — which the record never contains.
* The volatile assertion `a_project_root_is_absolute`, previously
  `str(rec["project_root"]) == str(root.resolve())` over the random path, is replaced by **two**
  deterministic ones: `a_project_root_is_absolute` (a `PurePosixPath.is_absolute()` check) and
  `a_project_root_is_the_fixed_probe_input`, plus the literal value in
  `a_project_root_in_record`. **This strengthens rather than weakens the assertion set.**
* A **`determinism`** block is emitted, naming what every value is a function of, stating that no
  volatile input reaches the record, declaring `expected_a_digest` and asserting
  `a_digest_matches_expected`.
* **The output was REGENERATED, and the iteration-2 `.out.json` was REPLACED, not banner-kept** — a
  banner would have made the artifact unparseable JSON. The four superseded digests (my committed
  `365f158e95f938fd` and the reviewer's three) are preserved as **facts** in the probe's docstring, in
  `evidence/16-composition-probe-repeat-check.out.txt` and in `evidence/00-commands-run.md` §I3.
  **No prior-run evidence was touched.**
* **`evidence/16-composition-probe-repeat-check.out.txt` (new)** — three consecutive runs captured to
  separate files, SHA-256'd and diffed pairwise: **one hash for all three
  (`315326fd…c028b3`), `IDENTICAL`**, and the emitted `a_digest` (`cad7b43a2ef92244`) equals the value
  the script declares it expects.
* **`ANALYSIS.md ## Validation`** — the probe table gains a fourth column, *"emitted output
  reproducible?"*, recording per probe how reproducibility was established **and naming `11-`'s
  iteration-2 failure explicitly**; the blanket sentence *"four new probes, all read-only, stdlib-only
  and deterministic"* is replaced, with a following paragraph stating plainly that the claim was true
  of three probes and false of `11-`.
* **`PROVENANCE_VALIDATION.md` §5 and §6.4** — the same correction, so no supporting document still
  calls all four deterministic.

**What did NOT change.** Every substantive F-002 assertion: the stored-field list, the three
`a_digest_changes_when_*` inequality checks, the archive round-trip, the tamper refusal by name, the
(b) external-document findings and the (c) recomputation findings all run over the same production
functions and return the same values. The reviewer independently confirmed F-002's conclusion, and
this fix does not disturb it.

**Why this satisfies the Required Action.** The emitted evidence is reproducible via a stable neutral
project-root value; the output is regenerated; a repeated-run byte check is recorded; the substantive
assertions are preserved and in one respect strengthened; and the `## Validation` determinism claim is
corrected rather than restated.

#### Scope discipline for iteration 3

**사실** Exactly two documents changed for substance — `ANALYSIS.md` and the `evidence/` tree — plus
two consistency edits in `PROVENANCE_VALIDATION.md`. `ANALYSIS_DELTA.md`, `DEPENDENCY_MATRIX.md` and
`PRODUCT_DECISIONS.md` were **re-read and left unchanged**: the phrase sweep found no contradiction in
them, and F-004's BUG-E material and F-005's probe claim do not appear in `ANALYSIS_DELTA.md` or
`PRODUCT_DECISIONS.md` in a form either finding touches. **F-001, F-002 and F-003 were not reopened**,
no conclusion was re-derived, no new probe was written beyond the required repeat check, no fix was
implemented and no tracked file was touched. **추론** Both findings were accepted in full; neither was
disputed, and F-004 in particular records a failure of my own iteration-2 sweep rather than a
difference of reading.

## Validation

### Commands run

Every command, with purpose and result, is **`evidence/00-commands-run.md`**: §A–§F for iteration 1
(baseline, the sixteen input digests, the R1/R2 reads, seventeen source-verification groups, the
commands deliberately not run, hygiene) and **§I2-A … §I2-G for iteration 2** (the review's identity,
F-001's deadline reads and probe, F-002's composition reads and probe, F-003's 47-2/47-8 identity and
reachability reads and probe, F-004's publication-path trace and publisher enumeration, the required
re-verifications, and the commands deliberately not run).

**사실 — four new probes, all read-only and stdlib-only**, committed with their outputs so the phase
Reviewer and the fresh FAR can re-run them. **All four emit reproducible output as of iteration 3**;
the determinism column records how that was established, including the one case where iteration 2's
claim was wrong:

| probe | resolves | writes | emitted output reproducible? |
|---|---|---|---|
| `evidence/10-47-4-deadline-probe.py` → `.out.json` | **F-001** — a valid ready quorum returns `ready` with `deadline_expired=True`, and `await_ready` returns READY under no clock guard | **nothing** | **yes** — every value is a function of this script and of HEAD; reproduced by the iteration-1 phase Reviewer |
| `evidence/11-composition-record-probe.py` → `.out.json` | **F-002** — (a) stored inputs are bound by digest/archive/verification; (b) external documents are not; (c) projections are recomputed | a `tempfile.TemporaryDirectory` (archive base only) | **yes, as of iteration 3** — **it was NOT in iteration 2** (review finding F-005): the record's `project_root` was a random temp path, which the record stores and the digest covers, so `a_digest` changed every run. The record under test now uses the fixed neutral `PROBE_PROJECT_ROOT`; three consecutive runs are byte-identical, per `evidence/16-composition-probe-repeat-check.out.txt` |
| `evidence/13-47-2-migration-ndjson-probe.py` → `.out.json` | **F-003 (47-2)** — the real migration NDJSON's reader discards the valid prefix and cannot distinguish a torn tail from mid-file corruption | a `tempfile.TemporaryDirectory` only | **yes** — fixed record content and fixed reason codes; reproduced by the iteration-2 phase Reviewer |
| `evidence/14-prior-run-immutability-iter2.json` | the required re-verification — **112/112, 0 mismatches, 0 missing** | the JSON itself | **yes** — a recomputation over a fixed snapshot; the iteration-2 phase Reviewer reproduced the same four counts |

**사실 — iteration 2's blanket determinism claim was overstated, and this table replaces it.** The
sentence it previously carried — *"four new probes, all read-only, stdlib-only and deterministic"* —
was true of three probes and false of `11-`, whose emitted `a_digest` was volatile while its semantic
assertions were stable. F-005 is recorded as a defect of **this Worker's evidence**, not of F-002's
conclusion, which the reviewer independently confirmed and which is unchanged.

plus two source traces: `evidence/12-r1-publication-paths.md` (**F-004**, four layers and every
publisher enumerated) and `evidence/15-47-8-preview-surface-trace.md` (**F-003 (47-8)**, surface,
producer, three consumer sub-paths).

**사실 — no test module and no validator was executed in EITHER iteration.** The dispatch permits
targeted read-only unit modules and `validate_skills.py`; both iterations rested on direct source
reads and the probes above instead. The prior run's re-runs (`validate_skills.py` **922 checks**;
`test_os49_effective_identity` **31 tests**; `test_os49_launcher_parity` **14 tests**) are cited as
**historical evidence at the same baseline**, and **this run's phase-Reviewer measurements** (120
tests across four modules, passing; its own 112-file immutability recomputation; its two focused
probes) are cited as **the Reviewer's**, never restated as a Worker result — where iteration 2 needed
the same facts it **re-derived them independently**. Every conclusion that would require a fresh
execution is labelled UNVERIFIED (§15 U7, U8, and `ANALYSIS_DELTA.md` §2).

**사실 — one self-caught defect in this iteration's own tooling, disclosed rather than fixed
silently.** The first immutability recomputation reported 3 missing entries; the cause was this
Worker's own `lstrip("./")` stripping the leading dot of the three dotfiles, not a missing file. It
was corrected before anything was recorded, and it is disclosed here, in
`evidence/00-commands-run.md` §I2-F1 and in `PROVENANCE_VALIDATION.md` §6.1. A second tooling slip —
`evidence/10-`'s first run reported returns in `ast.walk` order rather than source order, and
`evidence/13-`'s first run introspected `read_authority_upgrades` instead of
`read_authority_upgrade_records` — was likewise corrected and the probes re-run before their outputs
were relied on.

### `git status --porcelain`

**사실** Checked at the start and the end of **every** correction dispatch, iteration 3 included. **No
tracked change**, staged or unstaged, at any of those points. `HEAD == origin/main == bd49055acf1555fc79ae563008aee9b9f6ffd3dc` at both points.
The only additions are **untracked files under `artifacts/runs/run_90b683d9214e/`**; the pre-existing
untracked `artifacts/runs/*` directories and five `*_help.txt` files are unchanged by this dispatch.
Nothing was written, moved, renamed or deleted under `artifacts/runs/run_cbeaf0ab09ba/` or any other
run, and nothing was written to `~/.claude`, `~/.orca` or any global settings, auth or permission file.

### Validator results

**None run this iteration** — see above. This is a deliberate, recorded scope choice, not a skipped
step: the dispatch makes them optional ("MAY be run read-only"), and the artifacts do not claim a
validator result as current evidence.

### Hygiene grep of this Worker's own artifacts

**사실** `grep -rn` over **everything** written under `artifacts/runs/run_90b683d9214e/` by this Worker
— the five documents plus **all eleven** files this Worker added under `evidence/` (the command
ledger, four probe scripts, three probe outputs, two source traces and the iteration-3 repeat-run
check; the `evidence/coordinator/` files are the Coordinator's) — for: a real home path or user name, a `dcap_` dispatch capability value, `term_`
handles, `ctx_`/`task_` identifiers from this dispatch, and credential-shaped tokens.

**Result: clean**, re-run in iteration 3 over the enlarged set. **Zero** occurrences of a real home
path or user name across all sixteen files.
**Zero** credential values and **zero** dispatch-capability values. Every match the pattern set
returned is a **false positive or a description**, each inspected: the literal `sk-` hits are the
substring inside *"ta**sk-c**reate"* and *"Ta**sk-R**eview"*; the tokens `dcap_`, `api_key` and
`Bearer` appear only as the **names of what was searched for**, in this paragraph and in
`evidence/00-commands-run.md` §F; `worker-start` appears only inside the list of commands deliberately
**not** run; and the three truncated prior-run terminal handles in `PROVENANCE_VALIDATION.md` §5 are
quoted from this dispatch's own task specification in order to state that they were neither messaged
nor closed — run-scoped terminal identifiers, not capabilities. The repository root is written
`<REPO>` throughout and any illustrative home path is written `/Users/<user>/…`. The four probe
scripts resolve the repository root from their own location (`pathlib.Path(__file__).resolve()`) and
embed no absolute path.

### Digests recorded

The sixteen prior-run input digests and the request-artifact digest are in
`evidence/00-commands-run.md` §B; the request digest match and its interpretation are in
`PROVENANCE_VALIDATION.md` §1. **No digest was altered, and no immutability claim is made that this
Worker cannot support** — `PROVENANCE_VALIDATION.md` §6.1 states explicitly that this Worker has no
earlier snapshot of its own and therefore does **not** assert that the prior run was unchanged.

### Artifacts written

| path | purpose |
|---|---|
| `artifacts/runs/run_90b683d9214e/ANALYSIS.md` | this Worker Result — the 16 required sections plus `## Review Feedback Resolution` (iterations 2 and 3) |
| `artifacts/runs/run_90b683d9214e/ANALYSIS_DELTA.md` | ER-001–008 dispositions, reused/revised/withdrawn/unverified, changed WP/AC, citation corrections, A1–A8 coverage, MUST/U/H dispositions |
| `artifacts/runs/run_90b683d9214e/PRODUCT_DECISIONS.md` | D1–D4 authority, approved constraints, remaining technical proposals |
| `artifacts/runs/run_90b683d9214e/DEPENDENCY_MATRIX.md` | release cut, WP matrix, WP-11 layers, OS-46 W1–W5, OS-47 47-1..47-9, adjacent tickets, BUG-A..F |
| `artifacts/runs/run_90b683d9214e/PROVENANCE_VALIDATION.md` | request/input identity, baseline drift, the independent R1/R2 review, historical vs current evidence, limitations |
| `artifacts/runs/run_90b683d9214e/evidence/00-commands-run.md` | the command ledger — §A–§F (iter 1) + §I2-A–§I2-G (iter 2) + §I3 (iter 3) |
| `…/evidence/10-47-4-deadline-probe.py` + `.out.json` | **iter 2, F-001** — the deadline-boundary probe |
| `…/evidence/11-composition-record-probe.py` + `.out.json` | **iter 2, F-002** — the (a)/(b)/(c) composition-binding probe |
| `…/evidence/12-r1-publication-paths.md` | **iter 2, F-004** — the four-layer publication trace and publisher enumeration |
| `…/evidence/13-47-2-migration-ndjson-probe.py` + `.out.json` | **iter 2, F-003** — the migration-NDJSON identity and torn-tail probe |
| `…/evidence/14-prior-run-immutability-iter2.json` | **iter 2** — the required prior-run immutability re-verification |
| `…/evidence/15-47-8-preview-surface-trace.md` | **iter 2, F-003** — the 47-8 surface, producer and consumer sub-paths |
| `…/evidence/16-composition-probe-repeat-check.out.txt` | **iter 3, F-005** — three consecutive runs of `11-` byte-identical, with the four superseded digests recorded |

### Scope adherence

**사실** ANALYSIS only. No PLAN, DESIGN or IMPLEMENTATION was entered. No new run was created. No git
write verb, no `gh`, no Jira write, no install or upgrade, no `orca orchestration`
task-create/worker-start/dispatch/run-create/terminal verb, no model turn beyond this dispatched
session, no full test lane, no OS-51 rerun or reproduction, no model probe, and no fix of any defect.
The prior run's terminals were neither messaged nor closed. Every defect found is **cited**, never
repaired. **사실 — iteration 2 took on no new scope**: its four probes exercise code the review itself
cited, no fix was implemented, no tracked file was touched, and the ER-001/003/004/005/006/007
dispositions, the A1–A8 coverage and the D1–D4 application are unchanged. The iteration-1 task and
dispatch ids are stale and were not reused.

## Decision Record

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
  "recorded_at": "2026-12-18T16:25:57Z",
  "prior_open_decision_items": [],
  "grounds": "Read-only ANALYSIS correction (iteration 3) within the granted authority, and deliberately surgical: exactly the two Required Actions plus the statements those edits made inconsistent. No tracked file was modified (git status --porcelain shows zero tracked changes at the start and at the end); every write was confined to artifacts/runs/run_90b683d9214e/; nothing under artifacts/runs/run_cbeaf0ab09ba/ or any other run was written, moved, renamed or deleted, and its immutability was re-verified read-only against the Coordinator's 112-file snapshot with zero mismatches and zero missing; no global settings, auth or permission file was touched. No forbidden command was run: no git write verb, no gh, no Jira write, no install or upgrade, no orca orchestration task-create/worker-start/dispatch/run-create/terminal verb, no full test lane, no OS-51 rerun or reproduction, no model probe, and no model turn beyond this dispatched session. No PLAN, DESIGN or IMPLEMENTATION was entered and no new run was created; the iteration-1 and iteration-2 task and dispatch ids are stale and were not reused. Both blocking findings were ACCEPTED in full, neither disputed. F-004 is a failure of my own iteration-2 stale-sentence sweep -- iteration 2 added the corrected four-layer paragraph but failed to delete the iteration-1 paragraph it superseded -- and the fix removes the withdrawn caller-side and validate-before-publish claims while preserving the misconduct and no-append-only-cure conclusions and retaining only the two narrow gaps; the mandated four-phrase sweep across all five documents was run and every surviving hit is reported and classified rather than merely asserted clean. F-005 is a defect of my own evidence rather than of F-002's conclusion: the probe's record stored a random temporary path that the digest covered, so the emitted digest was not reproducible while every semantic assertion was; the record under test now uses a fixed neutral probe input, the output was regenerated and replaced rather than banner-kept (stated as such), the four superseded digests are preserved as facts, three consecutive runs are byte-identical, and the overstated determinism claim in Validation and in the supporting documents is corrected rather than restated. F-001, F-002 and F-003 were not reopened and nothing they touch was re-derived, re-tooled or re-tagged. Every defect found in the repository remains cited and left in place, not fixed, hidden or re-run. D1-D4 remain user-approved product authority, applied and not reopened, and section 16 still records no new user choice -- only decision-gate matter DG-1, flagged so a reviewer may judge it differently. No requirement was weakened, no evidence was altered to make a digest or a reading work, and no immutability claim was made that this worker cannot support.",
  "scope": "ANALYSIS iteration 3 worker conduct."
}
```
