# Worker Result

STATUS: COMPLETE
DECISION_GATE_STATE: CLEAR

## Request Summary

OS-53 ANALYSIS (ANALYSIS phase only; PLAN/DESIGN/IMPLEMENTATION are explicitly out of scope and were not
entered). The request (`artifacts/runs/run_cbeaf0ab09ba/ORIGINAL_REQUEST.md`, read in full) asks for an
evidence-based analysis of what it would take to turn this repository's Orca-extension Skill into an
**independent AI software-development orchestration Skill** named `worker-reviewer-orchestration`, installable
and runnable on a machine with no Orca Desktop, CLI, Server, runtime or built-in guide, with
`/worker-reviewer-orchestration worker=Fable reviewer=gpt-6-astra-High <request>` as the user interface and
**standalone as the default execution mode (no `runtime=standalone` required)**. The existing Orca Skill is
retained as a transition-period compatibility path; removal, repository rename and run migration are out of scope.

Deliverables: the eight analysis areas A1–A8 (§5 of the request), the sixteen sections below, and an explicit
statement of what still requires user authority. Baseline: `main` @ `bd49055acf1555fc79ae563008aee9b9f6ffd3dc`,
verified at the start of this dispatch; tracked tree clean.

**Evidence tags.** Every major conclusion below carries one of the five required tags, used literally:
**사실** (verified in code/docs with a `path:line` citation at HEAD `bd49055`), **추론** (inference from
verified facts), **가설** (hypothesis, not yet verified), **설계 제안** (design proposal, not a decision),
**미검증** (explicitly unverified). A tag applies to the sentence or bullet it opens.

---

## 1. Executive Summary

**사실 — The engine is already runtime-neutral; the product is not.** The deterministic workflow engine, the
OS-37/48 standalone PTY runtime, the decision gate, the quality/agent profiles, the artifact identity rules
and the recovery/watchdog machinery are 55 Python modules reachable from the shipped entrypoint
(`evidence/10-import-closure-installed-skill.json`), of which **41 are the engine package**, **none import a
third-party package except `langgraph`** (3 modules), and **every single import of `orca_runtime_harness` or
`orca_adapter` is a deferred, function-level import** (`launcher.py:2904-2917`, `orca_adapter.py`,
`fake_adapter.py`). `standalone_env.py:63-66,105-133,248-257` goes further than neutrality: it *removes* every
PATH directory holding an `orca` binary from the child environment and **raises** if the child can still
resolve `orca`. The Orca coupling that blocks OS-53 is therefore **not in the engine**.

**사실 — The blocking coupling is in the Coordinator layer, the packaging layer and the docs.** The word
`standalone` appears **zero times** in `orca-worker-reviewer-orchestration/SKILL.md` (3257 lines), **zero
times** in `README.md`, and **zero times** in `INSTALL.md` (evidence D4). `SKILL.md:45-74` instead *mandates*
real Orca orchestration state and the loading of Orca's version-matched `orchestration` / `orca-cli` guides,
and `SKILL.md:72-77` fails closed with `REASON: ORCA_ORCHESTRATION_UNAVAILABLE` when they are absent.
`SKILL.md:116-151` defines the runtime parameters and has **no `runtime=` axis at all**. So the shipped
product's *instruction set* does not know the standalone runtime exists; `--adapter standalone` is reachable
only by a direct CLI invocation that no Skill prose, README or INSTALL step ever names.
**추론 — but "blocking" means two different things here, and §3 now keeps them apart.** The Coordinator
prompt's Orca mandate is a **class-1** runtime dependency (it executes `orca`). The packaging and validator
couplings are **class 4** — name-bound, and they execute to completion with no Orca installed
(`validate_skills.py` passed 922 checks on this host with no Orca call). Both block the *product*; only the
first is an *Orca-removal* problem. Iteration 1 conflated them; §3.0 states the corrected rule.

**추론 — OS-53 is therefore NOT "an adapter addition plus a rename".** The engine is reusable essentially
unchanged, but five things that do not exist today must be built: (a) a runtime-neutral Coordinator contract
(a new `SKILL.md`) whose default execution path is standalone; (b) **role-aware driver/profile selection**,
which today is structurally impossible — `StandaloneRuntime.__init__` takes exactly one `profile`
(`standalone_runtime.py:4081-4095`) and hands it to every session; (c) **enforcement of the categorical
Worker/Reviewer independence rule on the standalone door**, which has no invocation site there at all today
(§7.3a) even though `agent_profile.py:1200-1207` declares the rule applies *"on both runtimes"*; (d) a
packaging/validator contract that is not hard-wired to exactly two Skill names (`release_manifest.py:11-15`,
`validate_skills.py:35-39`); and (e) model **verification** for the standalone path, which
`docs/OS-14-claude-driver-design.md:2064-2074` records as **absent** and which OS-14's approved recommendation
deliberately declined to add there.

**사실 — and (c) is the release gate, not a sequencing preference.** `agent_profile.py:1283-1286` returns
`ADMISSION_REFUSED` / `WORKER_REVIEWER_MUST_DIFFER` for a same-command pair carrying no model, which is exactly
what today's single-profile standalone run is; and `launcher.py:3011-3014` states that *"Every validation the
Coordinator's door applies must also land here or the shipped launcher becomes a weaker entrance into the same
runtime."* **추론** So a "single-profile MVP" or a selection-without-verification release is not a user-
selectable path at MEDIUM/HIGH risk — it is a run the repository's own rule refuses. The compliant MVP is
**cross-command** role-aware routing, which Row 1 of the rule (`:1276-1277`) admits with **no** model
verification at all; same-command two-model pairs are the part that waits for OS-52. (§7.3a, §14 AC-11.)
**사실 — and the gate is evaluated in TWO STAGES; timing is a property of the stage, not of the state name**
(corrected in iteration 4). `effective_identity_admission` is pure over
`(command, model, model_evidence_state)`, so it returns `independent` at both `:1276-1277` (declaration) and
`:1291-1298` (after verification), and `refused` at both `:1280-1286`/`:1300-1309` (declaration) and
`:1293-1297`/`:1311-1313` (after verification). **Stage 1** — declaration evaluation — is decided before any
Run, session or agent process exists, and `agent_profile.py:1240-1241`'s *"whenever the declaration alone
settles it"* is what scopes that guarantee to it. **Stage 2** — pre-delivery re-evaluation of a `pending` pair —
happens only after both pre-work sessions exist, as its contract requires, and guarantees only that **no task
is delivered** until the pair is admitted (`SKILL.md:743-753`). **사실 — and stage 1 opens with a capability
precondition** (corrected in iteration 5): `validate_effective_identity:1553-1564` refuses *any* required
declared model with `AGENT_MODEL_NOT_SUPPORTED` **before** the admission rule is called, whenever the run
carries no `MODEL_SELECTION_VERIFIED_CAPABILITY` — and **no production driver supplies one** today
(`select_and_verify` is defined only in test modules and `fake_adapter.py:282`; `SKILL.md:712-717`). So a
pre-OS-52 declared model is refused at declaration and never becomes `pending`. §7.3b derives all of this;
MUST-6, AC-11, WP-4a/WP-4b/WP-13 and D2 state it the same way.

**사실 — Model *selection* and model *verification* are different problems, and the standalone side has
neither** (the distinction the review asked be retained unchanged — N-002)**.** `StandaloneProfile` cannot express a model at all: the `model_selector` field was **removed** in
OS-49 review M4 and its absence is locked by a test (`standalone_profile.py:580-589`). The whole
`model_selection_*` vocabulary exists only on the Orca path — grep over the engine finds it in `launcher.py`,
`pause_store.py`, `orca_adapter.py`, `contracts.py`, `fake_adapter.py`, `agent_profile.py`,
`orca_runtime_harness.py` and `validate_skills.py`, and in **no `standalone_*` module** (evidence D6).
Meanwhile `agent_profile.py:103,248-258` *already* supports per-role `{command, model}` blocks at `version: 2`
— on the Orca path only. The user-facing names (`Fable`, `Opus`, `Sonnet`, `Haiku`,
`gpt-6-astra-Low..Ultra`) are **requirements, not verified installed model ids**: nothing in this repository
resolves them, and this analysis ran no model probe.

**사실 — Three verified prompt/contract defects would be inherited by a naive port.** (i) `dispatch_context`
hands the reviewer `drill_down=(str(PROJECT_ROOT),)` (`orca_runtime_harness.py:1821`), and `PROJECT_ROOT` is
the *orca-skills repository root* in the repository layout (`:131`) — so `--project-root` reaches the quality
profile (`launcher.py:2222-2228`) but **not** the reviewer's drill-down target. (ii) The standalone prompt
tells the Worker to write `WORKER.md` and the Reviewer `REVIEW.md` "in the working directory"
(`launcher.py:2259,2268,2278`) while the same prompt's own artifact contract names
`artifacts/runs/<run_id>/<PHASE>.md` / `REVIEW_<PHASE>.md` (`artifact_identity.py:127-160`,
`task_context.py:297-336`) — two artifact contracts in one prompt, and **nothing in production reads either
file**. (iii) `build_standalone_prompt_composer` never passes `findings=` or `evidence=` to `dispatch_context`
(`launcher.py:2238-2245`), so a standalone correction Worker receives **no structured reviewer findings**, no
`approved_baseline` and no previous-finding resolutions — only the sentence "they are recorded in REVIEW.md".

**사실 — Operational safety is in better shape than the gaps suggest, but one documented hole is load-bearing
for an MVP.** `discover`/`resume` (durable pause, OS-31), `resume --cancel/--abandon`, `watchdog once|run|status`
and one-shot `recover` all exist and all accept `--adapter standalone` with a digest-bound profile
(`launcher.py:3525-3578, 3909-3980`). But `docs/conformance/OS37_CONFORMANCE.md:194-197` states plainly:
**"A standalone deployment without the pinned LangGraph runtime gets no recovery."** And the same document
records **"A fully green TERMINAL STATUS for the Orca-free workflow — not established"**, and
`post_ready_delivery` real-CLI behaviour as **not established** (DR-9).

**사실 — The three separate defects the request names must be cited, not fixed, and one of them is
confirmed here.** Main CI at `bd49055` is failing (OS-51, actions run 41474604544) — not touched. The
Decision Policy/Gate `explicit_user_authority` mismatch is **confirmed by direct probe**:
`decision_gate.CLOSED_LEDGER_RECORD_FIELDS` has 40 members and **`explicit_user_authority`, `ambiguity` and
`explicit_requirement_conflict` are not among them** (evidence D7), while `decision_policy.py:457-461,561-562,
871-872,906-918` and `SKILL.md:408,410,419,424` treat `explicit_user_authority` as a record-level fact — so a
record that declares it would be rejected by the closed-key rule. Not fixed here. OS-46/OS-47: see §15 claim U1 —
**they do not appear in any tracked file at this baseline.**

**추론 — Recommended boundary.** OS-52 owns the catalog (alias → fully-qualified model id, reasoning effort,
explicit/default/phase/final-reviewer resolution, and the per-provider launch+verification contract). OS-53
owns the entrypoint, the role-aware driver/profile selection seam, the execution+recovery binding, the
packaging and the E2E. The seam between them is **one injected object with one method**, placed at
`StandaloneRuntime.session_for` — which is the minimal change because `ActionIntent` already carries `role`
and `round_kind` (`contracts.py:255-256`) and `StandaloneAdapter.start` already passes the whole intent
(`standalone_adapter.py:186`). **No change to `ports.py`, `graph.py`, `routing.py`, `state.py` or `executor.py`
is implied by role-aware routing.**

**설계 제안 — PLAN/DESIGN may be entered, conditionally.** See §14. The conditions are: the **three** §16 user
decisions (D2, D3, D4) answered — the Skill name and slash command are **not** among them, being supplied by
ORIGINAL_REQUEST §1 and resolved in §16 D1 — and the baseline-health condition of §12 respected for any
*merge* of production change. No condition may be met by weakening §14 AC-11.

---

## 2. Current Architecture

### 2.1 The two shipped Skills

**사실** `docs/ROADMAP.md:89-107` describes two variants sharing one policy: `orca-worker-reviewer-loop`
(direct-session, no Orca orchestration state) and `orca-worker-reviewer-orchestration` (Orca-native Run/Task/
Dispatch, risk-based validation, run-scoped evidence, agent profiles, quality profiles, mandatory Final
Adversarial Review). `README.md:16-28` states the same split.

**사실** Only the orchestration Skill ships code. `orca-worker-reviewer-loop/` contains exactly `SKILL.md`,
`templates/*` and `reviews/*` — **no `tools/`** (`release_manifest.py:106-108`: *"The loop skill has no such
tool"*). `orca-worker-reviewer-orchestration/tools/` carries 55 Python files.

**사실** `orca-worker-reviewer-orchestration/tools/` is a **byte-identical mirror** of `scripts/`: all 11
shared top-level modules and all 41 `deterministic_workflow/*.py` files diff clean (evidence C4). The mirror
carries exactly one file `scripts/` does not: `tools/run_workflow.py` (44 lines). **`scripts/run_workflow.py`
does not exist** — `INSTALL.md:251,281-300` invokes the engine as
`python3 orca-worker-reviewer-orchestration/tools/run_workflow.py`.

### 2.2 The execution stack

**사실** Three adapters behind one `AgentExecutionPort` protocol (`ports.py:16-24`, six methods:
`capabilities/start/send/status/interrupt/settlement`):

| adapter | module | what it drives | needs Orca? |
|---|---|---|---|
| `fake` (default) | `fake_adapter.py` (574) | scripted settlements, `--demo` | no |
| `orca` | `orca_adapter.py` (1748) | real Orca Run/Task/Dispatch via `OrcaRuntimeHarness` | **yes** |
| `standalone` | `standalone_adapter.py` (1114) + `standalone_runtime.py` (4266) + `standalone_pty.py` (4022) + `standalone_capture.py` (2059) + 8 more | local agent CLIs on a stdlib PTY it owns | **no** |

**사실** `StandaloneAdapter` is a **sibling** of `OrcaAdapter` and imports it nowhere
(`standalone_adapter.py:3`); it is a *structural* implementation of the `@runtime_checkable` protocol, so no
port signature moves (`:4-8`). Its `lifecycle_settlement` and `external_resume` capabilities are declared
**conditionally** on the wiring that makes them honourable (`:10-26`).

**사실** The engine is pinned: `langgraph==0.2.76` plus four transitive pins
(`requirements-langgraph.txt`), verified present on this host (evidence A7). Everything else is standard
library — `docs/STANDALONE_CLI_ADAPTER_PLAN.md:22-31` states this is project policy, not preference.

### 2.3 The composition root

**사실** `launcher.run_cli` (`:4533-4652`) is the one composition root. For `--adapter standalone` it, in
this order: resolves the run id, builds the durable `FileRuntimeStateStore` **before** the adapter (because
the state carries a snapshot of `adapter.capabilities()` and `external_resume` is withdrawn without a ledger —
`:2416-2428`), builds the prompt-composition **record** from `--objective`/phases/risk/`--project-root`
(`:4578-4588`), and calls `build_standalone_adapter` (`:2291-2424`), which freezes the profile's worktree,
builds the runtime, checks the create-once launch authority, constructs the adapter with the derived prompt
composer, and attaches `publish_launch_bindings` for `execute_state` to call **after** the execution-authority
claim succeeds.

**사실** The launch authority record (`launcher.py:653-671`) is closed and binds, per `(run_id, thread_id)`:
`runtime_state_path`, `approval_authority`, **`profile_digest`** and **`prompt_composition_digest`**. It is
create-once and exact-match: a relaunch with a different profile is `STANDALONE_AUTHORITY_CONFLICT`
*before any process exists* (`:673-703`). The content-addressed archives are
`standalone/profiles/<digest>.json` and `standalone/prompt_compositions/<digest>.json`, so a watchdog recovery
rebuilds **the thread's own** profile and **the identical** prompt renderer
(`:1447-1478`, `:1688-1702`).

### 2.4 The agent-facing prompt

**사실** There is exactly one prompt renderer in the repository: `orca_runtime_harness.dispatch_context`
(`:1719-1881`). Both the Orca path and the standalone path render through it. On the Orca path the result is
the Task spec Orca replays into the dispatch preamble; on the standalone path
`build_standalone_prompt_composer` (`launcher.py:2168-2289`) wraps it in a self-contained headless preamble
and `StandaloneAdapter.start` renders it per intent at the graph/adapter boundary
(`standalone_adapter.py:188-196`).

### 2.5 What the Coordinator layer actually is

**사실** `SKILL.md` is the Coordinator's instruction set, read by an LLM. It is 3257 lines, it mandates Orca
orchestration (§2, `:45-74`), it resolves the Orca CLI and reads Orca's version-matched guides
(`:50-66`), and its §4 Runtime Parameters (`:116-151`) are `worker=`, `reviewer=`, `max-iterations=`,
`phases=`, `profile=`, `risk=`. **추론** The engine therefore has two consumers with opposite properties: a
runtime-neutral CLI nobody is told to use, and an Orca-mandating prompt that is the only documented way in.

---

## 3. Orca Dependency Inventory

The full inventory — now **53 rows** with `path:line`, symbol, the mechanical
"executes `orca` / needs an Orca Run?" test, class, removal-need and reusability — is
**`evidence/32-dependency-inventory-v3.md`**. It supersedes `evidence/31-dependency-inventory-v2.md`
(iteration 2), which superseded `evidence/30-dependency-inventory.md` (iteration 1); both are kept with
banners for traceability, and both earlier files' totals are withdrawn. v3 **reproduces v2's row table
verbatim** — no row was retyped — plus **row 53**, the `ORCA_OS43_COORDINATOR_LIVENESS` coupling that review
finding **F-001 (iteration 2)** found missing. This section states the corrected classification result and the
conclusions.

### 3.0 How the five classes are applied (corrected)

**사실 — iteration 1 contradicted its own class-1 definition.** It assigned class 1 — *"needs an `orca`
binary/API/Run at execution time"* — to `release_manifest.SKILL_NAMES`, `required_skill_paths`,
`validate_skills.SKILL_DIRS`, `validate_workflow_graph_docs.SKILL`, to a Claude Code Stop hook, and to
refusal-only symbols. All of those execute to completion with no Orca installed: `validate_skills.py` passed
**922 checks on this host with no Orca call at all** (evidence B3). The totals and the removal analysis built
on them were therefore unreliable. The rule is now applied mechanically.

| class | the test actually applied |
|---|---|
| **1** real external Orca runtime dependency | the cited path `subprocess.run([orca, …])`, calls an Orca API, or reads an identifier only an Orca runtime mints |
| **2** source-level coupling to Orca modules | imports/reads `orca_runtime_harness` or `orca_adapter`, or a module-level constant defined inside one |
| **3** shared policy / schema coupling | one contract legitimately shared by both runtimes |
| **4** name-only historical compatibility | the token "orca" appears (directory name, env-var name, refusal code, method name) and the code runs identically with no Orca |
| **5** optional legacy Orca-only feature | ships, is Orca-only, nothing on the standalone path needs it |

Two method corrections follow from this, and both are applied to every row:

* **추론 — a refusal is not a dependency.** A symbol that exists *only* to refuse when Orca is absent
  (`ORCA_ORCHESTRATION_UNAVAILABLE`, `ORCA_INTERRUPT_PRIMITIVE_ABSENT`, `ORCA_RUNTIME_UNAVAILABLE`) is
  **class 4** — a name. It is listed beside the class-1 row it protects, never counted as one.
* **추론 — a name-bound build artifact is not a runtime dependency.** The packaging and validator couplings
  are **class 4**, and the work they imply is *packaging* work, not *Orca-removal* work. That distinction is
  what makes §9 and §12 honest: WP-6/WP-7 rename things; they remove no Orca dependency.

**설계 제안 — non-dependency rows are marked, not forced into a class.** Three kinds of row belong in the
inventory for completeness but are **not dependencies**, are marked `—`, and are **excluded from the totals**:
`gap` (something missing), `anti` (code that *prevents* an Orca dependency), `neutral` (no Orca relation).
Inventing a sixth *dependency* class would misreport them; forcing them into one of the five would be worse.

### 3.1 Recomputed classification summary

These figures count **classified inventory rows**, not independent mechanisms — a distinction iteration 2 got
wrong and review finding F-001 (iteration 2) required be fixed. A split row counts in each class it carries;
`—` rows do not count. The deduplicated mechanism count is given separately in §3.1a.

| class | **rows** | rows (v3 numbering) |
|---|---|---|
| **1** real external Orca runtime dependency | **9** | 1 (SKILL.md §2 Orca mandate), 4 (`harness._exec_orca`), 5 (`run_logging._run_orca_json`), 6 (`turn_boundary._default_runner`), 7 (the 19 CLI verbs), 8 (`ORCA_TERMINAL_HANDLE`), 9 (`ORCA_CLI_COMMAND`), 12-capture (final-review audit input), 33a (`observe_orca_state`) |
| **2** source-level coupling to Orca modules | **7** | 13 `_import_orca_runtime`, 14 `_skill_md_path`, 16 `PROJECT_ROOT`, 17 `REPO_QUALITY_PROFILE`, 18 `SKILL_MD_PATH`, 20 `fake_adapter`'s deferred import, 21 `FAKE_AGENT_SHIM` |
| **3** shared policy / schema coupling | **10** | 11-core recovery, 12-writer audit, 15 `dispatch_context`, 24 `resolve_policy`, 25 the closed ledger fields, 26 **the categorical effective-identity rule**, 27 `MODEL_SELECTION_VERIFIED_CAPABILITY`, 28a quality-profile schema, 29a the v2 `{command, model}` schema, 37-core watchdog |
| **4** name-only historical compatibility | **19** *(18 in v2; +1 for row 53)* | 1a, 10a, 19, 22 `_ORCHESTRATION_SKILL`, 23 `ORCA_SKILL_DIR`, 28/29 `.orca/`, 30 the refusal codes, 31 the OS-40 storage dirs, 32 the CI lane, 33 `ORCA_QUIESCENCE_*`, 34 the spawn token, 36 `orca_state`, **38-40 packaging**, **41-42 validators**, **53 `ORCA_OS43_COORDINATOR_LIVENESS`** |
| **5** optional legacy Orca-only feature | **6** | 3 SKILL.md §6 placement, 10 `OrcaAdapter`, 11-branch, 29b `orca_run_routing`, 37-branch, 47 the `orca` member of `--adapter` |
| **—** not a dependency | *(11 rows, uncounted)* | gap 2 & 45, anti 35, doc 44, neutral 43/46/48/49/50/51/52 |

### 3.1a The same class-1 surface, DEDUPLICATED into distinct mechanisms

**사실.** The nine class-1 rows describe **five** distinct mechanisms; iteration 2 presented the row count as a
mechanism count, which double-counted the `turn_boundary` surface four ways. The mapping (full version in
`evidence/32-dependency-inventory-v3.md` §3b):

| mechanism | what it is | rows describing it |
|---|---|---|
| **M1** | the Coordinator prompt's Orca mandate — a *contract*, not code (`SKILL.md:45-74`) | 1 |
| **M2** | `orca_runtime_harness._exec_orca` — `subprocess.run([orca, …])` at `:2229-2231` (method `:2223-2235`) | 4, 7, 9 (`:2217`) |
| **M3** | `run_logging._run_orca_json` — a second one (`:1534-1548`) | 5, 9 (`:1531`), 12-capture |
| **M4** | `turn_boundary._default_runner` — a third one (`:228-240`), **inside the engine package** | 6, 7, 9 (`:229`), 33a |
| **M5** | the `ORCA_TERMINAL_HANDLE` coupling — 4 reads of an Orca-minted identifier | 8 |

**추론 — so the headline is: 3 `orca` process boundaries, 1 Orca-minted-identifier coupling, and 1
prompt-contract mandate**, surfaced through 9 classified rows. **Four of those rows are facets, never
additional mechanisms**: row 7 (the 19-verb CLI surface) and row 9 (the command-selection variable) each span
M2/M3/M4; row 12-capture is a call path through M3; row 33a (`observe_orca_state`) is the function that issues
M4's verbs. They are deliberately kept as rows because "which verbs", "which variable names the binary",
"which call path" and "which function issues them" are facts a removal plan needs — but **the mechanism count
is 5, not 9, and no sentence in this analysis may say otherwise.** Classes 2-5 are not deduplicated because
nothing in them double-counts a single surface (they enumerate distinct symbols, files and contracts); there
the row count *is* the mechanism count.

**사실 — three class-1 mechanisms iteration 1 missed entirely — M3, M4 and M5 of §3.1a.** The
reclassification sweep found, and this analysis now reports, two Orca **process boundaries** (M3, M4) and one
Orca-minted-**identifier** coupling (M5) that the first pass did not:

* `scripts/run_logging.py:1530-1548` — `_orca_command()` / `_run_orca_json()`, a **second** independent
  `subprocess.run([orca, …])`;
* `scripts/deterministic_workflow/turn_boundary.py:228-240` — `orca_command()` / `_default_runner()`, a
  **third** one, and this one lives **inside the engine package**, reading
  `orchestration task-list` / `worker-list` / `gate-list` (`:370-380`, `:703-712`);
* `scripts/orca_runtime_harness.py:2718,5935,8946,9649` — four production reads of `ORCA_TERMINAL_HANDLE`,
  an identifier only an Orca runtime mints.

**사실 — and one that was wrongly called "not a dependency".** `run_logging.write_final_review_audit_record`
(`:3145-3201`) reaches `capture_stored_task_spec` (`:2981-3010`, `:1574-1600`), which obtains the Final
Review's `input.md` **through the Orca CLI**. The read is gated by the writer's own `capture` flag —
`capture=False` records `CAPTURE_DISABLED_ERROR` instead — so the row splits: the **writer** is class 3, the
**capture** is class 1. This also partly resolves §15 U4 (see there).

**추론 — what the corrected totals mean.** The class-1 surface is **9 classified inventory rows, which
deduplicate to the 5 distinct mechanisms M1-M5 of §3.1a**: the Coordinator prompt's Orca mandate (M1), three
`subprocess` boundaries (M2 `harness._exec_orca`, M3 `run_logging._run_orca_json`, M4
`turn_boundary._default_runner` — two of which the new product simply does not invoke), and one Orca-minted-
identifier coupling (M5 `ORCA_TERMINAL_HANDLE`). The **19-verb CLI surface** (row 7), the
**command-selection variable** (row 9), the **gated audit capture** (row 12-capture) and **`observe_orca_state`**
(row 33a) are **facets of M2/M3/M4, not additional mechanisms** — row 7 and row 9 span all three boundaries,
row 12-capture is a call path through M3, and row 33a is the function that issues M4's verbs. **None of the
five mechanisms is in `graph.py`, `routing.py`, `state.py`, `executor.py`, `ports.py`, `contracts.py`, or in
any `standalone_*` module.** That is a sharper statement of the same conclusion iteration 1 reached, and it
survives the reclassification; what does *not* survive is the claim that packaging and validators are runtime
dependencies.

*(Corrected in iteration 4: this paragraph previously read "The 9 class-1 mechanisms are confined to …" and
then listed row-level facets alongside the boundaries — the iteration-2 double-counting phrasing reappearing
nine lines after §3.1a had removed it. The count is **9 rows ⇔ 5 mechanisms**, and the facets are named as
facets.)*

### 3.2 The decisive measurements

**사실 — Import closure.** Computed, not guessed, by a stdlib-only AST walk
(`evidence/import_closure.py`; outputs `10-`, `11-`, `12-*.json`):

* installed-Skill entrypoint `tools/run_workflow.py` with root `tools/` → **55 modules**;
* the same, following **only module-load-time (non-deferred) imports** → **14 modules**;
* repository layout `scripts/deterministic_workflow/launcher.py` with roots `.` + `scripts` → **54 modules**,
  an identical set minus `run_workflow.py` — i.e. **the two layouts have the same closure**.

**사실 — Every Orca-module import in the closure is deferred.** The raw import statements are
`[deferred] from .orca_adapter import OrcaAdapter` (×3, `launcher.py`),
`[deferred] from scripts import orca_runtime_harness` / `[deferred] import orca_runtime_harness`
(`launcher.py`, `fake_adapter.py`), and
`[deferred] from (scripts.)orca_runtime_harness import ROUND_OPEN_ROUTE_TOKENS, OrcaCommandRefused`
(`orca_adapter.py`). `launcher.py:2908-2914` states the reason explicitly: *"a module-scope import would make
the whole package unimportable in an installation that carries only the engine."*
**추론** The engine package is already installable and importable without `orca_runtime_harness` present.

**사실 — Only `langgraph` is third-party.** Aggregating `external_tops` over all 55 modules yields the standard
library plus `langgraph` (3 modules) plus the sibling repo modules. Confirms
`docs/conformance/OS37_CONFORMANCE.md` AC-37-19 *"no new runtime dependency"*.

**사실 — `ORCA_*` environment reads: 14 reads of 9 names, of which 2 names (7 reads) are class 1. BOTH
earlier figures are WITHDRAWN** — iteration 1's "exactly two" and iteration 2's "11 reads of 6 names".
Measured by `evidence/env_reads_v2.py` → `evidence/23-orca-env-reads-v3.md`.

| name | reads | class | why |
|---|---|---|---|
| `ORCA_CLI_COMMAND` | 3 (`orca_runtime_harness.py:2217`, `run_logging.py:1531`, `turn_boundary.py:229`) | **1** | it names the binary that is then executed |
| `ORCA_TERMINAL_HANDLE` | 4 (`orca_runtime_harness.py:2718,5935,8946,9649`) | **1** | an identifier only an Orca runtime mints |
| `ORCA_QUIESCENCE_RUN_ID` | 1 (`turn_boundary.py:1345`) | **4** | pins which Run a Claude Code Stop hook checks |
| `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` | 1 (`turn_boundary.py:1077`) | **4** | that boundary's own consecutive-block budget |
| `ORCA_OS43_COORDINATOR_LIVENESS` | 1 (`orca_runtime_harness.py:7241`) | **4** | **v3 row 53** — an opt-out for this project's own liveness producer |
| `ORCA_SKILL_DIR` | 1 (`decision_contract.py:147`) | **4** | names a Skill directory |
| `ORCA_OS40_RUNTIME_STATE_DIR` / `ORCA_OS40_CHECKPOINT_DIR` | 2 (`launcher.py:92,107`) | **4** | this project's own storage |
| `ORCA_CI_LANGGRAPH_LANE` | 1 (`ci_lane.py:481`) | **4** | a CI lane selector |

**사실 — why two successive figures were wrong, stated plainly.** Iteration 1 used a grep that required a
*literal* key right after the bracket, so every read through a constant was invisible. Iteration 2's AST sweep
fixed that but still required the call owner to be **directly** `os.environ` and resolved only **module-level**
constants, so it missed `(env if env is not None else os.environ).get(STOP_HOOK_CAP_ENV)`
(`turn_boundary.py:1077`), the same shape at `:1345`, and `os.environ.get(self.LIVENESS_ENV, "1")`
(`orca_runtime_harness.py:7241`) — a **class-attribute** key. v2 of the tool accepts any owner whose subtree
contains an `environ` node and resolves module-level, **class-level** and function-local bindings reached as a
bare name or as `self.NAME` / `cls.NAME` / `Class.NAME`.

**추론 — and the measurement is now auditable rather than merely larger.** The two structural changes matter
more than the number: `env_reads_v2.py` **reports every environ read whose key it cannot resolve** instead of
dropping it, and it **cross-checks itself textually** against every line mentioning `environ`/`getenv`. Both
outputs are in `23-orca-env-reads-v3.md`, where **all 14 flagged items — the 1 unresolved key and all 13
cross-check lines — are dispositioned by hand** (e.g. `standalone_env.py:164` keys a credential-name set closed
to three non-`ORCA_` names; `standalone_env.py:185` copies the environment and keys it only with
`TIER_A_INHERITED` and `"PATH"`; the four `environ` aliases at `turn_boundary.py:1917`/`:2051` and
`review_isolation.py:1045`/`:2209` either pass the alias to reads already counted or key it with
`CLAUDE_CODE_SESSION_ID` / `PATH` / `DEVELOPER_DIR`), and the tool's six remaining blind spots are enumerated
in its docstring and in §3 of that file. The tool deliberately classifies none of them itself. The claim is
therefore scoped: **14/9 is the complete count of fixed-key reads in the stated scope**, not a proof that no
dynamically-keyed `ORCA_*` read could ever exist — a later one would surface in the cross-check section, not in
the count.

The remaining ~34 `ORCA_*` names are **string constants in refusal messages, test fixtures, or
documentation** — class 4, not class 1, which is the request's rule that a name containing "orca" is not by
itself evidence of a dependency. **추론** The correction cuts both ways across all three iterations: the
name-only conclusion is unchanged and better supported each time, while the measured surface grew from 2 to 11
to 14 reads — which is the honest record of a count that was asserted twice before it was computed properly.

**사실 — `standalone_env.py` is an ANTI-dependency and must be preserved verbatim.** Its 4 `orca` string hits
are: `_orca_directories()` (`:105-120`) which asks the filesystem which PATH directories hold an `orca`
executable, the PATH construction that excludes them (`:130-133`), and `assert_orca_unreachable()` (`:248-257`)
which **raises** if `shutil.which("orca", path=child_PATH)` resolves. `FORBIDDEN_CHILD_ENV_PREFIXES`
(`:63-66`) includes `"ORCA_"`, `"CLAUDE"`, `"CODEX"`, `"ANTHROPIC_"`, `"TERM_PROGRAM"`, and the scrub
assertion **raises** rather than returning (`:88-95`). **추론** This module is positive evidence that the
standalone runtime's Orca-freedom is enforced mechanically, not merely intended.

**사실 — `scripts/` is not a Python package.** `scripts/__init__.py` does not exist, yet modules do
`from scripts import orca_runtime_harness`. That resolves only as a PEP-420 namespace package from the
repository root. **추론** An installed tree must therefore use the flat `tools/` layout, which is exactly what
the dual-shim `try/except ImportError` in every `_import_*` helper provides.

### 3.3 The historical experimental harness, separated

**사실** `scripts/os37_r10_real_agent.py` (842 lines) is the R10 real-agent evidence harness, not the shipped
launcher. It calls `launcher.build_standalone_adapter` once **per dispatch** with a per-role
`profile_document(...)` (`:332-367`), takes the session off that adapter (`:369`), and hands the prompt it
**composed itself** to `session.run_dispatch` (`:386`). Its own comment at `:349-363` names the step it does
not traverse: *"`graph.EXECUTE_INTENT` → `AgentExecutionPort.start` composes its payload from the canonical
intent, and `ActionIntent` carries no prose field … so the port method cannot hand a real Claude or Codex
agent the Worker/Reviewer prompt this scenario requires."*

**사실** `docs/conformance/OS37_CONFORMANCE.md` records R10 as **met at iteration 3** — 7 four-step runs,
28 real dispatches, claude 3/3 and codex 3/3 conforming, plus a mixed worker-`claude`/reviewer-`codex` run —
*and* records in a separate row that **"A fully green TERMINAL STATUS for the Orca-free workflow"** is
**not established**, and in another that the twelve-case outcome matrix against real binaries is
**not established** because that half ran against `scripts/fixtures/os37/bin/os37-stub-cli` and
*"per USER DIRECTIVE D-H that half is inadmissible as evidence for the real-CLI half."*

**추론 — Therefore: R10's mixed claude/codex success is NOT E2E evidence for the new Skill's entrypoint.**
It is evidence that (a) the standalone session machinery drives real CLIs, and (b) *a composition root called
once per dispatch with a per-role profile* works. It is **not** evidence that `run_workflow.py` can do that,
because `run_workflow.py` composes **one** adapter with **one** profile for the whole run. This is the single
most important distinction in this analysis and §5 is built on it.

---

## 4. Reuse / Adapt / Extract / Replace / Retain Matrix

**설계 제안.** Verdicts are proposals. "Extract" means *move to a runtime-neutral home without forking*;
duplicating any of these would create the second policy engine the request forbids (§5 A2).

| Component | Path | Verdict | Why | Minimal scope |
|---|---|---|---|---|
| OS-40 graph, routing, state, executor, contracts, graph_spec | `graph.py` (458), `routing.py` (201), `state.py` (519), `executor.py` (1152), `contracts.py` (563), `graph_spec.py` (72) | **REUSE unchanged** | pinned policy modules; `ActionIntent` already carries `role`+`round_kind` (`contracts.py:255-256`); `test_os37_driver_isolation.py` proves no policy module reads a driver axis | none |
| `AgentExecutionPort` + 5 sibling ports | `ports.py:16-24` | **REUSE unchanged** | role-aware routing needs no signature change (§5.3); the file's SHA-256 is pinned as a literal in `test_os37_adapter_conformance.py:183` and `test_os37_driver_isolation.py:510` | none — **and the digest locks stay valid** |
| `StandaloneAdapter` | `standalone_adapter.py` | **REUSE, one call site adapted** | `start` already forwards the whole intent to `session_for` (`:186`) | zero or one line |
| `StandaloneRuntime` | `standalone_runtime.py:4078-4150` | **ADAPT (the one real engine change)** | `__init__` takes one `profile`; `session_for`/`adopt_session` pass `profile=self.profile` unconditionally | a profile **resolver** instead of a profile; §5.3 |
| `StandaloneProfile` + loader | `standalone_profile.py` (940) | **REUSE, extended additively** | the typed launch profile is exactly the right shape; `model_selector` was removed and its absence is locked (`:580-589`) | one additive, loader-visible field, owned by OS-52 |
| PTY / capture / lifecycle / identity / interrupt / journal / preflight / drivers | 9 `standalone_*` modules, ≈13.5k lines | **REUSE unchanged** | stdlib-only, no Orca symbol anywhere | none |
| `standalone_env` | `standalone_env.py` | **RETAIN verbatim** | the Orca-unreachability guarantee; §3.2 | none |
| Launch authority / profile archive / migration | `launcher.py:588-2110` | **ADAPT** | the record binds exactly one `profile_digest` (`:653-671`); N role profiles need N bindings or a composition digest | §5.4 |
| Prompt composer | `launcher.py:2168-2289` | **ADAPT + fix 3 defects** | §6 | `project_root` → `drill_down`; one artifact contract; thread `findings`/`evidence` |
| `dispatch_context` | `orca_runtime_harness.py:1719-1881` | **EXTRACT** | it is the shared prompt contract living inside the Orca-driving module; both paths already call it | move to a neutral module; the Orca harness imports it from there |
| `task_context`, `workflow_contract`, `artifact_identity` | 954 / — / 168 lines | **REUSE unchanged** | pure, run-rooted, no Orca symbol | none |
| Decision contract / gate / policy / skill_policy | `decision_contract.py` (1037), `decision_gate.py` (1301), `decision_policy.py` (1340), `skill_policy.py` (639) | **REUSE; one constant parameterised** | `_ORCHESTRATION_SKILL = "orca-worker-reviewer-orchestration"` (`decision_contract.py:137,153`) is the only name-bound line | make the skill-dir name a parameter / add the new name to the candidate list |
| Quality profile | `quality_profile.py` (650) | **REUSE; config dir renamed with compat read** | `DEFAULT_PROFILE_PATH = ".orca/quality-profile.yaml"` (`:27`) | read a new dir first, keep `.orca/` readable |
| Agent profile — the routing schema | `agent_profile.py` (1614) | **REUSE as the catalog substrate** | v2 already has per-role `{command, model}` (`:103,248-258`), `is_model_aware` (`:395`), `model_for` (`:405`) — but **no effort axis and no alias resolution** | OS-52 adds alias+effort; OS-53 consumes |
| Agent profile — **the categorical independence rule** | `agent_profile.py:1222-1313` (`effective_identity_admission`), `:1530-1610` (`validate_effective_identity`) | **REUSE unchanged, and INVOKE from the new door** | the rule is declared categorical *"on both runtimes"* (`:1200-1207`) but has no standalone invocation site (§7.3a); re-implementing it would be the duplicate policy engine the request forbids | **two call sites** — stage 1 at the launch door (WP-4a) and stage 2 at the delivery boundary (WP-4b, §7.3b) — and no change to the rule itself |
| `OrcaAdapter` + `OrcaRuntimeHarness` | `orca_adapter.py` (1748), `orca_runtime_harness.py` (9659) | **RETAIN as the compatibility path** | the request keeps the Orca Skill for the transition | none; must not become a required import |
| `release_manifest` / `build_release` / `verify_package` | 219 / 51 / 82 lines | **ADAPT** | `SKILL_NAMES` is a 2-tuple and `required_skill_paths` branches on one name (`:11-15,108`) | §9 |
| `validate_skills.py` | 3808 lines, 922 checks | **ADAPT** | `SKILL_DIRS` is a 2-tuple (`:35-39`) and ≈16 assertions say *"orca-worker-reviewer-loop must not contain X"* | §9 |
| `validate_workflow_graph_docs.py` | 113 lines | **ADAPT (1 line)** | `SKILL = ROOT/"orca-worker-reviewer-orchestration"/"SKILL.md"` (`:16`) | parameterise the path; **logic unchanged** |
| `ci_lane.py` + `ci.yml` | 1357 lines / 137 lines | **REUSE, extended** | both lanes × 3 Python versions already run validator+package+archive | add the new Skill to the same jobs |
| `SKILL.md` (orchestration) | 3257 lines | **REPLACE for the new product, RETAIN as-is for compat** | §2.5 | a new, runtime-neutral SKILL.md; the old one untouched |
| `SKILL.md` (loop) | 1330 lines | **RETAIN** | out of scope; `standalone` count 0, `orca` count 28 | none |
| `os37_r10_*` harnesses | 1874 lines | **RETAIN as historical evidence** | §3.3 | never cited as entrypoint E2E |
| `fake_adapter` | `fake_adapter.py` (574) | **REUSE** | `--demo` and the deterministic lanes depend on it | re-home its deferred harness import with `dispatch_context` |

**추론 — No new workflow engine and no second policy engine is proposed anywhere above.** Exactly one engine
module changes semantically (`StandaloneRuntime`), two contracts are **reused from their single existing
implementation** — `dispatch_context` is *moved* without forking, and the categorical independence rule is
*called* from a second door without being copied — and three validators/manifests are parameterised.

**추론 — consistency with the §3 reclassification.** Every "ADAPT" verdict above that concerns packaging or a
validator (`release_manifest`, `validate_skills.py`, `validate_workflow_graph_docs.py`, and
`decision_contract._ORCHESTRATION_SKILL`) acts on a **class-4 name coupling**, not on a class-1 runtime
dependency: those modules execute to completion with no Orca installed (§3.0). The verdicts are unchanged by
the reclassification — the work is the same — but its *character* is renaming, not Orca removal, and §12
WP-6/WP-7 now say so. The only verdicts that remove a class-1 mechanism from the new product's path are
`dispatch_context`'s EXTRACT (row 13's deferred harness import) and the decision, in §9, that the new
Skill's turn boundary and run logging must not reach `turn_boundary._default_runner` /
`run_logging._run_orca_json` (v2 rows 5, 6, 33a).

**사실 — Contract locks that would need revisiting, and the answer for each.**
(a) The `ports.py` SHA-256 literal (`test_os37_adapter_conformance.py:183`, `test_os37_driver_isolation.py:510`) —
**no change needed**, because §5.3's seam is inside `StandaloneRuntime`, below the port.
(b) The `workflow-graph-contract` / `workflow-control-plane` blocks in SKILL.md checked by
`validate_workflow_graph_docs.py` — a **new** SKILL.md must carry equivalent blocks, and the validator must be
told which file(s) to check; the engine-side constants (`PHASES`, `ROUTE_TOKENS`, `SCHEMA_VERSION`,
`TERMINAL_STATUSES`, `WORKFLOW_ID`, `GRAPH_OWNED_DECISIONS`) do **not** change.
(c) `release_manifest.DECISION_CONTRACT_CLOSURE` and `ORCA_RUNTIME_CLOSURE` (`:47-70`) are AST-recomputed by
tests; adding a module to the shipped set requires updating these lists, which is the designed behaviour.

---

## 5. Standalone Multi-Agent Routing Gap

### 5.1 The fact

**사실** `StandaloneRuntime.__init__` (`standalone_runtime.py:4081-4095`) takes exactly one
`profile: StandaloneProfile`; its docstring is *"One runtime per run. Holds the sessions, the journal and the
ledger binding."* `session_for` (`:4096-4106`) and `adopt_session` (`:4121-4143`) both construct the session
with `profile=self.profile`, unconditionally. `build_standalone_runtime` (`launcher.py:2112-2131`) takes one
`profile_spec`; `build_standalone_adapter` (`:2291`) takes one; `run_cli` reads one
`--standalone-profile` (`:3170-3179`, `_standalone_profile_spec` `:4654-4673`).

**추론 — what that proves, and no more.** One **driver/profile per run**: a Worker and a Phase Reviewer in
the same standalone run cannot be different binaries.

**사실 — what it does NOT prove, corrected from iteration 1.** It does **not** establish "one model". The
profile *cannot express a model at all* (`standalone_profile.py:580-589`, §7.2), so the model a standalone
dispatch actually runs on is **unknown and unverified**: it comes from the CLI's own configuration, which is
mutable between — and in principle during — dispatches, and `INSTALL.md:31-35` says exactly that
(*"model selection is the responsibility of each CLI's current configuration; the Skill does not choose or
guarantee a model"*). Iteration 1's phrase "one run = one driver = one model" is **withdrawn**: it asserted a
model identity from a citation that is silent about models. The correct statement is **one driver, unknown
model identity** — which is strictly worse for the independence question (§7.3), not better.

### 5.2 The thirteen call paths, assessed

**사실/추론** per path. "Role visible?" = whether the role is already available at that point.

| # | Call path | Code | Role visible? | Role-aware today? | What it needs |
|---|---|---|---|---|---|
| 1 | Initial launch | `run_cli:4551-4596` | yes (phases known, roles implied) | **no** — one `--standalone-profile` | N profile sources + a resolver |
| 2 | `session_for()` | `standalone_runtime.py:4096` | **yes** — `intent["role"]`, `intent["round_kind"]` | **no** | **the one real seam**: resolve the profile from the intent |
| 3 | Preflight | `standalone_preflight.py` via `StandaloneSession.start` | yes (per session) | **per-profile already** | per-profile preflight cache keyed by profile digest, not per run (`standalone_runtime.py:4094`: *"one preflight cache per RUN"*) |
| 4 | Worker | intent `role="WORKER"` | yes | no | nothing beyond #2 |
| 5 | Phase Reviewer | intent `role="PHASE_REVIEWER"` | yes | no | nothing beyond #2 |
| 6 | Correction | `round_kind="CORRECTION"` | yes | no | must resolve to the **same** profile as #4 (a correction is the same role) |
| 7 | Downstream revalidation | `round_kind="REVALIDATION"` | yes | no | same as #5 |
| 8 | Validation repair | `repair_attempt>=1`, `repair_instruction` | yes | no | **설계 제안**: must resolve to the same profile as the attempt it repairs. **사실**-grounded by `executor.py:133-139` — a `PREPARE_REPAIR` re-dispatches *"The SAME role, the SAME phase and the SAME round"*, `role, kind = new["pending_role"], new["round_kind"]` — so a **role-keyed** resolver satisfies it by construction (추론). `artifact_identity.py:20-22` is **not** evidence for this: it pins the byte-identical artifact **path**, and says nothing about a profile |
| 9 | Fresh Final Reviewer | `role="FINAL_REVIEWER"` | yes | no | its own profile source; `contract_phase` already maps it to `final_review` (`artifact_identity.py:98-108`) |
| 10 | Session adoption | `adopt_session` (`:4121`) | yes (intent passed) | no | must resolve the **recorded** profile of that intent, never the current default |
| 11 | Resume | `run_pause_cli` → `--standalone-profile` must hash to the bound digest (`launcher.py:3576-3578`) | run-level only | **no** — one digest | per-role digests, or one composition digest over the whole role→profile map |
| 12 | Watchdog recovery | `_watchdog_wiring.adapter_for` (`launcher.py:4244`), `standalone_approval_port_for` (`:3982`) | run-level only | **no** | same as #11 |
| 13 | Profile migration | `migrate_standalone_profile` (`:1971-2110`), `_migrate_standalone_profile_locked` (`:2017`) | thread-level | **no** | per-role migration, or refuse per-role migration in v1 |
| 14 | Journal / immutable authority binding | `_authority_record` (`:653-671`), `standalone_journal.ExecutionJournal` | run+thread | **no** | §5.4 |

### 5.3 설계 제안 — the minimal seam

**설계 제안.** Replace `StandaloneRuntime`'s single `profile` with an injected **profile resolver**:
`resolve(intent) -> StandaloneProfile`, defaulting to "always return the single profile" so every existing
single-profile run is byte-identical. `session_for` and `adopt_session` call it instead of reading
`self.profile`.

**추론 — Why this is minimal and sufficient.** (a) `StandaloneAdapter.start` already hands `session_for` the
whole `ActionIntent` (`standalone_adapter.py:186`), and `ActionIntent` already carries `role` and `round_kind`
(`contracts.py:255-256`) — so no new data has to flow. (b) No policy module reads a driver axis:
`standalone_profile.py:60-66` states the delivery-mode axis *"is NOT a policy branch — nothing in `graph.py`,
`routing.py`, `executor.py`, `state.py` or any decision/review module ever reads it, and
`test_os37_driver_isolation.py` proves that mechanically"* — the same holds for a profile choice. (c) The
`ports.py` digest lock is untouched because the seam is below the port.

**설계 제안 — "one profile → many profiles" is explicitly NOT the deliverable.** The deliverable is the
resolver **plus** everything in §5.4. Without §5.4, a role-aware run would lose its create-once authority
binding and its recovery determinism — which is strictly worse than today's single-profile run.

### 5.4 What must be preserved, and how (설계 제안)

**사실 (the constraint).** `profile_digest` is `sha256(canonical profile JSON)[:16]` (`launcher.py:232-240`);
the archive is `standalone/profiles/<digest>.json` (`:242-246`); `_authority_record` binds **one**
`profile_digest` (`:662-665`), the comment stating it exists *"so a recovery rebuilds the runtime from
`profiles/<digest>.json` — the thread's OWN profile — and never from the mutable, run-global `profile.json`
that a second thread of the same run overwrites."* `check_standalone_authority` refuses a mismatch before any
claim (`:1406-1445`, `:673-703`).

**설계 제안 A — the role→profile map becomes the bound artifact.** Archive each role's profile
content-addressed exactly as today (`profiles/<digest>.json`, unchanged), and add **one** new digest over the
canonical `{role_key: profile_digest}` mapping — a `routing_digest` — to the authority record. Properties
preserved: create-once and exact-match (a relaunch with any different role profile changes the routing digest
and is refused); content-addressed recovery (each role's archive is still verifiable);
`migrate_standalone_profile`'s audited single sanctioned change path (it now migrates the **map**).
**Cost:** `STANDALONE_AUTHORITY_SCHEMA` version bump, and `_validate_authority_record` (`:705-755`) must accept
both the old (one `profile_digest`) and the new shape — the old shape is the compatibility case.

**설계 제안 B (rejected) — per-role authority files.** `standalone_authority_path(run, thread, …)` (`:588-633`)
keyed additionally by role. Rejected: it multiplies the create-once surface by the number of roles and makes
"is this run bound?" a composite question, which is exactly the first-writer race `:2355-2365` was written to
close.

**추론 — single-profile compatibility vs role-aware versioning are separable.** A v1 (single profile, no
`routing_digest` key) record must keep working untouched — that is the `_is_legacy_omitted_thread_authority`
pattern already in the code (`:895-913`) and the `read_authority_upgrades` reconciliation (`:1041-1187`) shows
the repository already has a durable, idempotent mechanism for exactly this kind of record upgrade.
**미검증** Whether that upgrade mechanism can be reused as-is for a routing-digest upgrade, or needs its own,
is not established here; §15 claim U3.

---

## 6. Prompt / Policy / Artifact Consistency Analysis

### 6.1 Where standalone prompt composition depends on the Orca harness

**사실** `build_standalone_prompt_composer` (`launcher.py:2168`) calls `_import_orca_runtime()` at `:2208` and
`harness.dispatch_context(...)` at `:2238-2245`. `_skill_md_path()` (`:2899-2902`) returns
`harness.SKILL_MD_PATH`, which `resolve_skill_md()` (`orca_runtime_harness.py:160-167`) obtains from
`decision_contract.candidate_skill_paths()` — whose repository-layout fallback is
`<repo>/orca-worker-reviewer-orchestration/SKILL.md` (`decision_contract.py:153`, constant at `:137`) and
whose override env is `ORCA_SKILL_DIR` (`:135`). Importing `orca_runtime_harness` also *loads SKILL.md from
disk at import time* (`:169-170`: `SKILL_MD_PATH`, `REVIEWER_VERDICT_CONTRACT`).

**추론 — The standalone prompt is bound to the EXISTING Skill's name and file.** A machine with only the new
Skill installed would resolve `candidate_skill_paths()` to `<new-skill>/SKILL.md` via the *installed-layout*
candidate (`decision_contract.py:151`, `here.parent.parent / "SKILL.md"`) — which works — but the
repository-layout candidate and the fail-closed message both name the old Skill. So the dependency is **name-
bound, not runtime-bound**, and is removed by parameterising one constant (§4).

### 6.2 Sharing Task Context / Review Context / Quality Gate / Risk / Decision Contract without duplication

**사실** All five blocks are produced by one function, `dispatch_context` (`:1719-1881`), from:
`build_task_boundary` (`task_context.py:339`), `build_reviewer_context`, `build_quality_gate_context`,
`build_risk_context`, `build_agent_routing_context`, and
`decision_contract.contract_projection(resolve_policy())` + `render_worker_contract` (`:1860-1870`). The
docstring at `:1767-1774` states why both roles must come from **one** resolution.

**설계 제안 — compare three ways to share it.**

| option | what it means | cost | verdict |
|---|---|---|---|
| **O1 Extract to a neutral module** | move `dispatch_context` + its five builders into a runtime-neutral module both `orca_runtime_harness` and `launcher` import | one move, one import rewrite in two modules, mirror re-sync; no behaviour change | **recommended** |
| O2 Keep in `orca_runtime_harness`, keep the deferred import | status quo | the new Skill must ship a module named `orca_runtime_harness` whose 9659 lines are 95% Orca CLI driving | rejected — it is exactly "an Orca-named required dependency" |
| O3 Fork a standalone copy | a second renderer | **two prompt contracts free to drift** — the defect `:1767-1774` exists to prevent | rejected; the request forbids duplication |

**사실 (O1 is cheap).** The prompt-contract functions `dispatch_context` imports from
`task_context`/`decision_contract` are already in separate, Orca-free modules; what lives in the harness is the
*assembly*, plus the three module-level constants in §6.1.

### 6.3 The six additional consistency questions

**사실 — (1) WORKER.md / REVIEW.md vs the run-scoped artifact contract: INCONSISTENT.** The standalone prompt
instructs *"write a short report to WORKER.md in the working directory"* (`launcher.py:2268`) and *"write your
findings to REVIEW.md in the working directory"* (`:2278`); on a correction it says the findings *"are recorded
in REVIEW.md in the current working directory"* (`:2259`). The **same prompt's** `artifact_contract` names
`artifacts/runs/<run_id>/<PHASE>.md` for a worker and `artifacts/runs/<run_id>/REVIEW_<PHASE>.md` for a
reviewer (`task_context.py:297-336` → `artifact_identity.artifact_basename:127-160`). `grep -rn "WORKER\.md\|REVIEW\.md"`
over non-test `scripts/` returns **only** those three prompt strings and `os37_r10_real_agent.py:478,510` —
**nothing in production reads either file.**
**추론** The agent receives two artifact contracts, and the one the engine's own identity rules name is not the
one the prose tells it to write. A role-aware port must not inherit this.

**사실 — (2) Final-Reviewer-only contract: PARTIALLY delivered.** `_STANDALONE_PROMPT_ROLE`
(`launcher.py:2164-2166`) maps `FINAL_REVIEWER → "final_reviewer"`, and
`artifact_identity.contract_phase` correctly renders the contract for the `final_review` phase
(`:98-108`), so the gate record and the artifact path are right. But `dispatch_context:1779-1780` computes
`is_reviewer = role.endswith("reviewer")` and then `current_role = "reviewer"` — i.e. the Final Reviewer gets
**the ordinary Phase Reviewer's context block**, and the composer's `else` branch (`launcher.py:2271-2279`)
renders **the identical reviewer instruction** for both. **추론** Nothing in the standalone prompt tells a
Final Adversarial Reviewer that it is one, or carries the §17 Final-Adversarial-Review-specific obligations
the Skill defines (`SKILL.md:2304+`).

**사실 — (3) Correction and validation-repair inputs.** The composer calls `dispatch_context` with
`repair_instruction=` but **never** with `findings=`, `resolutions=` or `evidence=` (`launcher.py:2238-2245`).
Consequences, each verified at `orca_runtime_harness.py:1797-1822`: `previous_findings` is empty;
`approved_baseline` is `evidence.approved_baseline` on a default-constructed `WorkflowEvidence()` (`:1806`);
`current_delta` falls back to the worker artifact path; `new_claims` and `validation` are empty. For a
**validation repair** the structured defect *is* delivered — `render_repair_instruction` (`:1871-1874`) over
`REPAIR_INSTRUCTION_KEYS = ("attempt", "max_attempts", "defects")` (`contracts.py:57`).
**추론** So form repairs carry their defect; **content corrections carry no structured findings at all.**

**사실 — (4) Approved baseline + previous findings: NOT delivered on the standalone path.** Same citation.

**사실 — (5) `project_root` / worktree / drill-down: INCONSISTENT.** `--project-root` reaches
`build_standalone_prompt_composer`'s quality-profile resolution (`launcher.py:2222-2228`; the round-7 item-7
comment at `:2210-2221` records that it used to be *accepted and IGNORED*). It does **not** reach
`drill_down`, which `dispatch_context:1821` hard-codes to `(str(PROJECT_ROOT),)`, and
`orca_runtime_harness.py:131` defines `PROJECT_ROOT = Path.cwd() if _INSTALLED_LAYOUT else REPO_ROOT` —
`REPO_ROOT` being `<this repository>` (`:118`). Separately, the profile's `worktree` is frozen to the
launching process's absolute cwd (`launcher.py:274-333`, `build_standalone_adapter:2331-2350`) and the
round-8/R3 comments at `:2337-2350` record that before that fix *"every agent a shipped `run_workflow.py
--adapter standalone` launched ran in the LAUNCHER's working directory, whatever worktree the profile declared."*
**추론** Three roots are in play — the quality-profile root, the frozen worktree, and the reviewer's drill-down —
and only the first two are launch-controlled. In the repository layout the third is the orca-skills repo.

**사실 — (6) Policy and quality-profile re-interpretation after recovery: SOUND.** The whole composition
record — objective, phases, risk, **absolute** `project_root`, role instructions — is persisted
(`prompt_composition_record:1552-1578`), content-addressed (`:1585-1592`), archived
(`:1600-1636`), bound into the authority (`:653-671`) and rebuilt by exactly one function
(`composer_from_composition:1688-1702`). `refuse_foreign_composition` (`:4101-4124`) and
`standalone_recovery_composition` (`:4010-4100`) refuse a composition that is not this run's.
**추론** A recovered run re-resolves the quality profile under the same absolute root and rebuilds the
identical renderer, or refuses by name. This is the strongest part of the standalone contract.

**사실 — (7) Audit and final-review provenance without any Orca command: YES, with one caveat.**
`audit.py`/`audit_wrapper.py`, `standalone_journal.py`, `artifact_identity.py`, `checkpoint_store.py`,
`durable_store.py` and `runtime_state.py` are plain-filesystem, stdlib-only, and carry no Orca symbol
(evidence `10-*.json`: `imports_orca_module` empty, `orca_cli_string_hits` 0 for all of them).
`docs/conformance/OS37_CONFORMANCE.md` AC-37-12 is met by a **stranger-process** re-read.
**사실 (caveat)** The Skill's `## Final Result` template requires an `## Orca Orchestration State` section
(`SKILL.md:2264`) — a reporting-layer, not an execution-layer, Orca dependency.
**미검증** Whether the `final_review_audit/<dispatch_key>/` record described in `README.md:153` — whose
`input.md` is *"the retained redacted Task spec **Orca** stored for that dispatch"* — has a standalone
equivalent is **not established**; §15 claim U4.

---

## 7. Model Verification Feasibility

### 7.1 Selection vs verification — the distinction, stated first

**사실** Four different things, which this repository already keeps apart on the Orca path and which the
request requires be kept apart:

1. **launch arguments** — what argv was composed (`standalone_drivers.ClaudeDriver.argv`);
2. **CLI-reported identity** — what the CLI's structured stream says, e.g. the `message.model` field
   `standalone_drivers.py:354-357` already validates against `_PLACEHOLDER_MODEL` (`:283`) and rejects
   `"<synthetic>"` (`:316`);
3. **actually applied model** — what the server used;
4. **server-independent evidence** — a second, independent proof.

**사실** `agent_profile.py:119-122` names the evidence vocabulary: *"closed, ordered, six members. `verified`
is the ONLY admissible evidence of model identity … an unverified model never proves Worker/Reviewer
independence."*

### 7.2 What exists where

**사실** On the **Orca** path: Gate A at profile validation, Gate B before both delivery acts, the pre-pass
`verify_model_identity`, pair admission, the reuse gate's model conditions and ledger model provenance — all
enumerated with line citations in `docs/OS-14-claude-driver-design.md:2068-2074`, and the
`MODEL_SELECTION_VERIFIED_CAPABILITY` token at `agent_profile.py:197`.

**사실** On the **standalone** path: **nothing**. `docs/OS-14-claude-driver-design.md:2070` records it as
*"absent: no `MODEL_SELECTION_*`, no ticket, no evidence state, no pair admission"*. I verified this
independently rather than copying it: `grep -rln "MODEL_SELECTION\|model_selection"` over the engine and
`scripts/` returns `launcher.py`, `pause_store.py`, `orca_adapter.py`, `contracts.py`, `fake_adapter.py`,
`agent_profile.py`, `orca_runtime_harness.py`, `validate_skills.py` — **no `standalone_*` module** — and
`grep -c model_selection_verified standalone_adapter.py` is `0` (evidence D6).

**사실** `StandaloneProfile` **cannot express a model**: `standalone_profile.py:580-589` records that the
`model_selector` field, its dataclass and its preflight branch were **removed** in OS-49 review M4 because
*"the field is absent from the loader's closed key set, no loader, archive, digest or round-trip path carries
it"* and *"a configuration surface a normal user could not load … reads like a supported option"*; the absence
is locked by `scripts/test_os49_driver_seam.py`.

**사실** The host CLIs **do** support `--model`/model config — but that is argument composition (layer 1), and
`INSTALL.md:31-35` states the current position explicitly: *"when generic `claude` and `codex` commands are
selected, model selection is the responsibility of each CLI's current configuration; the Skill does not choose
or guarantee a model."*

### 7.3 OS-37 `launch_with_prompt` vs OS-49 verification-before-delivery

**사실** `DELIVERY_MODES = ("launch_with_prompt", "post_ready_delivery")` (`standalone_profile.py:74`), with no
default — the empty string is refused at construction (`:537-541`). Under `launch_with_prompt` **the real work
is handed over at process creation**: the prompt is in the argv/stdin of `execve`.

**사실** `docs/conformance/OS37_CONFORMANCE.md` DR-9 records that **neither installed CLI declares
`post_ready_delivery`**: M-6 and M-9 measured that with stdin held open and empty for 8 s both emit zero bytes,
so *"neither has a wait-for-input state and there is nothing on this host to establish it against"*; the mode is
exercised only against `scripts/fixtures/os37/bin/os37-waiting-cli` and is recorded **not established**.

**추론 — The structural conflict.** Verification-before-delivery requires an observable pre-work state in which
the CLI's reported identity can be read **before** the task is handed over. `launch_with_prompt` has no such
state by construction. So on the two CLIs actually installed, OS-49's ordering is **not achievable today** in
the shipped delivery mode. What *is* achievable is **verification-before-settlement**: read the structured
`message.model` the driver already parses (`standalone_drivers.py:354-357`) and refuse the settlement if it does
not match the request. That is a weaker guarantee and must be labelled as such, not reported as OS-49 parity.

### 7.3a Worker/Reviewer independence is a CATEGORICAL invariant, and it decides what may ship

This subsection is new in iteration 2 and replaces iteration 1's much weaker treatment (review finding F-002).

**사실 — the rule is categorical, on both runtimes, at every schema version.**
`scripts/agent_profile.py:1200-1207`: *"The rule below is CATEGORICAL: it applies to every materialized
Worker/Reviewer pair, **on both runtimes**, at every schema version including v1 — O2 buys PARSING isolation,
never policy isolation."* `SKILL.md:719-756` states the same in the Skill contract, including that a `version: 1`
profile naming the same command on both sides of a MEDIUM/HIGH phase pair is refused
`WORKER_REVIEWER_MUST_DIFFER` **before the Run is created**.

**사실 — the rule has exactly three answers** (`agent_profile.py:1222-1313`,
`effective_identity_admission`, reading `(command, model, model_evidence_state)` and nothing else). **It is not
the first check, however:** `validate_effective_identity` refuses a declared model with
`AGENT_MODEL_NOT_SUPPORTED` at `:1553-1564` **before** it calls this rule at all, whenever the run carries no
`MODEL_SELECTION_VERIFIED_CAPABILITY` (§7.3b). The table below is the rule's own answers, reached only past
that precondition:

| condition | answer | citation | stage (§7.3b) |
|---|---|---|---|
| the two **commands differ** | `independent` | `:1276-1277` (Row 1) | 1 |
| same command, either side `unverifiable` | `refused` / `AGENT_MODEL_NOT_SUPPORTED` | `:1280-1281` (Row 9) | 1 |
| same command, either side carries **no model** | `refused` / `WORKER_REVIEWER_MUST_DIFFER` | `:1283-1286` (Rows 4, 8) | 1 |
| same command, both `requested` and the declared models are **equal** | `refused` / `WORKER_REVIEWER_MUST_DIFFER` | `:1300-1309` (Rows 3', 7) | 1 |
| same command, both `requested` and the declared models **differ** — **and the run carries the capability** | **`pending_model_verification` — "NOT a pass … an OBLIGATION"** | `:1300-1309` (Rows 3', 7) | 1 |
| same command, both **`verified`** and the resolved models **differ** | `independent` | `:1291-1298` (Rows 2, 3) | **2** |
| same command, both **`verified`** and the resolved models are **equal** | `refused` / `WORKER_REVIEWER_MUST_DIFFER` | `:1293-1297` (Rows 2, 3) | **2** |
| everything else — failed, `mismatch`, `stale` or partial evidence | `refused` / `WORKER_REVIEWER_MUST_DIFFER` | `:1311-1313` (Rows 5, 6, 10, 11) | **2** |

**추론 — the `stage` column is load-bearing, not decoration.** The same answer appears in both stages
(`independent` at `:1276-1277` *and* `:1291-1298`; `refused` in four places across both), so an answer name
alone fixes neither *when* the decision was taken nor *what its failure guarantees*. §7.3b derives that; this
table is the condition→answer half only.

**사실 — a `pending` pair must be positively verified BEFORE the first delivery of either role.**
`SKILL.md:741-753` fixes the lifecycle order (`create/attach BOTH sessions → request + positively verify
(worker) → request + positively verify (reviewer) == pair admission → deliver the first task`) and states that
a delivery attempted without the counterpart's verified record is refused `model_selection_pair_unadmitted`
*"그 시점에 `worker-start`/`dispatch`/`terminal send`는 하나도 실행되지 않는다"*.
`agent_profile.py:1593-1601` is the same statement in code: `ADMISSION_PENDING_VERIFICATION` is
*"NOT a pass, and deliberately not phrased as one"*.

**사실 — applying that rule to today's standalone path yields `refused`, not "undeclarable".** With one
profile per run (§5.1) both roles resolve to the **same command**, and the profile cannot carry a model at all
(`standalone_profile.py:580-589`), so `declaration_evidence_state("") == MODEL_EVIDENCE_NONE`
(`agent_profile.py:1340-1342`) and the branch at `:1283-1286` returns
`(ADMISSION_REFUSED, WORKER_REVIEWER_MUST_DIFFER)`. A single-profile standalone MEDIUM/HIGH pair is therefore
**not a compliant pair under the repository's own rule.**

**사실 — but the rule currently has no invocation site on the standalone door.**
`validate_effective_identity` is called from exactly two production places:
`skill_policy.py:590` (the Coordinator's door) and `launcher.py:3018` (inside `orca_run_routing`, which only
`build_orca_adapter` calls). A standalone launch constructs no `RunRouting` at all, so Gate A is never even
reached. **추론** The absence of a refusal on the standalone path today is a **missing gate**, not permission;
and `launcher.py:3011-3014` says precisely what that means for a new door:
*"Every validation the Coordinator's door applies must also land here or the shipped launcher becomes a
weaker entrance into the same runtime."*

**추론 — therefore the OS-53 release condition, not a user option.** A new standalone door that admits a
MEDIUM/HIGH run whose required Worker/Reviewer pair is not `independent` — or is `pending` and undischarged —
*is* the "weaker entrance into the same runtime" the repository forbids. Shipping it behind an honest label
does not satisfy the invariant: the invariant is about what is *dispatched*, not about what is *reported*.
Iteration 1's proposals of a "single-profile MVP" and of selection-without-verification as user-selectable
release paths are **withdrawn** for MEDIUM/HIGH risk; §8 MUST-6, §10, §11, §12, §14 and §16 are revised
accordingly.

**사실 — the invariant is satisfiable today, cheaply, and the request's own interface does it.** Row 1 (`:1276-1277`) settles independence on the **command** alone. A cross-provider pair — a `claude`-driver Worker and a `codex`-driver
Reviewer — is `independent` with **no model verification required**, and
`DRIVER_KINDS = ("claude", "codex")` (`standalone_profile.py:40`) already supports both; the R10 evidence
includes exactly such a mixed run (§3.3). The existing Skill's own defaults are cross-command
(`claude-glm` / `claude-gemma`, `SKILL.md:138-139`), and `INSTALL.md:22-30` documents model-pinned wrappers
(`claude-opus` / `codex-sol`) which are distinct commands too.
**추론** So the compliant MVP is **role-aware, cross-command** routing — which is also exactly what
ORIGINAL_REQUEST §1 asks for — and it needs the §5.3 seam but **not** OS-52's verification contract. The pair
that *does* need OS-52 is a **same-command, two-model** pair (e.g. `worker=Fable reviewer=Opus`, both resolving
to the `claude` driver). **사실** Such a pair does not even reach `pending` before OS-52: Gate A's capability
precondition (`:1553-1564`) refuses any required declared model with `AGENT_MODEL_NOT_SUPPORTED` while the run
carries no `MODEL_SELECTION_VERIFIED_CAPABILITY`, and no production driver supplies one (§7.3b). With the
capability it is `pending` until both resolved models are positively verified before first delivery; without
it, it is refused at declaration.

**사실 — a naming consequence worth recording.** In the existing Skill `worker=`/`reviewer=` take agent
**commands** (`SKILL.md:116-124`; `INSTALL.md:17-21` restricts them to a `claude-`/`codex-` prefixed
`[A-Za-z0-9._-]+` token on PATH). In the requested interface
`/worker-reviewer-orchestration worker=Fable reviewer=gpt-6-astra-High` the values are **model** names.
**추론** The new product therefore has to map one user token to a `(command, model)` pair before the
categorical rule can be evaluated at all — and that mapping is OS-52's catalog (§11). Which of the three
admission answers a given invocation gets is decided by that mapping, so the catalog is not a convenience: it
is an input to a safety gate.

### 7.3b Admission is evaluated in TWO STAGES; timing is a property of the stage, not of the state name

Rewritten in iteration 4 (review finding F-005, second round). Iteration 3 replaced one blanket timing
guarantee with three — one per *final state name* — and that is still wrong, for a reason the reviewer located
precisely: **`effective_identity_admission` is a pure function of `(command, model, model_evidence_state)`, so
the same state name is returned at two different points in the lifecycle depending on which evidence states are
fed in.** `independent` comes out at `:1276-1277` (different commands, at declaration) **and** at
`:1291-1298` (same command, both models already `verified` and distinct — which can only be true after both
sessions exist). `refused` comes out at `:1280-1286` / `:1300-1309` (declaration-settled) **and** at
`:1293-1297` / `:1311-1313` (after verification returned equal, mismatched, stale or partial evidence). Timing
therefore belongs to the **evaluation stage**, not to the label.

**사실 — Stage 1 opens with a CAPABILITY PRECONDITION that runs BEFORE the admission rule, and it is the
check iterations 3 and 4 both wrote around.** `validate_effective_identity` (`:1530-1609`) does two things in a
fixed order. **First** (`:1553-1564`), if *any* required entry declares a model and
`MODEL_SELECTION_VERIFIED_CAPABILITY` is **not** in `model_capabilities`, it **raises**
`AGENT_MODEL_NOT_SUPPORTED` — *"model … is declared but no model-selection capability is available for this
run"*. **Only then** (`:1566-1602`) does it call `effective_identity_admission` at all. So a declared model
never reaches the admission rule, and therefore never reaches `pending_model_verification`, unless the run
carries the capability. `model_capabilities` *"defaults to EMPTY, and both real production doors … pass
nothing"* (`:1541-1545`), and the launcher derives it from its injected driver and from nothing else
(`launcher.py:3011-3021`: *"the default `model_driver=None` offers an EMPTY set and a declared model is refused
with AGENT_MODEL_NOT_SUPPORTED before the Run exists"*). The behaviour is locked both ways by
`test_os49_effective_identity.py`: `:350-360` asserts the refusal under the **default** capability set, and
`:323-333` reaches `pending` only by passing `model_capabilities=CAPABLE`.

**사실 — and no pre-OS-52 driver supplies that capability.** `model_selection_capabilities` grants the token
**iff** `select_and_verify` is callable on the driver (`agent_profile.py:1345-1369`). Every definition of
`select_and_verify` in `scripts/` is in a **test module**, except one: `fake_adapter.py:282`, the fake
adapter. There is **no production driver** that implements it, which is exactly what `SKILL.md:712-717` states
in the Skill's own words — *"이 release에서 실제 runtime 경로에는 그런 capability가 없으므로, model을 선언한
profile은 `AGENT_MODEL_NOT_SUPPORTED`로 막힌다. 이는 누락이 아니라 설계된 fail-closed 동작이다"*.

**추론 — the consequence for this analysis, corrected in iteration 5.** Before OS-52 supplies a driver that
can request a selection and positively observe the resolution, **a declared model on a required role is
refused at the declaration stage, before anything is created** — it does not become `pending`, and it does not
reach the stage-2 barrier. §7.3b's stage-1 table therefore begins with the precondition, and `pending` is
marked as reachable **only for a capable placement**.

**사실 — Stage 1: declaration evaluation, before any Run, Task, Dispatch, session or agent process exists.**
After the precondition above, the inputs are declared values only, so every evidence state is `requested` or
`none` (`:1340-1342`: `declaration_evidence_state` returns `requested` for a declared model and `none` for an
absent one), plus `unverifiable` where the placement cannot select or observe a model at all.
`validate_effective_identity` performs no I/O, which is what makes this stage free.

| stage-1 input | outcome | citation | reason code |
|---|---|---|---|
| **any required role declares a model and the run has NO `MODEL_SELECTION_VERIFIED_CAPABILITY`** | **`refused` — nothing is created; the admission rule is never reached** | **`:1553-1564`** | **`AGENT_MODEL_NOT_SUPPORTED`** |
| the two **commands differ** | `independent` — proceed | `:1276-1277` | — |
| same command, either side **`unverifiable`** | `refused` — nothing is created | `:1280-1281` | `AGENT_MODEL_NOT_SUPPORTED` |
| same command, either side carries **no model** | `refused` — nothing is created | `:1283-1286` | `WORKER_REVIEWER_MUST_DIFFER` |
| same command, both `requested`, **equal** declared models | `refused` — nothing is created | `:1300-1309` | `WORKER_REVIEWER_MUST_DIFFER` |
| same command, both `requested`, **distinct** declared models, **and the run HAS the capability** | **`pending_model_verification`** — an obligation, not a pass | `:1300-1309` (reached only past `:1553-1564`) | — (carried forward) |

`agent_profile.py:1240-1241` is what scopes this stage: `ADMISSION_REFUSED` is *"reached before any Run exists
**whenever the declaration alone settles it**"*. The qualifier is the operative clause — it attaches the early
guarantee to stage 1, not to the word "refused".

**사실 — Stage 2: pre-delivery re-evaluation, after BOTH sessions exist and both identities were requested and
verified.** Only a pair that left stage 1 as `pending_model_verification` reaches this stage — which, by the
precondition above, means **only a pair on a capable placement**; without the capability stage 1 has already
refused. Reaching stage 2 requires processes: `agent_profile.py:1242-1246` defines the pending state as *"an OBLIGATION that something
able to observe resolved models must discharge, on RESOLVED values, BEFORE the first delivery of either
role"*, and observing a resolved model requires a process to observe. `SKILL.md:739-741` gives the structural
reason a role-level barrier cannot substitute — *"Worker dispatch는 Reviewer session이 존재하기 전에 일어나므로,
Worker 쪽 barrier에는 비교할 counterpart가 없다"* — and `:743-749` fixes the order:

```text
create/attach BOTH sessions
  -> request model selection + positively verify   (worker)
  -> request model selection + positively verify   (reviewer)   == pair admission
  -> deliver the first task                        (either role)
```

| stage-2 input | outcome | citation | reason code |
|---|---|---|---|
| both `verified`, resolved models **distinct** | `independent` — **deliver** | `:1291-1298` | — |
| both `verified`, resolved models **equal** | `refused` — **no task delivery** | `:1293-1297` | `WORKER_REVIEWER_MUST_DIFFER` at the rule; `model_selection_pair_unadmitted` at the delivery barrier |
| verification failed, or evidence is `mismatch` / `stale` / partial (one side verified, one not) | `refused` — **no task delivery** | `:1311-1313` | same pair |

The two reason codes are at different layers and both are real: the rule answers
`WORKER_REVIEWER_MUST_DIFFER`, and the runtime's pre-delivery barrier refuses the delivery itself with
`model_selection_pair_unadmitted` (`SKILL.md:751-753`), at which point *"`worker-start`/`dispatch`/`terminal
send`는 하나도 실행되지 않는다"*. `agent_profile.py:1593-1601` names the same split from the gate's side: the
declaration gate *"structurally cannot discharge"* the obligation and the pre-delivery barrier is what does.

**사실 — what each stage guarantees on failure.** Stage 1 guarantees that **nothing is created**: no Run, Task,
Dispatch, session or agent process. Stage 2 guarantees that **no task is delivered** — no `worker-start`, no
`dispatch`, no `terminal send` — while the two pre-work sessions its own contract required *do* exist and are
torn down by the existing ownership path. Stage 2 does **not** guarantee that no process existed, and nothing
in this analysis claims it does. `SKILL.md:753-755` adds the fail-closed consequence for a path that cannot
hold both sessions open at once: it *"같은 command의 model-aware pair를 routing할 수 없다"* — the route is
refused, never degraded.

**추론 — two consequences worth stating explicitly, because iterations 2 and 3 each got one of them wrong.**
(i) A state name alone never tells you when a decision was taken or what its failure guarantees; the pair
(stage, state) does. (ii) Row 1 (`:1276-1277`) is evaluated first in both stages, but a pair that reaches
stage 2 is by definition same-command, so Row 1 is only ever a *stage-1* transition in practice — which is why
the cross-command MVP never enters stage 2 at all.

**추론 — what this costs the MVP: nothing.** The cross-command MVP (§11) is settled entirely in stage 1, so the
strongest guarantee — nothing is created — applies to exactly the path OS-53 ships first; the stage-2
guarantee applies only to the same-command two-model path that waits for OS-52 (§16 D2). **미검증:** whether a
standalone session can be created and its model positively verified *without* delivering work is not
established for either installed CLI — the same question as §15 U5 and the `post_ready_delivery` DR-9 residual
(§7.3). It is a precondition of **WP-13** (the verification legs), **not** of WP-4a (stage 1, which includes
the capability precondition and is what actually refuses a pre-OS-52 declared model).
**사실 — and WP-4b is not the pre-OS-52 refusal path, contrary to what iteration 4 claimed.** WP-4b is the
stage-2 refusal-only barrier **for capable placements**; because stage 1's precondition refuses a declared
model when no capability exists, WP-4b is **unreachable on a real pre-OS-52 run**. It is still built with the
MVP — so the barrier exists and its refusal direction is asserted against a capable fixture driver, the way
`test_os49_effective_identity.py:323-333` already supplies `CAPABLE` — but the pre-OS-52 refusal of a declared
model happens at WP-4a, with `AGENT_MODEL_NOT_SUPPORTED`, not at WP-4b.

### 7.4 Four candidates — investigated, NOT adopted

**설계 제안 / 미검증.** Each is a candidate the request says to investigate and not adopt.

| candidate | what it would be | what already supports it | what is unverified |
|---|---|---|---|
| **Typed direct CLI launch** | a declared `--model`-shaped flag in the profile's `required_flags`, asserted present in the installed binary's `--help` at preflight | `standalone_profile.py:496-501` already declares flags and `standalone_preflight` already refuses `profile_flag_unsupported` on version drift | **미검증** whether each installed CLI's model flag exists, is spelled as assumed, and accepts the alias names the request lists. **No probe was run.** |
| **Post-ready delivery** | reach an observable state, verify identity, then deliver | both modes are implemented and wired (`standalone_profile.py:74-85`) | **사실** not established on either installed CLI (DR-9). Adopting it would require a CLI that has a wait-for-input state. |
| **Provider-specific structured verification** | read the CLI's own machine channel for the applied model | `standalone_drivers.py:354-357` already validates `message.model` and rejects placeholders; `ResultBodySelector` (`standalone_profile.py:345-381`) already locates typed records | **미검증** whether the field reflects the **applied** model rather than the requested one — layer 3 vs layer 2. This is the crux. |
| **Reuse OS-14 launch lease / hosted verification** | the PR #38–40 launch-lease + hosted control channel | `lease_keeper.py` (300), `launcher.py:2434-2518` (`_execution_authority`, `_authority_keeper`), `docs/OS-14-claude-driver-design.md:1180-2063` | **사실** it was designed for the **Orca** adapter seam; `docs/OS-14-claude-driver-design.md:2098-2104` states *"Standalone-only is never Orca integration"* and the change scope explicitly says **"No change to … `standalone_*`"** |

**사실 — Effort is never independence evidence.** `agent_profile.py:186-191` records that the identity is the
*effective (command, resolved model)* pair and *"there is deliberately no"* effort component in it. Two
`gpt-6-astra-*` levels are the same model at two efforts and must not be reported as two models.

**사실 — The user-facing names are requirements, not verified ids.** `Fable`, `Opus`, `Sonnet`, `Haiku`,
`gpt-6-astra-Low..Ultra` appear nowhere in this repository. `agent_profile.py:111-118` defines only a model
token *shape* (deliberately separate from the command pattern), not a catalog. Nothing resolves an alias to a
fully-qualified id. **No model was launched, probed or named in this ANALYSIS.**

---

## 8. Recovery and Safety Prerequisites

### 8.1 What standalone operation actually supports today

| capability | status | evidence |
|---|---|---|
| Run status | **partial** | `watchdog status` folds the ledgers and *"takes no claim"* (`launcher.py:3914-3917`); `discover` lists paused runs read-only (`:3529-3531`); `StandaloneSession.status` (`standalone_runtime.py:3801`). **No single per-run status verb.** 사실 |
| Human clarification | **yes, opt-in** | `clarification_protocol.py` (1393) ships inside the Skill (`release_manifest.py:105`); `--approval-authority {none,artifact}` (`launcher.py:3177-3189`), default `none`, deliberately opt-in because *"declaring the capability on a run no human is watching would assert an authority that does not exist"*. 사실 |
| Durable pause / resume | **yes** | OS-31 `discover`/`resume` (`:3525-3578`); `FileCheckpointSaver` installed by default (`INSTALL.md:263-268`); `resume` is digest-fenced on the profile (`:3576-3578`). 사실 |
| Cancellation | **yes** | `resume --cancel` / `--abandon` (`:3540-3542`); exit codes 5/6 (`INSTALL.md`). 사실 |
| Process ownership | **yes, strongest area** | `standalone_identity.OwnershipRecord` — every field required, no defaults; the four tty-scoped refusals; the `Permit` token that `test_os37_pty_supervisor.py` proves no other module can construct (OS37_CONFORMANCE AC-37-01/02/10/13). 사실 |
| Watchdog observation | **yes** | `watchdog_observation.StandaloneRunObservation`; AC-37-17 **met**. 사실 |
| Stale run recovery | **yes, LangGraph-conditional** | `watchdog once/run`, `recover` with `--adapter standalone` (`:3909-3980`); `recovery_store.claim` / `runtime_state.claim` with exactly one `CREATED` per scope, proven across a separate interpreter. 사실 |
| Out-of-band recovery | **yes** | `rediscover` from a stranger process (`standalone_runtime.py:4145-4150`); `recover` *"shares no state with the watchdog and works with it stopped"* (`:3941-3943`). 사실 |

### 8.2 Responsibility split vs OS-43 / OS-46 / OS-47 / OS-6

**추론 (bounded by 미검증, see §15 U1).** OS-43 owns the Supervisor core — discovery, classification,
observation, retry budget, coordinator liveness, and the one-shot CLI — and it is implemented
(`watchdog_*.py`, `coordinator_liveness.py`, `launcher.py:3909-4502`, 13 `test_os43_*` modules). OS-6
(Progress/Idle/Nudge) is `docs/ROADMAP.md:197` Milestone 3, **planned**, and is the natural owner of a
human-facing per-run status/nudge surface. **미검증** OS-46 and OS-47 cannot be scoped from this repository:
see §15 U1.

### 8.3 The safety items that MUST close before a safe standalone MVP

**추론 — selected from the repository's own recorded open items**, because the OS-47 ticket list is not
available here (§15 U1). Each is 사실-grounded; the *selection* and the MUST/SHOULD split are 설계 제안.

**MUST-1 — "no LangGraph ⇒ no recovery" must be a refusal at install/launch, not a discovery at crash time.**
`docs/conformance/OS37_CONFORMANCE.md:195-197`: *"A standalone deployment without the pinned LangGraph runtime
gets no recovery. The recovery path refuses by name before any claim."* 사실. The runtime is **required** to
execute the graph at all (`--check-runtime`, `INSTALL.md:255-258`), so an MVP that ships standalone-by-default
must make LangGraph a hard install prerequisite with a verified check, not an optional extra.

**MUST-2 — one artifact contract in the prompt.** §6.3(1). Shipping a product whose prompt names two different
artifact contracts guarantees that half the correction rounds read a file the contract never promised. 사실.

**MUST-3 — structured findings must reach the correction Worker.** §6.3(3). Today a standalone content
correction is driven by a sentence, not by data. 사실. This is a *correctness* prerequisite for the bounded
correction loop, not polish.

**MUST-4 — `drill_down` must follow the launch's project root.** §6.3(5). A reviewer pointed at the wrong tree
is an unsound review. 사실.

**MUST-5 — the Final Reviewer must receive the Final-Adversarial-Review contract.** §6.3(2). The request keeps
"Mandatory Final Adversarial Review" as a retained policy; a Final Reviewer that is handed the ordinary phase
reviewer block has not received it. 사실.

**MUST-6 — the standalone door must ENFORCE the categorical Worker/Reviewer independence rule at BOTH
evaluation stages.** §7.3a, §7.3b.
**사실**: the rule is categorical "on both runtimes" (`agent_profile.py:1200-1207`); a single-profile pair
evaluates to `ADMISSION_REFUSED` / `WORKER_REVIEWER_MUST_DIFFER` (`:1283-1286`); and the standalone door has
no invocation site for it today.

**사실 — timing is a property of the EVALUATION STAGE, not of the final state name** (corrected in iteration 4,
review finding F-005 second round; derived in §7.3b). `effective_identity_admission` is pure over
`(command, model, model_evidence_state)`, so it returns `independent` at `:1276-1277` **and** at `:1291-1298`,
and `refused` at `:1280-1286` / `:1300-1309` **and** at `:1293-1297` / `:1311-1313`. The door must therefore
implement two checks, not three state branches:

* **Stage 1 — declaration evaluation, before any Run, Task, Dispatch, session or agent process is created.**
  It must call **`validate_effective_identity`** (`:1530-1609`), not `effective_identity_admission` directly,
  because the first thing that function does is the **capability precondition** (`:1553-1564`): any required
  role declaring a model with no `MODEL_SELECTION_VERIFIED_CAPABILITY` in the run is refused
  **`AGENT_MODEL_NOT_SUPPORTED`**, and the admission rule is never reached. Only past that precondition do the
  admission answers apply: cross-command ⇒ `independent`, proceed (`:1276-1277`); same command with an
  `unverifiable` placement ⇒ `refused` / `AGENT_MODEL_NOT_SUPPORTED` (`:1280-1281`); same command with a
  missing model, or with equal declared models, ⇒ `refused` / `WORKER_REVIEWER_MUST_DIFFER` (`:1283-1286`,
  `:1300-1309`); same command with **distinct** declared models **on a capable placement** ⇒
  `pending_model_verification`, carried to stage 2 (`:1300-1309`). On a stage-1 refusal **nothing is created**;
  `agent_profile.py:1240-1241`'s *"whenever the declaration alone settles it"* is what scopes that guarantee to
  this stage. **Before OS-52 no production driver supplies the capability** (`select_and_verify` is defined only
  in test modules and in `fake_adapter.py:282`; `SKILL.md:712-717` states the same), so a pre-OS-52 declared
  model is refused **here**, at declaration.
* **Stage 2 — pre-delivery re-evaluation, after BOTH sessions exist and both identities were requested and
  verified.** Only a pending pair reaches it — hence only a **capable** placement — and reaching it requires
  processes (`SKILL.md:743-749`).
  Both `verified` and distinct ⇒ `independent`, deliver (`:1291-1298`). Both `verified` and equal, or any
  failed / `mismatch` / `stale` / partial evidence ⇒ `refused` (`:1293-1297`, `:1311-1313`) and the delivery is
  refused `model_selection_pair_unadmitted` (`SKILL.md:751-753`). The guarantee here is **no task delivery** —
  no `worker-start`, `dispatch` or `terminal send` — **not** that no process existed, and MUST-6 does not claim
  it does.

**추론**: a MEDIUM/HIGH standalone run must therefore either (a) resolve a required pair to **distinct
commands**, settled in stage 1 before anything is created, or (b) — **only on a run that carries
`MODEL_SELECTION_VERIFIED_CAPABILITY`** — resolve same-command distinct models, pass stage 1's precondition and
admission rule as `pending`, create/attach both pre-work sessions, and be re-evaluated at stage 2 **before the
first task delivery of either role**, delivering only on `independent` and refusing otherwise. **추론 — before
OS-52, route (b) does not exist**: no production driver supplies the capability, so stage 1's precondition
refuses the declaration with `AGENT_MODEL_NOT_SUPPORTED` and the compliant pre-OS-52 product is route (a)
only. Declining the invariant,
labelling it, or reporting role-separation as pair independence is not an option: `launcher.py:3011-3014`
requires that every validation the Coordinator's door applies also land on the shipped launcher's door, and
`standalone_adapter.py:10-26` / AC-37-15 are the capability-honesty rule that a declared-but-unbacked guarantee
violates. This is a **release acceptance condition** (§14 AC-11), not a sequencing preference. Stage 1 —
**including the capability precondition** — is **WP-4a**; the stage-2 refusal-only barrier for capable
placements is **WP-4b** (built with the MVP, but **unreachable on a real pre-OS-52 run**); and the verification
legs that let stage 2 ever reach `independent`, and that first make WP-4b reachable, are **WP-13** (§12).

**SHOULD (named, not MUST) —** DR-9 `post_ready_delivery` real-CLI behaviour (not established, and not needed
while `launch_with_prompt` is the shipped mode); DR-2/DR-10 the one-instruction unsafe window (already
fail-closed to BLOCKED, and `:DR-10` records that as *"the correct direction, and … a deliberate cost"`);
D7.3 leg 3 inherited-`HOME` config reachability (named, with the `sandbox` `HomePolicy` branch already
implemented and selectable); PR-1 the Orca path's `build_state`/`capabilities()` reconciliation (*"Closed for
the STANDALONE path only, by `build_standalone_state`"*). 사실 for each status; 추론 for the MUST/SHOULD split.

**사실 — Nothing above deprioritises or routes around an existing safety defect.** The three separate defects
the request names are cited in §1 and §15 and are untouched by this analysis. In particular: the OS-51 CI
failure was not reproduced, worked around, skipped or re-run; the Decision Gate mismatch was *confirmed* and
left in place; and MUST-1 raises rather than lowers the standalone bar.

---

## 9. Independent Skill Packaging Gap

### 9.1 The two-Skill-fixed contract

**사실** `release_manifest.py:11-15`: `ORCHESTRATION_SKILL_NAME = "orca-worker-reviewer-orchestration"` and
`SKILL_NAMES` is a literal 2-tuple with `"orca-worker-reviewer-loop"`. `INCLUDED_ROOTS = (".github", "docs",
"scripts", *SKILL_NAMES)` (`:45`). `required_skill_paths(skill_name)` (`:101-141`) returns `SKILL.md`,
`reviews/common.md`, the 7×2 phase templates/reviews, and **only `if skill_name == ORCHESTRATION_SKILL_NAME`**
the `tools/` payload: `run_logging.py`, `clarification_protocol.py`, `run_workflow.py`, the six-module
`DECISION_CONTRACT_CLOSURE`, the three-module `ORCA_RUNTIME_CLOSURE`, and every
`tools/deterministic_workflow/**.py` by `rglob`.

**사실** `verify_source_tree` (`:159-208`) computes `required` as the union over `SKILL_NAMES` and then raises
`unexpected Skill package files` for any packaged file under a `SKILL_NAMES` root that is not in `required`
(`:174-181`). **추론 — The consequence for a third Skill is worse than a validation failure: it is silence.**
A new `worker-reviewer-orchestration/` directory is not in `SKILL_NAMES`, therefore not in `INCLUDED_ROOTS`,
therefore `release_files` never walks it, therefore `packaged_skill_files` never sees it — **the new Skill is
simply absent from the release archive and nothing fails.**

**사실** `validate_skills.py:35-39` `SKILL_DIRS` is the same 2-tuple; `:116` `LIFECYCLE_SKILL_DIR` is the
orchestration dir; and ~16 assertions are of the form *"orca-worker-reviewer-loop: must not contain the
orchestration lifecycle contract"* (`:1680-1684, 1916-1925, 1994-1998, 2064-2068, 2128-2133, 2216-2221,
2300-2308, 2404-2409, 3735-3743`). It passed 922 checks at this baseline (evidence B3).
**추론** These are *pairwise* assertions between exactly two documents. A third Skill needs a declared relation
to each (is it a lifecycle skill? must it carry the final-review contract?), or the validator will either
ignore it entirely or mis-apply the loop-skill prohibitions to it.

**사실** `validate_workflow_graph_docs.py:16` hard-codes
`SKILL = ROOT/"orca-worker-reviewer-orchestration"/"SKILL.md"` and checks exactly one
`workflow-graph-contract` block and one `workflow-control-plane` block against the engine's own constants.

### 9.2 Can a machine with ONLY the new Skill installed run it?

**추론, from 사실.** Yes for the engine, no for the Coordinator, today:

* **사실** the engine's import closure is self-contained in the flat `tools/` layout (evidence C1/C2/C3) and
  `release_manifest`'s two closure lists exist precisely so an installed tree needs no repository `scripts/`
  (`:47-70`, with AST-recomputing tests);
* **사실** `decision_contract.candidate_skill_paths:151` resolves `<skill root>/SKILL.md` from the installed
  layout, so policy resolution works with only the new Skill present;
* **사실** `INSTALL.md:252-258` already documents the engine entrypoint as living inside the Skill;
* **사실** but the Stop-hook registration in `SKILL.md:2951` names
  `orca-worker-reviewer-orchestration` in **three** of its four candidate roots
  (`$CLAUDE_PROJECT_DIR/orca-worker-reviewer-orchestration`,
  `$CLAUDE_PROJECT_DIR/.claude/skills/orca-worker-reviewer-orchestration`,
  `$HOME/.claude/skills/orca-worker-reviewer-orchestration`), so a machine with only the new Skill installed
  would fall through to the refusal branch;
* **사실** and the Coordinator contract itself (`SKILL.md:45-74`) requires Orca.

**설계 제안 — two class-1 mechanisms the new Skill must not route into — M3 and M4 of §3.1a (added in iteration 2).** The §3
reclassification found that two of the three `orca` process boundaries live outside `orca_runtime_harness`:
`turn_boundary._default_runner` (`:228-240`, reading `orchestration task-list` / `worker-list` / `gate-list`
at `:370-380`, `:703-712`) and `run_logging._run_orca_json` (`:1534-1548`, reached from the Final Review
audit's `capture_stored_task_spec`). Both ship **inside** the engine payload (`turn_boundary.py` is in
`tools/deterministic_workflow/`; `run_logging.py` is an explicitly required `tools/` file,
`release_manifest.py:105`). **추론** So "only the new Skill installed" is not by itself enough: the new
Skill's **turn boundary** must derive its verdict from run-scoped state rather than from an Orca listing, and
its **final-review audit** must be written with the capture disabled (or with a non-Orca input source) — the
writer already supports that (`capture=False` → `CAPTURE_DISABLED_ERROR`, §15 U4). Neither is a code removal;
both are composition choices the new Coordinator contract has to state. Recorded here because §9.2's answer
would otherwise read as "yes for the engine" when two engine-resident mechanisms can still reach for `orca`.

### 9.3 Single source of truth vs mirror parity — three options compared

**사실 (the current mechanism).** The mirror is byte-identical today (evidence C4) and
`test_installed_contract_modules_are_self_contained` / `test_installed_orca_runtime_is_self_contained`
recompute the closures by AST walk so a new import fails the test until the manifest is updated
(`release_manifest.py:56-70, 118-126`).

**설계 제안.**

| option | mechanism | pro | con |
|---|---|---|---|
| **P1 Three mirrors of one `scripts/`** | add the new Skill to `SKILL_NAMES`; `required_skill_paths` grows a *set* of tools-bearing skills instead of one name | smallest diff; the parity test already exists and already generalises | three byte-identical copies of ~72k lines in the repo and in the archive |
| **P2 One shared payload, symlink/copy at build** | the new Skill's `tools/` is generated from `scripts/` at build time | one source of truth in the tree | `release_manifest.release_files:152-154` **raises on symlinks**; a generated directory is not reviewable in a diff; `cp -R` installation (INSTALL.md) breaks |
| **P3 A real Python package both Skills depend on** | `pip install worker-reviewer-engine` | textbook | breaks *"only the standard library"* (`docs/COMPATIBILITY.md` via `STANDALONE_CLI_ADAPTER_PLAN.md:22-31`) and the `cp -R` install model; a product decision, not a refactor |

**추론** P1 is the only option that changes no stated project policy. Its cost (a third copy) is already paid
once for the second copy, and is mechanically enforced rather than trusted.

### 9.4 Host scope

**사실** The install target is `~/.claude/skills` (`INSTALL.md:9`), i.e. **Claude Code** is the host. The
Stop-hook integration is Claude-Code-specific (`CLAUDE_PROJECT_DIR`, `CLAUDE_CODE_SESSION_ID`,
`SKILL.md:2829-2951`). The runtime envelope is **POSIX (macOS, Linux)** — Windows/ConPTY is named follow-up
scope with cited reasons (`docs/STANDALONE_CLI_ADAPTER_PLAN.md:22-31, 86-88`), and host scope is a closed union
declaring `local` only (AC-37-14).
**추론** Initial host scope = Claude Code on macOS/Linux is **evidence-supported**. A *Codex host* (Codex CLI
as the Coordinator rather than as a worker driver) is a different question: `codex` is supported as a **driver**
(`DRIVER_KINDS = ("claude", "codex")`, `standalone_profile.py:40`; R10 codex 3/3 conforming) but **미검증** as
a Coordinator host — nothing in this repository installs or loads a Skill into Codex.

---

## 10. Alternative Approaches and Trade-offs

**설계 제안.** Five shapes for OS-53, with what each costs. A1–A4 all keep one engine; A5 is listed to be
rejected explicitly.

| # | Approach | Keeps one engine? | Standalone default? | Main cost | Verdict |
|---|---|---|---|---|---|
| **A1** New Skill directory, new runtime-neutral `SKILL.md`, same mirrored engine, role-aware resolver added to `StandaloneRuntime`, **and the categorical independence rule enforced on the standalone door** | yes | yes | three code mirrors (§9.3 P1); the three §6 prompt fixes; the authority-schema bump (§5.4 A); the Gate-A port to the standalone door (§7.3a) | **recommended** |
| **A2** Keep one Skill, add `runtime=` to the existing `SKILL.md` | yes | **no** — the request says the user must not have to say it, and §2's Orca mandate would have to be conditional throughout 3257 lines | smallest file count, largest prose risk; and the request explicitly keeps the Orca Skill as a *separate* compat path | rejected |
| **A3** New Skill, but Coordinator-only (no engine mirror; shell out to the old Skill's `tools/`) | yes | yes | violates *"a machine with ONLY the new Skill installed must reference neither repo source nor the Orca Skill"* | rejected |
| **A4** New Skill + a **per-dispatch** composition root (the R10 shape: one adapter per dispatch) | yes | yes | role-aware "for free" with no `StandaloneRuntime` change — but it puts the graph's EXECUTE_INTENT step **outside** the production path (§3.3), losing the single ledger, the single authority and the single journal per run | rejected — it is the evidence harness's shape, not a product's |
| **A5** A second, standalone-native policy engine | **no** | yes | two policy engines free to disagree | rejected — forbidden by the request (§5 A2) |

**Risk trade-offs inside A1 (추론).**

* *Mirror drift* — mitigated by the existing AST-recomputing parity tests; the risk grows linearly with the
  number of mirrors and is the main argument for revisiting P3 after 1.0.
* *Prompt-contract drift between the Orca and standalone paths* — mitigated only by §6.2 O1 (extract, do not
  fork). Choosing O2 or O3 reintroduces the exact defect `dispatch_context`'s docstring documents.
* *Authority-schema change* — the highest-blast-radius item, because it touches the create-once binding every
  recovery reads. Mitigated by making the new key **additive and optional**, so a v1 record stays valid.
* *A weaker second door* — the risk `launcher.py:3011-3014` names. Mitigated **only** by MUST-6: the new
  standalone door must call **`validate_effective_identity` whole** — capability precondition first
  (`:1553-1564`), admission rule second — at **both** stages: stage 1 over declared values, before any
  Run/session/agent process exists (WP-4a), and stage 2 at the first task delivery of a `pending` pair once
  both pre-work sessions exist (WP-4b, refusal-only, reachable only past the precondition) — per §7.3b.
  Calling `effective_identity_admission` without the precondition in front of it would be exactly the partial
  bypass that makes a second door weaker. There is no "label it and ship" mitigation for this one, which is
  why §10 no longer lists one.
* *Shipping model selection without verification* — this is NOT a release option for a MEDIUM/HIGH
  same-command pair (§7.3a). It remains a real decision only for the narrower question §16 D2 now asks:
  whether the product offers **same-command two-model** pairs at all before OS-52's verification contract
  exists, or restricts itself to cross-command pairs, which need no verification.

---

## 11. Proposed OS-52 / OS-53 Scope Boundary

**설계 제안.** The boundary is drawn so that exactly one ticket owns each artifact, and the two meet at one
injected object.

### OS-52 — the Model Catalog (owns WHICH model, and WHAT PROVES IT)

1. the catalog itself: alias → fully-qualified model id, per provider;
2. reasoning-effort vocabulary and its per-provider spelling;
3. resolution order: explicit `worker=`/`reviewer=` > per-phase > default > final-reviewer override
   (the same shape `.orca/agent-profiles.example.yaml:24-30` already documents for commands);
4. the **provider launch contract**: which argv/flags carry a model and an effort, declared per driver;
5. the **provider verification contract**: what counts as evidence that the requested model was applied, in
   the four-layer vocabulary of §7.1, and what the refusal is when it is absent;
6. the additive `StandaloneProfile` field(s) that carry a resolved model — reintroducing, through the loader's
   closed key set, what OS-49 M4 correctly removed (`standalone_profile.py:580-589`);
7. extending `agent_profile.py`'s v2 `{command, model}` block with the effort axis.

### OS-53 — the independent product (owns WHO RUNS WHERE, and that it SURVIVES)

1. the new Skill directory, name and slash command, and a runtime-neutral `SKILL.md` whose **default** path is
   standalone with no `runtime=` required;
2. the entrypoint: `--adapter standalone` as default, and the `worker=`/`reviewer=` surface on the CLI;
3. the **role-aware driver/profile selection seam** — the resolver of §5.3 — and its default
   single-profile behaviour;
4. the **execution and recovery binding** of §5.4: the routing digest, the per-role archives, migration,
   adoption, resume and watchdog recovery;
5. the §6 prompt/artifact contract fixes and the §6.2 O1 extraction;
6. packaging, manifest, validators, CI and install/release docs (§9);
7. the Orca-free E2E through the **shipped entrypoint**, with the R10 harness cited as prior evidence only.

### The seam

**설계 제안** OS-52 supplies, and OS-53 consumes, **one object with one method**:
`resolve(intent) -> StandaloneProfile` (or, equivalently, `role_key -> profile`). OS-53 defines the seam and
its default; OS-52 defines what fills it. Neither owns the other's half.

### Non-overlap check (추론)

| concern | owner | why not the other |
|---|---|---|
| alias `Fable` → a model id | OS-52 | OS-53 never names a model |
| "the Worker runs on the Worker's profile" | OS-53 | OS-52 never touches `session_for` |
| effort `gpt-6-astra-High` | OS-52 | and it is **not** an independence axis (`agent_profile.py:186-191`) |
| the routing digest in the authority record | OS-53 | it binds an **execution** fact |
| "this dispatch really ran on model X" | OS-52 defines the evidence; OS-53 journals it | the journal is execution state |
| packaging the catalog file | OS-53 | it is a file in the Skill |

**추론 — Ordering, corrected (F-002).** OS-53 can start, and can **ship**, before OS-52 exists — but what it
ships is **cross-command role-aware routing**, not a single-profile product. Row 1 of the categorical rule
(`agent_profile.py:1276-1277`) settles independence on the command alone, so a `claude`-Worker /
`codex`-Reviewer pair (or two distinct model-pinned wrappers) is `independent` with **no** model verification,
and `DRIVER_KINDS = ("claude", "codex")` already supports it. What OS-53 may **not** ship before OS-52 is a
**same-command, two-model** pair *as a working route*: that is `pending_model_verification`, an obligation only
a verification contract can discharge. **사실 — and before OS-52 such a pair does not even reach that state:**
`validate_effective_identity` refuses any required declared model with `AGENT_MODEL_NOT_SUPPORTED` at
`:1553-1564` when the run carries no `MODEL_SELECTION_VERIFIED_CAPABILITY`, and no production driver supplies
one (`select_and_verify` is defined only in test modules and `fake_adapter.py:282`; `SKILL.md:712-717` says the
same). **추론** So the pre-OS-52 refusal is at the declaration stage (WP-4a), not at the stage-2 barrier; WP-4b
still ships with the MVP so the barrier exists and is proven, but it is unreachable until OS-52 supplies the
capability. Single-profile remains a **compatibility input** only —
a legal thing to *write*, which the categorical rule then judges: compliant at LOW risk (where
`SKILL.md:758-761` records that the Reviewer entry is optional and not dispatched, so there is no pair to
admit), refused at MEDIUM/HIGH. It is never a release path.

---

## 12. Proposed Implementation Work Packages and Dependencies

**설계 제안.** Independently verifiable packages. "Verified by" names what would prove the package, not what
exists.

| WP | Scope | Depends on | Verified by | Touches tracked prod code? |
|---|---|---|---|---|
| **WP-0** | Baseline health: OS-51 CI green at the merge base | — | `.github/workflows/ci.yml` both lanes × 3 Python versions green | yes (OS-51's own ticket) |
| **WP-1** | Extract the shared prompt contract (§6.2 O1): move `dispatch_context` + its five builders to a runtime-neutral module; both callers import from there; mirror re-synced; `ORCA_RUNTIME_CLOSURE` updated | — | byte-identical rendered prompt for a fixed input, before vs after; existing `test_os37_adapter_conformance` unchanged | yes |
| **WP-2** | The three prompt/artifact fixes (§6.3 MUST-2/3/4): one artifact contract; thread `findings`/`evidence`; `project_root` → `drill_down` | WP-1 | a correction round whose prompt contains the reviewer's findings; `drill_down` equals `--project-root` | yes |
| **WP-3** | Final-Reviewer contract delivery (§6.3(2), MUST-5) | WP-1 | the FINAL_REVIEWER prompt differs from the PHASE_REVIEWER prompt and carries the FAR obligations | yes |
| **WP-4** | The role-aware resolver seam (§5.3). Single profile stays a legal **input** (byte-identical behaviour for an existing run), never a release path (§7.3a) | — | every existing single-profile run byte-identical; a two-profile run reaches two different binaries; `ports.py` digest locks still pass | yes |
| **WP-5** | Role-aware execution/recovery binding (§5.4 A): routing digest, per-role archives, migration, adoption, resume, watchdog | WP-4 | a crash+watchdog recovery of a two-profile run rebuilds **each role's own** profile; a relaunch with any changed role profile is refused by name; a v1 record still resumes | yes |
| **WP-6** | Packaging: `SKILL_NAMES` → a set, tools-bearing skills as data, manifest/archive parity (§9.1, §9.3 P1) | — | `verify_package.py` passes with three skills; the archive contains the new Skill; a missing new-Skill file **fails** instead of being silent | yes |
| **WP-7** | Validators: parameterise `validate_skills.SKILL_DIRS` and `validate_workflow_graph_docs.SKILL`; declare the new Skill's relation to the pairwise assertions (§9.1) | WP-6 | `validate_skills.py` passes with the new Skill present and still refuses a loop-skill lifecycle contract | yes |
| **WP-8** | The new Skill: directory, runtime-neutral `SKILL.md` with standalone default, templates/reviews, graph-contract + control-plane blocks, Stop-hook registration that names the new root | WP-6, WP-7 | `validate_skills.py` + `validate_workflow_graph_docs.py` green; the Stop hook resolves with only the new Skill installed | new files |
| **WP-4a** | **Gate A on the standalone door — STAGE 1, declaration evaluation INCLUDING the capability precondition (MUST-6; F-002, restaged by F-005).** Call **`agent_profile.validate_effective_identity`** (`:1530-1609`) — **the whole function, never `effective_identity_admission` alone** — with `model_capabilities=agent_profile.model_selection_capabilities(<the run's driver>)`, exactly as `launcher.py:3011-3021` does on the Orca door. Order is the function's own: **first** the capability precondition (`:1553-1564`) refuses any required declared model with `AGENT_MODEL_NOT_SUPPORTED` when the token is absent; **then** the admission rule — `independent` proceeds (`:1276-1277`); `refused` carries `AGENT_MODEL_NOT_SUPPORTED` for an `unverifiable` placement (`:1280-1281`) or `WORKER_REVIEWER_MUST_DIFFER` for a missing or equal declared model (`:1283-1286`, `:1300-1309`); a **capable** placement's distinct declared models become `pending_model_verification` and carry to stage 2 (WP-4b). With no driver the capability set is **empty by default** (`:1541-1545`), so a pre-OS-52 declared model is refused **here** | WP-4 | **a declared model with no capability is refused `AGENT_MODEL_NOT_SUPPORTED` before any spawn — the behaviour `test_os49_effective_identity.py:350-360` already locks**; a same-command **same/no-model** pair is refused `WORKER_REVIEWER_MUST_DIFFER` before any spawn; a cross-command pair proceeds; a same-command distinct-model pair becomes `pending` **only when the run carries the capability** (`:323-333` reaches it only by passing `CAPABLE`); a LOW-risk single-profile run is unaffected (`SKILL.md:758-761`); the Coordinator door's and the launcher door's verdicts are asserted **equal** for the same input, which holds precisely because both call the same whole function (`launcher.py:3011-3021`, `skill_policy.py:590`) | yes |
| **WP-4b** | **The STAGE-2 pre-delivery barrier — REFUSAL-ONLY, for CAPABLE placements (F-005, corrected in iteration 5).** The minimal check that *"nothing is delivered until admission"*: at the first task delivery of either role in a `pending` run, re-evaluate the admission rule over the evidence states that actually exist and **refuse the delivery** unless the result is `independent` (`:1291-1298`). **It is only ever reached by a run that passed WP-4a's capability precondition**, because a declaration without the capability is already refused `AGENT_MODEL_NOT_SUPPORTED` at stage 1 (`:1553-1564`) — so on a real pre-OS-52 run **this barrier is unreachable**, and iteration 4's claim that it is the pre-OS-52 refusal path was wrong. It is still built with the MVP so the barrier exists and is proven, exercised against a **capable fixture driver** the way `test_os49_effective_identity.py:323-333` already supplies `CAPABLE`; it needs no verifier **of its own** because the verifier is the driver WP-13 wires in | WP-4a | with a capable fixture driver, a `pending` run's first delivery attempt is refused `model_selection_pair_unadmitted` with **no** `worker-start` / `dispatch` / `terminal send` (`SKILL.md:751-753`); **asserted both directions** — refuses while the pair's resolved identities are unverified/equal/`stale`, admits once two verified distinct identities exist; and asserted **unreachable** on a no-capability run, where WP-4a refuses first | yes |
| **WP-9** | Entrypoint surface: standalone default, `worker=`/`reviewer=`; `--adapter orca` remains available | WP-4, WP-4a, WP-8 | `run_workflow.py --help` shows the new surface; omitting every flag yields a standalone run whose default pair is **cross-command** | yes |
| **WP-10** | Install/release docs: standalone documented in `README.md` + `INSTALL.md` (today: 0 occurrences), the new Skill's own install procedure, LangGraph as a hard prerequisite (MUST-1) | WP-8 | a clean machine follows INSTALL.md with only the new Skill and reaches a COMPLETED run | docs |
| **WP-11** | Orca-free E2E **through the shipped entrypoint**, with a **cross-command** (hence `independent`) Worker/Reviewer pair: Worker → Phase Reviewer → induced FAIL → correction → fresh Final Review, terminal status COMPLETED, no Orca binary on the child PATH | WP-1..WP-5, WP-4a, WP-9 | closes OS37_CONFORMANCE's *"A fully green TERMINAL STATUS for the Orca-free workflow — not established"*, **and** demonstrates the admission rule passing positively rather than only refusing | tests/evidence |
| **WP-12** | *(OS-52)* Catalog, alias/FQ-id, effort, resolution order, per-provider launch+verification contract, the additive profile field | — | alias→id resolution tests; a refusal when verification evidence is absent | yes |
| **WP-13** | *(OS-53, after WP-12)* **The VERIFICATION LEGS — which also make WP-4b reachable at all — same-command two-model pairs only.** This package supplies the driver whose `select_and_verify` grants `MODEL_SELECTION_VERIFIED_CAPABILITY` (`agent_profile.py:1345-1369`), without which WP-4a's precondition refuses the declaration and WP-4b never runs. WP-4b owns the barrier; this package adds what reaches and satisfies it: consume the catalog through the WP-4 seam and implement the pending lifecycle in the order its contract fixes (`SKILL.md:743-749`) — **create/attach BOTH pre-work sessions**, request and positively verify the Worker's resolved identity, then the Reviewer's, so WP-4b's re-evaluation can reach `independent` (`:1291-1298`) instead of falling to `:1311-1313`; journal the model provenance per dispatch (the record shape already exists — `run_logging.write_final_review_audit_record`'s `reviewer_requested_model` / `reviewer_resolved_model` / `reviewer_model_state`, `:3145-3163`) | WP-4b, WP-12 | a same-command two-model run delivers **only** after both verifications; equality, failure, `mismatch`, `stale` or partial evidence produces **no task delivery** at WP-4b's barrier (`:1293-1297`, `:1311-1313`; `SKILL.md:751-753`) while the two pre-work sessions it had to create are torn down by the existing ownership path; a path that cannot hold both sessions open refuses the route rather than degrading it (`SKILL.md:753-755`); cross-command runs are unaffected | yes |

**Dependency graph (추론).**
`WP-0` gates every **merge** of a production change, not the analysis or design.
`WP-1 → WP-2, WP-3`. `WP-4 → WP-4a → WP-4b → WP-9, WP-13`. `WP-4 → WP-5`.
`WP-6 → WP-7 → WP-8 → WP-9, WP-10`. `WP-1..5 + WP-4a + WP-4b + WP-9 → WP-11`. `WP-12 → WP-13`.
`WP-4, WP-6, WP-7, WP-12` are **parallelisable** from day one.

**추론 — the release cut, corrected in iteration 5.** WP-0..WP-11 (including **WP-4a and WP-4b**) is a
complete, compliant independent product that routes **cross-command** role-aware pairs and refuses everything
the categorical rule refuses. Before OS-52 that refusal happens **entirely at stage 1 (WP-4a)**: a
cross-command pair is `independent` at declaration and needs no model evidence, and **any declared model is
refused `AGENT_MODEL_NOT_SUPPORTED` at declaration** because no production driver supplies the capability
(`:1553-1564`; `select_and_verify` exists only in test modules and `fake_adapter.py:282`;
`SKILL.md:712-717`). WP-4b is built in the same cut so the stage-2 barrier exists and is proven against a
capable fixture driver, but it is **unreachable on a real pre-OS-52 run**. WP-12 and WP-13 then add
**same-command two-model** pairs by supplying the capability and the verification legs — which is what first
makes WP-4b reachable. The cut is between those two, not between "single profile" and "role aware" —
iteration 1 drew it in the wrong place.

**추론 — why the barrier is still its own package, and what iteration 4 got wrong about it.** Splitting the
barrier (WP-4b, refusal-only) from the verification legs (WP-13) is still right: the stage-2 check is small,
provable on its own, and must not be entangled with a verifier. What iteration 4 claimed about it was wrong —
that it would be *the pre-OS-52 refusal path for a declared model*. It cannot be: WP-4a's capability
precondition refuses that declaration first (`:1553-1564`), so WP-4b is unreachable until a capable driver
exists. WP-4b is therefore a **pre-OS-52 deliverable that is not a pre-OS-52 code path** — built and proven
early against a capable fixture, exercised for real only once WP-13 lands. §16 D2's old option (b), which
depended on reaching it before OS-52, is **withdrawn** there for exactly this reason.

**사실 — OS-14's Orca driver completion and an Orca upgrade are NOT prerequisites for any package above.**
No WP needs `orca agent launch`, `worker-start --model`, or a hosted verification channel. The request states
this as a constraint, and the dependency graph satisfies it: the only OS-14 contact is the *optional* candidate
in §7.4 row 4, which is not adopted.

**추론 — Relationship to the other named tickets.**
*OS-51* gates merges (WP-0) and nothing else. *Decision Policy/Gate bug candidate* is independent of OS-53 but
**blocks nothing** and should not be bundled into it — it affects every run's gate record including this one
(§1). *OS-46 / OS-47*: see §15 U1 — their contents cannot be read from this baseline, so no WP can honestly
claim to close them; WP-2/WP-3/WP-5 and MUST-1 are the items this repository's own records support.

---

## 13. Revised Roadmap Proposal

**사실 — `docs/ROADMAP.md` is materially out of date at this baseline.** It documents Milestones 0–5 covering
OS-1…OS-32 plus OS-40, and its "Current Architecture" (`:89-107`) describes exactly two Skills. Measured:
`OS-37` appears **once** (in the maintenance section at `:309+`), and **`OS-42`, `OS-43`, `OS-44`, `OS-46`,
`OS-47`, `OS-48`, `OS-49`, `OS-51`, `OS-52` and `OS-53` appear zero times** (evidence D5) — while OS-37/42/43/
44/48/49 are demonstrably implemented (41 engine modules, 13 `test_os43_*`, 14 `test_os48_*`, 11 `test_os49_*`
modules). `:133-148` "Current Status" is explicitly *"as of the OS-20 roadmap baseline"*.

**설계 제안 — direction only; no document is modified by this analysis.**

1. **Record what shipped.** Add OS-37, OS-42, OS-43, OS-44, OS-48 and OS-49 to the milestone structure with
   their real status, and move the "Current Architecture" section to three variants (loop, Orca-native
   orchestration, independent standalone product) once OS-53 lands.
2. **Add a new milestone — "Independent product".** OS-53 (entrypoint + role-aware routing + packaging + E2E)
   and OS-52 (model catalog), with the §11 boundary stated in the roadmap itself so the two cannot re-merge.
3. **Promote the standalone runtime out of the non-goals' shadow.** `:294-306` Non-Goals still says *"Couple
   workflow policy to `claude-glm`, `claude-gemma`, Codex, or another command"* — which the §11 boundary keeps
   true (the catalog is data, the policy is not) and which the roadmap should say explicitly, because
   OS-52 will look like a violation of it to a future reader.
4. **Keep the unclaimed things unclaimed.** `:133-148` and `docs/COMPATIBILITY.md` must keep recording the
   GLM/Gemma result as a historical point verification, and `post_ready_delivery` / the twelve-case matrix /
   the fully-green Orca-free terminal status as **not established** until WP-11 produces evidence.
5. **Record the open defects as roadmap-visible items**, not only in run artifacts: OS-51, the Decision
   Policy/Gate `explicit_user_authority` mismatch, and MUST-1..MUST-6 — MUST-6 in particular, because
   "the categorical Worker/Reviewer independence rule has no invocation site on the standalone door"
   (§7.3a) is a safety gap in the **currently shipped** engine, not only a requirement on the new product.
6. **Do not renumber or restate Jira.** `:294-306` already forbids turning the roadmap into a Jira dump.
7. **State the release cut explicitly** (§12): cross-command role-aware routing ships with OS-53;
   same-command two-model pairs ship only with OS-52's verification contract. A roadmap that says
   "OS-53 = role-aware routing" without that qualifier invites exactly the single-profile/selection-only
   reading this analysis had to withdraw.

**설계 제안 — follow-up tickets to PROPOSE (create nothing).**

| proposed | title | why it is not OS-52 or OS-53 |
|---|---|---|
| F-1 | Extract the shared prompt contract out of `orca_runtime_harness` | a pure refactor both products need; independently verifiable (WP-1) |
| F-2 | Standalone prompt/artifact contract defects (MUST-2/3/4) | three defects in **today's** shipped standalone path; they exist with or without OS-53 |
| F-3 | Final-Reviewer-specific contract on the standalone path (MUST-5) | same |
| F-4 | Decision Policy/Gate `explicit_user_authority` evidence mismatch | already cited as a separate defect; affects every run |
| F-5 | Roadmap currency: record OS-37/42/43/44/48/49 | documentation only |
| F-6 | Per-run `status` verb for standalone runs | natural OS-6 work; not needed for an MVP |
| F-7 | PR-1: reconcile the Orca path's `build_state` capabilities with `adapter.capabilities()` | OS-37 explicitly deferred it and proposed a follow-up ticket |

---

## 14. Acceptance Criteria

**설계 제안.** What a later PLAN/DESIGN must satisfy to be accepted, derived from the request's §5–§7.

**AC-1 (A1)** Every Orca dependency is classified into the five classes with `path:line`, call path, removal
need and reusability, and **no item is called a dependency on the strength of its name alone**. The
import closure is **computed**, not asserted. The `ORCA_*` env-read count is computed **and its tool's
residual blind spots are enumerated**, so the figure is auditable rather than asserted-exhaustive — the defect
F-001 found twice. Class totals are labelled as **classified inventory rows**, with the deduplicated
class-1 mechanism count stated separately (§3.1a). *Met by §3 +
`evidence/32-dependency-inventory-v3.md` (superseding `31-…` and `30-…`) + the three closure JSONs +
`evidence/23-orca-env-reads-v3.md` + `evidence/env_reads_v2.py`.*

**AC-2 (A2)** No new workflow engine and no second policy engine. Exactly the reuse/adapt verdicts of §4, with
any contract-lock change named with its reason and minimal scope. *Met by §4, including the finding that the
`ports.py` digest locks need no change.*

**AC-3 (A3)** The standalone prompt's dependence on the Orca harness and on the existing SKILL.md path is
stated with citations; the five shared blocks are shared, not duplicated; and each of the seven additional
questions is answered as verified-or-hypothesis. *Met by §6.*

**AC-4 (A4)** Role-aware selection is assessed at all fourteen call paths, and the deliverable is **not** "one
profile → many profiles": `profile_digest`, the content-addressed archive, the durable launch authority and the
recovery binding each have a named preservation mechanism, and single-profile compatibility is separated from
role-aware versioning. *Met by §5.*

**AC-5 (A5)** A non-overlapping OS-52/OS-53 boundary; the user-facing names treated as requirements, not
verified ids; `launch_with_prompt` compared with verification-before-delivery; the four candidates investigated
and **not adopted**; effort never used as independence evidence; and the four model layers kept apart.
*Met by §7 + §11.*

**AC-6 (A6)** The eight operational capabilities assessed against code; responsibilities separated from
OS-43/46/47/6; the MVP-blocking items selected and justified; **no safety defect deprioritised or routed
around**. *Met by §8, with the OS-46/47 limitation declared in §15 U1 rather than papered over.*

**AC-7 (A7)** The two-Skill-fixed manifest/validator contract is identified with line citations; the
only-the-new-Skill-installed requirement is assessed; single-source-of-truth vs mirror parity compared; host
scope separated into evidence-supported and unverified. *Met by §9.*

**AC-8 (A8)** Dependencies across OS-53/52/51/the Decision Gate bug/46/47/14 analysed; baseline health required
before merging production change; **OS-14 Orca driver completion and an Orca upgrade are NOT prerequisites**;
the work decomposed into independently verifiable packages; follow-up tickets and a roadmap direction proposed
and **nothing created or modified**. *Met by §12 + §13.*

**AC-9 (phase contract)** Every major conclusion carries a current `path:line` or document section, and
사실/추론/가설/설계 제안/미검증 are distinguished throughout. A negative result is reported as a result.

**AC-10 (artifact discipline)** `git status --porcelain` shows **no tracked change**; the only additions are
under `artifacts/runs/run_cbeaf0ab09ba/`; the evidence is secret-free. *See ## Validation.*

**AC-11 (release acceptance condition — the retained independence invariant, evaluated in TWO STAGES).** The
independent product may not be released at MEDIUM/HIGH risk unless its required Worker/Reviewer pair is
admitted by the existing categorical rule (`agent_profile.effective_identity_admission`, `:1222-1313`), reused
and not re-implemented, at **both** evaluation stages (§7.3b). Timing is a property of the stage, not of the
final state name — the same rule returns `independent` at `:1276-1277` *and* `:1291-1298`, and `refused` at
`:1280-1286` / `:1300-1309` *and* `:1293-1297` / `:1311-1313`:

1. **Stage 1 — declaration evaluation**, over declared values only, **before any Run, Task, Dispatch, session
   or agent process is created**, performed by calling **`validate_effective_identity` whole** (`:1530-1609`)
   and never `effective_identity_admission` alone. **1a — the capability precondition runs first**
   (`:1553-1564`): any required role declaring a model with no `MODEL_SELECTION_VERIFIED_CAPABILITY` is refused
   **`AGENT_MODEL_NOT_SUPPORTED`** and the admission rule is never reached. **1b — then the admission rule**:
   cross-command ⇒ `independent` (`:1276-1277`); same command with an `unverifiable` placement ⇒ `refused` /
   `AGENT_MODEL_NOT_SUPPORTED` (`:1280-1281`); same command with a missing or equal declared model ⇒ `refused` /
   `WORKER_REVIEWER_MUST_DIFFER` (`:1283-1286`, `:1300-1309`); same command with distinct declared models **on a
   capable placement** ⇒ `pending_model_verification` (`:1300-1309`), carried to stage 2. On refusal **nothing
   is created**.
2. **Stage 2 — pre-delivery re-evaluation**, after BOTH sessions exist and both identities were requested and
   verified, and **before the first task delivery of either role**: both `verified` and distinct ⇒
   `independent`, deliver (`:1291-1298`); both `verified` and equal, or any failed / `mismatch` / `stale` /
   partial evidence ⇒ `refused` (`:1293-1297`, `:1311-1313`) and the delivery is refused
   `model_selection_pair_unadmitted` (`SKILL.md:751-753`). On refusal **no task is delivered** — no
   `worker-start`, `dispatch` or `terminal send`. It does **not** guarantee that no process existed, and this
   criterion does not claim that.

The stage-2 barrier is a **release-blocking deliverable in its own right (WP-4b)**, refusal-only and carrying
no verifier of its own; it must not be deferred into WP-13. **It is, however, reachable only past 1a** — so
before OS-52 supplies a capable driver, the release's compliance rests on **1a plus 1b**, and a declared model
is refused at declaration rather than at the barrier. No release option consists of declining, labelling, or
deferring the invariant, and **no release option may call `effective_identity_admission` without the
precondition in front of it** — that would be the partial bypass this criterion exists to forbid. A single
profile is a legal *input* judged by the rule, never a release path. *Met by §7.3a + §7.3b + §8 MUST-6 + §12
WP-4a/WP-4b/WP-13; see F-002 and F-005 in the Review Feedback Resolution section.*

### May PLAN or DESIGN be entered?

**설계 제안 — YES, conditionally.** This ANALYSIS establishes a factual baseline sufficient to design against:
the reusable core is measured, the one real engine gap is located at a named seam, the packaging contract is
read, and the model question is separated into selection and verification. **The conditions are:**

1. **The three remaining §16 decisions are answered first.** D2 (whether the product offers same-command
   two-model pairs before OS-52's verification contract exists, or restricts itself to cross-command pairs),
   D3 (the packaging option, §9.3 P1/P2/P3) and D4 (how the *cross-command* default pair is chosen) each
   change the *shape* of the design, not merely its order. **D1 is no longer among them**: the Skill name and
   slash command are supplied by the explicit requirement (ORIGINAL_REQUEST §1) and are resolved in §16 D1,
   not deferred (review finding F-003). None of the three can be answered by weakening AC-11.
2. **No production change merges onto a red baseline.** WP-0 (OS-51) gates merges. Design and plan work may
   proceed on `main` now, as the request's §5 A8 allows.
3. **PLAN/DESIGN must carry §15's unverified claims forward as unverified**, and must not resolve U1 by
   guessing the contents of OS-46/OS-47.
4. **This run does not enter them.** The request forbids it, and nothing here does.

---

## 15. Unverified Claims / Required Experiments

**미검증 — U1. OS-46 and OS-47 do not exist in this repository at `bd49055`.** This dispatch's
`relevant_previous_findings` states *"OS-47 standalone hardening open items and OS-46 recovery items in
docs/ROADMAP.md."* I checked: `grep -rn "OS-46\|OS-47" --include='*.md' --include='*.py' --include='*.yml' .`
excluding `artifacts/` returns **zero hits** — not in `docs/ROADMAP.md`, not in `CHANGELOG.md`, not in any
source file (evidence D5). The authoritative list of OS-47 open items is therefore in **Jira**, which the
request states is not presumed accessible to Worker or Reviewer. *Consequence:* §8.3 selects its MUST items
from the repository's **own** recorded open items (OS37_CONFORMANCE residuals, the operator notes, and the
three defects I verified myself) and labels the selection as 추론. *Required to close:* a human supplies the
OS-46/OS-47 item lists, or authorises Jira access.

**미검증 — U2. Whether the installed CLIs accept the requested model/effort selections.** `Fable`, `Opus`,
`Sonnet`, `Haiku` and `gpt-6-astra-Low..Ultra` appear nowhere in this repository, and **no model probe was
run** (forbidden: "no model turn beyond this dispatched session"). *Required experiment:* for each installed
CLI, a bounded non-interactive probe of its model-listing/selection surface, recording the exact flag spelling
and the exact ids. **Approval needed** because it touches a paid API surface; **cost**: a few seconds of CLI
time per model, no model turn if a `--help`/list verb suffices; **permission**: none beyond existing CLI auth;
**purpose**: to replace "the user asked for these names" with "these ids exist on this host".

**미검증 — U3. Whether the authority-upgrade mechanism generalises to a routing digest.**
`read_authority_upgrades` / `_reconcile_authority_upgrades_locked` (`launcher.py:921-1187`) implement a
durable, idempotent, lock-held record upgrade for the legacy omitted-thread case. **가설**: the same mechanism
can carry a `profile_digest` → `routing_digest` upgrade. *Required:* read the upgrade-id derivation
(`:1050-1060`) and the attempt-state reconciliation against a two-profile case. Not attempted here.

**U4 — final-review audit provenance: PARTLY RESOLVED in iteration 2, and partly still 미검증.**
**사실 (new).** The writer `run_logging.write_final_review_audit_record` (`:3145-3201`) is itself Orca-free;
its Orca contact is a **flag-gated capture**: `capture=True` reaches `capture_stored_task_spec` (`:2981-3010`
→ `:1574-1600`) and `capture_delivery_evidence` (`:1601`), which call `_run_orca_json` (`:1534-1548`) and
execute the `orca` CLI; `capture=False` records `CAPTURE_DISABLED_ERROR` instead. So the audit record **is**
writable on a standalone run, and it is `input.md` / the delivery evidence specifically — not the record —
that is Orca-bound. That is why the v2 inventory splits row 12 into a class-3 writer and a class-1 capture.
**사실 (new).** Its signature already carries `reviewer_requested_model`, `reviewer_resolved_model`,
`reviewer_model_state`, `reviewer_model_request_method` and `reviewer_model_request_evidence` (`:3157-3163`),
so the **model-provenance record shape exists**; what is missing is a standalone producer (WP-13).
**사실 (new).** Its only non-test callers are `run_logging.main` (`:4024`, the Coordinator-invoked CLI) and
`e2e_harness.py:1859` — **no adapter and no engine node writes it**, on either runtime.
**미검증 (what remains).** What a standalone run's `input.md` should contain instead of an Orca-retained spec
(the delivered prompt is journalled by digest, not by text) and whether the redaction contract transfers
unchanged. *Required:* a design decision in PLAN, not a further read.

**미검증 — U5. Whether `message.model` reflects the APPLIED model.** §7.4 row 3. The driver validates the
field's *shape* (`standalone_drivers.py:354-357`) and rejects `"<synthetic>"`, which proves the field exists
and can be read; it does **not** prove the value is the model the server used rather than the one requested.
*Required experiment:* request model A, observe the field, and obtain an independent (layer-4) confirmation.
This is the crux of §16 D2 and **cannot be settled by reading code**.

**미검증 — U6. Codex CLI as a Coordinator host.** §9.4. `codex` is a verified *driver*; nothing installs or
loads a Skill into Codex. *Required:* a Codex-side skill/prompt-loading mechanism, or a decision to scope the
MVP to Claude Code.

**미검증 — U7. The six-job CI matrix at this baseline.** `docs/conformance/OS37_CONFORMANCE.md` records it as
**not established** (*"This worktree is one point in that matrix"*), and main CI is currently failing (OS-51).
I did not run any CI lane. *Required:* WP-0.

**미검증 — U8. Whether `validate_skills.py`'s 922 checks remain exactly 922 with a third Skill.** It passes at
this baseline (evidence B3) with two. The pairwise `must not contain` assertions (§9.1) have no declared
answer for a third document. *Required:* WP-7.

**가설 — H1 (REPLACED in iteration 2; the iteration-1 form is withdrawn).** The iteration-1 hypothesis was
that *a single-profile standalone product can ship before OS-52*. That is **withdrawn**: §7.3a shows the
categorical rule returns `ADMISSION_REFUSED` / `WORKER_REVIEWER_MUST_DIFFER` for a same-command MEDIUM/HIGH
pair (`agent_profile.py:1283-1286`), so such a product is not shippable at MEDIUM/HIGH at all. The replacement
hypothesis is: **a cross-command role-aware standalone product (WP-0..WP-11, including WP-4a) can ship, pass
WP-11 and be honestly described before OS-52 exists**, because Row 1 (`:1276-1277`) settles independence on the
command alone and needs no model evidence. Grounded in the rule's own first branch and in the R10 mixed
claude/codex run (§3.3), but **not demonstrated through the shipped entrypoint** — that is WP-11.

**가설 — H2.** The `ports.py` SHA-256 digest locks survive every change proposed here. Grounded in the seam
being inside `StandaloneRuntime`, below the port (§4, §5.3). Not demonstrated — the locks were read, not re-run
against a modified tree.

---

## 16. Open Decisions Requiring User Authority

**The user-authority list is D2, D3 and D4.** Each states what is decided, why policy cannot decide it, the
options, and what it blocks. **Recording these is the deliverable of this ANALYSIS; they are not open items of
this worker's own conduct** (see the Decision Record below). D1 is retained below only to record that it was
**resolved from the explicit requirement** and is *not* a user decision (review finding F-003); and no option
in D2–D4 may be answered by weakening §14 AC-11.

### D1 — the new Skill's name and slash command — **RESOLVED FROM THE EXPLICIT REQUIREMENT, not a user decision**

**사실** ORIGINAL_REQUEST §1 supplies both, verbatim: *"목표 Skill 이름: `worker-reviewer-orchestration`"* and
*"목표 사용자 인터페이스: `/worker-reviewer-orchestration worker=Fable reviewer=gpt-6-astra-High <request>`"* /
*"`/worker-reviewer-orchestration <request>`"*. **추론** The user intent is therefore present, not missing:
the Skill directory, the installed root and the slash command are `worker-reviewer-orchestration`, and the
design proceeds on that.

**추론 — why iteration 1 was wrong to list this as a decision.** The repository *does* hard-code the old name
in five load-bearing places — `SKILL.md:2951` (three Stop-hook candidate roots), `release_manifest.py:11-15`,
`validate_skills.py:35-39`, `validate_workflow_graph_docs.py:16`, `decision_contract.py:137` — but that is a
**description of implementation work** (WP-6, WP-7, WP-8; v2 inventory rows 22, 38-42, all **class 4**), not
evidence of absent intent. Offering "a different directory name" or "defer" as options contradicted an explicit
requirement instead of identifying a decision boundary. **It therefore blocks nothing**: WP-6..WP-10 and
PLAN/DESIGN entry no longer depend on it.

**미검증 — the one thing that could reopen it.** Whether a host imposes a constraint the required name cannot
satisfy (a Claude Code skill-name restriction, or a collision in `~/.claude/skills`). Nothing in this
repository or in the probes run here shows such a constraint. If PLAN finds one, that is **new evidence**
raising a requirement-vs-constraint CONFLICT **then** — it is not a reason to withhold the name now.

### D2 — does the product offer SAME-COMMAND, TWO-MODEL pairs before OS-52's verification contract exists?

*(Narrowed in iteration 2; retimed in iteration 3; **option (b) WITHDRAWN in iteration 5** per review finding
F-005 — see below. The iteration-1 form, "ship model selection without verification, or not", stays withdrawn.)*

**사실 — the fact that settles the shape of this decision, and that iterations 3 and 4 both wrote around.**
`validate_effective_identity` (`agent_profile.py:1530-1609`) checks the **capability precondition first**
(`:1553-1564`): if any required role declares a model and `MODEL_SELECTION_VERIFIED_CAPABILITY` is absent, it
**raises `AGENT_MODEL_NOT_SUPPORTED`** and never reaches `effective_identity_admission` (`:1566-1602`). The
capability is granted **iff** a driver exposes a callable `select_and_verify`
(`agent_profile.py:1345-1369`), and **no production driver does**: every definition in `scripts/` is in a test
module except `fake_adapter.py:282`, the fake adapter. `SKILL.md:712-717` states the same in the Skill's own
words — *"이 release에서 실제 runtime 경로에는 그런 capability가 없으므로, model을 선언한 profile은
`AGENT_MODEL_NOT_SUPPORTED`로 막힌다. 이는 누락이 아니라 설계된 fail-closed 동작이다"*. Locked by
`test_os49_effective_identity.py:350-360` (refused under the default capability set) and `:323-333` (`pending`
reached only by passing `CAPABLE`); the launcher derives the capability from its driver and bypasses nothing
(`launcher.py:3011-3021`).

**추론 — therefore the old option (b) was impossible, and is withdrawn.** Iterations 3 and 4 offered *"accept
the input, create both pre-work sessions, and refuse at the stage-2 barrier"* as a pre-OS-52 path. It cannot
happen: the declaration is refused before any session is created, so the pair never becomes `pending` and the
barrier is never reached. Removing it is option **(i)** of the Required Action; option (ii) — naming an honest
pre-OS-52 driver that can request *and* positively verify a selection — **is not available**, and the grep
above is the evidence rather than an assumption.

**What is decided.** Whether the first independent release **accepts the input shape** `worker=Fable
reviewer=Opus` — two model tokens resolving to the **same** `claude` driver — at all, given that the existing
gate will refuse it, or restricts itself to **cross-command** pairs until OS-52 supplies the capability.

**Why policy cannot decide it.** Policy decides the *floor* and already has — a declared model without the
capability is refused `AGENT_MODEL_NOT_SUPPORTED` before anything is created. What policy cannot decide is
**product surface**: whether the release advertises an input it must then refuse, refuses it earlier with a
product-level message, or withholds the release. That is a promise to users, and it is also U5-dependent —
whether a CLI's structured `message.model` reports the **applied** model cannot be settled by reading code
(§15 U5), which is what OS-52 would have to establish before the capability could honestly be granted.

**Options.** (a) **cross-command pairs only** in the first release; a same-command two-model token pair is
rejected **at parse time** with a product-level message naming the reason (recommended — the user learns why
before a run starts, and the existing gate remains the backstop); (b′) **accept the input and let the existing
Gate A refuse it** at declaration with `AGENT_MODEL_NOT_SUPPORTED`, reusing `validate_effective_identity`
unchanged and creating nothing (honest and zero-code, but the user's reason arrives as a run refusal rather
than as input validation); (c) block the whole release until OS-52 lands. **Not an option:** accept and deliver
unverified; **and no longer an option:** the withdrawn (b), which assumed the pair could reach the stage-2
barrier.

**추론 — (a) and (b′) are not the withdrawn (b).** Both refuse at the **declaration stage, before any process
exists**, and neither needs a barrier; they differ only in whether the refusal is phrased as input validation
or as the existing gate's reason code. The withdrawn (b) refused *after* creating two sessions, which the
capability precondition makes unreachable. **추론** (a) is recommended because `AGENT_MODEL_NOT_SUPPORTED` is a
true but unhelpful answer to a user who typed two model names: it reports a missing capability, not "this
product does not offer same-command model pairs yet".

**Blocks.** OS-52's priority relative to OS-53, WP-13's timing, and the parse-time surface of WP-9. **Does not
block** WP-0..WP-11 — and no option now depends on a barrier being reachable, which is what made the previous
form unimplementable.

### D3 — the packaging option for the shared engine

**What is decided.** §9.3: P1 (a third byte-identical mirror), P2 (generated at build), or P3 (a real
installable package).
**Why policy cannot decide it.** P3 would break two **stated project policies** — standard-library-only
(`docs/STANDALONE_CLI_ADAPTER_PLAN.md:22-31`) and the `cp -R` install model (`INSTALL.md`) — and
`docs/STANDALONE_CLI_ADAPTER_PLAN.md:30-31` records explicitly that changing the standard-library policy *"is
a project-policy decision this work does not make."* P2 is blocked by `release_manifest.release_files:152-154`
raising on symlinks. Choosing between "a third 72k-line copy" and "change a project policy" is the user's.
**Options.** P1 / P2 / P3, or P1 now with P3 revisited after 1.0.
**Blocks.** WP-6 and everything downstream of it.

### D4 — how is the DEFAULT cross-command Worker/Reviewer pair chosen?

*(Reframed in iteration 2. The iteration-1 form — "does role-aware multi-model routing ship in the MVP?" —
is withdrawn: role-aware **cross-command** routing is a release acceptance condition (§14 AC-11), not an
option, so there is no "single-profile MVP" arm to choose.)*

**What is decided.** What `/worker-reviewer-orchestration <request>` resolves to when the user names no pair.
The existing Skill defaults to `claude-glm` / `claude-gemma` (`SKILL.md:138-139`) — cross-command, therefore
`independent`, but both are **wrapper names this repository deliberately does not provide**
(`INSTALL.md:31-32`) and neither is installed on this host (evidence A4/A5 found `claude` and `codex`).

**Why policy cannot decide it.** The categorical rule tells you whether a *given* pair is admissible; it does
not choose one. The candidate defaults differ in what they assume about the user's machine, and
`docs/ROADMAP.md:294-306` Non-Goals explicitly forbids coupling workflow policy to `claude-glm`,
`claude-gemma`, Codex *"or another command"* — so baking any default into the engine is a policy-adjacent
product choice, and `agent_profile.py:1550-1551` already makes a profile-less routing legacy (Gate A returns
early), which means the default cannot come from the engine by accident.

**Options.** (a) default to the two **installed** drivers, `claude` Worker + `codex` Reviewer (cross-command,
admissible with no model evidence, works on this host today); (b) keep requiring an explicit pair and refuse
with `AGENT_ROLE_UNRESOLVED` when none is given (most fail-closed, least convenient, and contradicts the
request's `/worker-reviewer-orchestration <request>` form); (c) default to a project-level profile file and
refuse when it is absent.

**Blocks.** WP-9's default behaviour and WP-11's fixture pair. **Does not block** WP-4, WP-4a or WP-5.

---

## Review Feedback Resolution

### Iteration 2 — F-001 … F-004

Iteration 2 resolves `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS.md` (RESULT: FAIL). Every blocking
finding is traced by id below: **what changed** (section and evidence file) → **why it now satisfies the
Required Action**. No finding is silently ignored, and none is disputed — all four are accepted as correct.

### F-001 (G2, MAJOR, BLOCKING) — the five-class inventory contradicted its own class-1 definition — RESOLVED

**Accepted without reservation.** The reviewer is right: rows 35-39 (`release_manifest.SKILL_NAMES`,
`required_skill_paths`, `validate_skills.SKILL_DIRS`, `validate_workflow_graph_docs.SKILL`), row 23 (a Claude
Code Stop hook) and row 19 (a refusal-only symbol) all execute with no Orca present, so calling them "needs an
`orca` binary/API/Run at execution time" contradicted the stated definition and made the totals unreliable.

**What changed.**
* **New `evidence/31-dependency-inventory-v2.md`** — every row reclassified under the five definitions applied
  **mechanically** (§0 of that file states the test: does the path `subprocess.run([orca, …])`, call an Orca
  API, or read an Orca-minted identifier?). **52 rows**, with **mixed rows split** (11 recovery = 3-core + 5-branch;
  12 audit = 3-writer + 1-capture; 33/33a hook-name vs Orca state read; 28/28a and 29/29a/29b directory-name vs
  schema vs Orca-only routing; 47 the `orca` member of `--adapter`), and **non-dependency rows marked `—`**
  (`gap` / `anti` / `neutral`) and excluded from the totals rather than forced into a class.
* `evidence/30-dependency-inventory.md` carries a **SUPERSEDED banner**; its body is kept verbatim for
  traceability and its class assignments and totals are explicitly withdrawn.
* **ANALYSIS §3.0 (new)** states the corrected rule, names the iteration-1 contradiction, and records the two
  method corrections ("a refusal is not a dependency"; "a name-bound build artifact is not a runtime
  dependency").
* **ANALYSIS §3.1** recomputes the totals: **class 1 = 9** (was 14), **2 = 7**, **3 = 10**, **4 = 18** (was 11),
  **5 = 6**, plus 11 uncounted non-dependency rows. Every class lists the v2 row numbers it contains, and a
  "what moved, and why" table makes each reclassification auditable.
* **ANALYSIS §1** now distinguishes "blocks the product" from "is an Orca-removal problem" so the Executive
  Summary cannot be read against §3.

**Why this satisfies the Required Action.** Actual Orca CLI/API execution (rows 1, 4-9, 12-capture, 33a) is now
kept strictly separate from name-bound packaging/configuration (22, 23, 28-34, 38-42), shared schema (11-core,
12-writer, 15, 24-27, 28a, 29a, 37-core), historical names (1a, 10a, 19, 30-36) and optional legacy Orca
features (3, 10, 11-branch, 29b, 37-branch, 47). **§4, §12 and §14 were made consistent with it**: the
packaging/validator work (WP-6, WP-7) is now described as renaming class-4 couplings, not as removing runtime
dependencies.

**Two corrections the reclassification surfaced, reported against myself.** Re-deriving the inventory
mechanically found **three class-1 mechanisms iteration 1 missed entirely** —
`run_logging.py:1530-1548` and `turn_boundary.py:228-240` each `subprocess.run([orca, …])` (the latter *inside
the engine package*, reading `task-list`/`worker-list`/`gate-list`), and four production reads of
`ORCA_TERMINAL_HANDLE` — plus **one row wrongly called "not a dependency"**: the Final Review audit's
`input.md` is captured through the Orca CLI (`run_logging.py:3193-3201` → `:2981-3010` → `:1574-1600`). It also
showed that iteration 1's **"exactly two `ORCA_*` environment reads" is wrong**: the real figure is **11 reads
of 6 names** (`evidence/env_reads.py` → `evidence/22-orca-env-reads-v2.md`); the iteration-1 grep matched only
literal keys and missed every read through a module-level constant. §3.2 states the withdrawal explicitly. The
corrected class-1 surface is **larger** than iteration 1 reported, and none of it is in
`graph/routing/state/executor/ports/contracts` or in any `standalone_*` module.

### F-002 (G3, CRITICAL, BLOCKING) — the sequencing weakened the retained independence invariant — RESOLVED

**Accepted without reservation**, and it is the finding that changed the most. Iteration 1 offered a
"single-profile MVP" and selection-without-verification as user-selectable release paths. Re-reading
`SKILL.md:719-756` and `agent_profile.py:1200-1214,1222-1313` confirms that is a regression: the rule is
**categorical** — `:1200-1207` says in terms *"it applies to every materialized Worker/Reviewer pair, **on both
runtimes**, at every schema version including v1"* — so those were not product options at all.

**What changed.**
* **New ANALYSIS §7.3a** ("Worker/Reviewer independence is a CATEGORICAL invariant, and it decides what may
  ship") sets out the three admission answers with per-branch citations
  (`:1276-1277`, `:1280-1281`, `:1283-1286`, `:1291-1298`, `:1300-1309`, `:1311-1313`), the pre-delivery
  lifecycle (`SKILL.md:741-753`, `agent_profile.py:1593-1601`), and the two facts that settle the matter:
  (i) applying the rule to today's single-profile standalone pair returns
  `ADMISSION_REFUSED` / `WORKER_REVIEWER_MUST_DIFFER`, not "undeclarable"; (ii) the rule has **no invocation
  site on the standalone door** — `validate_effective_identity` is called only at `skill_policy.py:590` and
  `launcher.py:3018` (inside `orca_run_routing`), so Gate A is never reached by a standalone launch. Iteration 1's
  weaker claim ("pair independence is currently undeclarable") is replaced.
* The decisive citation is now in the analysis: `launcher.py:3011-3014` — *"Every validation the Coordinator's
  door applies must also land here or the shipped launcher becomes a weaker entrance into the same runtime."*
  That makes the Required Action the **repository's own rule**, not a reviewer preference.
* **§8 MUST-6 rewritten** from "declarable or explicitly declined" to "the standalone door must **ENFORCE** the
  categorical rule", with the two compliant shapes and the explicit statement that declining, labelling or
  deferring it is not an option.
* **§14 AC-11 added** — a **release acceptance condition**: no MEDIUM/HIGH release unless the required pair is
  admitted before any process exists, the rule **reused not re-implemented**, and a single profile treated as a
  legal *input* judged by the rule, never a release path.
* **§12 WP-4a added** (Gate A on the standalone door, verified by: a same-command MEDIUM/HIGH pair refused
  *before* any spawn; a cross-command pair proceeding; LOW risk unaffected per `SKILL.md:758-761`; and the two
  doors' verdicts asserted **equal** for the same input). WP-9, WP-11 and WP-13 now depend on it; **WP-13 is
  narrowed to same-command two-model pairs** and must implement the pre-delivery pair-admission barrier.
* **§11 ordering rewritten**: the release cut is between *cross-command role-aware* (ships with OS-53) and
  *same-command two-model* (waits for OS-52) — not between "single profile" and "role aware".
* **§10** loses the "label it and ship" mitigation and gains the "weaker second door" risk with MUST-6 as its
  only mitigation; the A1 row now includes the Gate-A port.
* **§13** adds the standalone Gate-A gap as a roadmap-visible safety item and a point that states the release
  cut explicitly.
* **§16 D2 narrowed** (to "does the product offer same-command two-model pairs before OS-52?", with
  "accept and deliver unverified" listed as **Not an option**) and **D4 reframed** (from "does role-aware ship?"
  to "how is the default cross-command pair chosen?"). **§15 H1 replaced** — the single-profile hypothesis is
  withdrawn and replaced by the cross-command one.

**Why this satisfies the Required Action.** Single-profile behaviour survives **only** as a compatibility
input that the categorical admission rule then judges (compliant at LOW risk, refused at MEDIUM/HIGH); a
compliant required pair is a **release acceptance condition** (AC-11); and every proposal that shipped the
independent MEDIUM/HIGH product by declining pair independence has been removed from §10, §11, §12, §13, §14,
§15 H1 and §16 D2/D4. **추론 — and the resolution is constructive, not merely restrictive:** Row 1 admits a
**cross-command** pair on the command alone with no model evidence, `DRIVER_KINDS = ("claude", "codex")`
already supports both, and the R10 evidence includes exactly such a mixed run — so the invariant is satisfiable
by the MVP today, which is why AC-11 costs the schedule nothing.

### F-003 (G2, MAJOR, BLOCKING) — an explicit product name treated as missing user intent — RESOLVED

**Accepted.** ORIGINAL_REQUEST §1 does supply both the Skill name (`worker-reviewer-orchestration`) and the
slash command, so listing them as unresolved user authority invented a decision and blocked work on an answer
that was already given.

**What changed.** **§16 D1** is rewritten as *"RESOLVED FROM THE EXPLICIT REQUIREMENT, not a user decision"*: it
quotes the requirement, states that the design proceeds on that name, explains that the five hard-coded
locations (`SKILL.md:2951`, `release_manifest.py:11-15`, `validate_skills.py:35-39`,
`validate_workflow_graph_docs.py:16`, `decision_contract.py:137`) describe **implementation work** (WP-6/7/8,
all class-4 rows in v2) rather than absent intent, and records that **it blocks nothing**. §16's preamble now
says the user-authority list is **D2, D3 and D4**. **§14's PLAN/DESIGN conditions** were changed from "the four
§16 decisions" to "the three remaining §16 decisions", naming D1's resolution; **§1's closing 설계 제안** was
changed the same way. Per the Required Action, D1 also records the single thing that could reopen it — a host
constraint making the required name impossible — explicitly as **new evidence that would raise a CONFLICT
then, not now**.

**Why this satisfies the Required Action.** D1 is resolved from the explicit requirement, removed from the
user-authority list and from the PLAN/DESIGN preconditions, and only genuinely undecided product choices
(D2, D3, D4) remain.

### F-004 (G2, MAJOR, BLOCKING) — two routing conclusions overstated their citations — RESOLVED

**Accepted.** Both overreaches are real.

**What changed.**
* **(i) "one run = one driver = one model" → withdrawn.** §5.1 now reads **one driver, unknown and unverified
  model identity**, and says why: the profile cannot express a model
  (`standalone_profile.py:580-589`), so the applied model comes from the CLI's own configuration, which is
  mutable — with `INSTALL.md:31-35` cited as the repository saying exactly that. The paragraph states that the
  corrected conclusion is **strictly worse** for the independence question, not better, and §7.3a follows it
  through.
* **(ii) the repair-routing citation corrected.** §5.2 row 8 no longer cites `artifact_identity.py:20-22` as
  evidence (it pins the byte-identical artifact **path**; it is silent about profiles). It is now labelled a
  **설계 제안** with a **correct** code citation: `executor.py:133-139` — a `PREPARE_REPAIR` re-dispatches
  *"The SAME role, the SAME phase and the SAME round"* (`role, kind = new["pending_role"], new["round_kind"]`)
  — so a **role-keyed** resolver satisfies the requirement by construction (추론), and the row says in terms
  that `artifact_identity.py:20-22` is **not** evidence for it.
* **Nearby tags swept for the same error.** §5.1's conclusion is re-split into 추론 (what the single profile
  proves) and 사실 (what it does not); §7.3's "pair independence is currently undeclarable" — which inferred a
  policy outcome from the same thin evidence — is replaced by §7.3a's branch-by-branch derivation; §5.2 row 3's
  "one preflight cache per RUN" was re-verified against `standalone_runtime.py:4094` and left as 사실; §7.1/§7.2
  (the four model layers, the selection/verification split) were re-read and left unchanged per N-002.
* The **same class of error found in my own §3** — a count asserted from a grep — is corrected in §3.2 and
  reported under F-001 above.

**Why this satisfies the Required Action.** "One model" is gone and replaced with unknown/unverified model
identity; same-profile repair routing is labelled a design requirement **and** given a correct citation; and
the surrounding fact/inference tags were rechecked rather than assumed.

### N-001 (non-blocking) — OS-46/OS-47 absent from tracked files — CARRIED FORWARD

**§15 U1 is unchanged** and still records that `grep -rn "OS-46\|OS-47"` over tracked `.md`/`.py`/`.yml`
returns zero hits at `bd49055`, that the authoritative lists are in Jira, and that §8.3's MUST selection is
therefore drawn from the repository's own recorded open items and labelled 추론. No OS-46/OS-47 content is
invented, and no claim of complete coverage is made.

### N-002 (non-blocking) — the harness and selection/verification distinctions — RETAINED

**§3.3** (the R10 harness is *not* shipped-entrypoint E2E evidence; `graph.EXECUTE_INTENT` is not traversed;
the "fully green terminal status — not established" row is preserved) and **§7.1/§7.2/§7.4** (the four model
layers; effort is never independence evidence, `agent_profile.py:186-191`; the requested aliases are not
assumed to be installed ids; the four candidates investigated and not adopted) are **retained unchanged**. The
only addition to §7 is §7.3a, which does not touch them. The other work the review called strong — the import
closure, the prompt-gap defects (§6), the recovery binding (§5.4), the packaging gap (§9) and the known-defect
citations (§1, §15) — is likewise unchanged except where a finding required it.

---


---

### Iteration 3 — the two findings that remained (F-001 residual, F-005 new)

Resolves `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration2.md` (RESULT: FAIL). That review scopes
itself: **F-002, F-003 and F-004 are RESOLVED** and were not reopened; **N-001 and N-002 remain retained**. Two
blocking findings remained, and both are accepted without reservation. The iteration-2 text above is kept as
the record of what that round did; **where it states a figure or a timing claim that iteration 3 corrects, the
corrections below govern** — specifically, iteration 2's "11 reads of 6 names" and its paraphrase of AC-11 as
"admitted before any process exists".

#### F-001 (G2, MAJOR, BLOCKING, carried from iteration 1) — RESOLVED

**Accepted without reservation.** The reviewer re-ran `env_reads.py`, reproduced its 11/6 output, and then
found three fixed-key production reads by source inspection that the tool structurally could not see. All
three are confirmed at HEAD:

| site | shape the v1 tool could not resolve | name |
|---|---|---|
| `turn_boundary.py:1077` | **conditional owner** — `(env if env is not None else os.environ).get(STOP_HOOK_CAP_ENV)` | `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` (`:1049`) |
| `turn_boundary.py:1345` | **conditional owner**, same shape | `ORCA_QUIESCENCE_RUN_ID` (`:1035`) |
| `orca_runtime_harness.py:7241` | **class-attribute key** — `os.environ.get(self.LIVENESS_ENV, "1")` | `ORCA_OS43_COORDINATOR_LIVENESS` (`:7228`) |

**What changed — the tool.** **New `evidence/env_reads_v2.py`**. It accepts an owner when **any node in its
subtree** is an `…environ` attribute or a bare `environ` name (so a conditional, an `or`, a `dict(...)` or an
aliased import all match), and resolves a key from a module-level, **class-level** or function-local
`NAME = "<str>"` binding reached as a bare name or as `self.NAME` / `cls.NAME` / `Class.NAME`; it also accepts
`.pop`, `.setdefault`, subscripts and `os.getenv`. Two changes matter more than that coverage, because the
iteration-2 defect was not only *missing* three shapes but **missing them invisibly**:
* it **reports every environ read whose key it cannot resolve** (section B of the output) instead of dropping it;
* it **cross-checks itself textually** against every line mentioning `environ`/`getenv` and lists any line the
  AST pass did not account for (section C) — which is how a *future* missed binding shape becomes visible.

**What changed — the evidence.** **New `evidence/23-orca-env-reads-v3.md`**: the complete table
(**14 reads / 9 names**; 7 reads of 2 names class 1, 7 reads of 7 names class 4), what v1 missed and why, a
**hand audit of every section-B and section-C line** (`standalone_env.py:164` keys a loop variable over a
credential-name set closed to three non-`ORCA_` names by `standalone_profile.py:115-125`;
`standalone_env.py:185` copies the environment and keys it only with `TIER_A_INHERITED` and `"PATH"`,
`:190-200`; `turn_boundary.py:1917` aliases `os.environ` but only **passes** it to the two reads already
counted, `:1930-1940`), and **the six residual blind spots the tool still has**, stated rather than implied. All **14** flagged items
(1 unresolved key + 13 cross-check lines) are dispositioned, not just the three quoted above.
`22-orca-env-reads-v2.md` is marked withdrawn in §Validation's artifact table.

**What changed — the inventory.** **New `evidence/32-dependency-inventory-v3.md`**, superseding v2 (chosen over
amending v2 in place, and said so at its top, so each iteration's inventory stays readable beside its finding).
It reproduces v2's row table **verbatim** — no row retyped, so none can drift — plus **row 53**, the missing
`ORCA_OS43_COORDINATOR_LIVENESS` coupling, classified **4** with its reason (the opt-out gates
`_begin_turn_boundary_liveness`, which writes a run-scoped lease through `lease_keeper`; neither branch
executes an `orca` command). Class 4 therefore moves **18 → 19**; no other class total changes and **no row's
class assignment changed**.

**What changed — the totals' label, F-001's second half.** v2 called its per-class figures "mechanisms" while
several rows describe facets of one surface. **§3.1 now states them as "classified inventory rows"**, and a
**new §3.1a** gives the deduplicated class-1 count with an explicit row→mechanism mapping: **9 classified rows
⇔ 5 distinct mechanisms** — three `orca` process boundaries (`harness._exec_orca`, `run_logging._run_orca_json`,
`turn_boundary._default_runner`), one Orca-minted-identifier coupling (`ORCA_TERMINAL_HANDLE`), and one
prompt-contract mandate. Rows 7 (the verbs) and 9 (the command-selection variable) are kept as rows because a
removal plan needs those facts, and are named as facets, not mechanisms. Classes 2–5 are **not** deduplicated,
with the reason given: nothing in them double-counts a single surface.

**What changed — the analysis text.** §3's header (52 → 53 rows, v3 as the live inventory), §3.1 (label +
class-4 total), §3.1a (new), §3.2's environment paragraph (**14/9**, both earlier figures explicitly withdrawn,
the auditability argument, and the claim scoped to *fixed-key reads in the stated scope*), and §14 **AC-1**
(which now says the count is computed **and its blind spots enumerated**, and points at the v3 artifacts).

**Why this satisfies the Required Action.** The sweep is extended to conditional `os.environ` owners and
class-level constant bindings; its residual blind spots are stated honestly in the tool's own docstring, in
§3 of the evidence file and in §3.2 of the analysis; the evidence and the analysis report the complete result
(**14 ≥ 14** fixed-key reads / **9** names in the stated scope); the missing liveness coupling is added and
classified (row 53); the affected total is recomputed (class 4 = 19); and the totals are **both** explicitly
labelled as classified inventory rows **and** accompanied by a deduplicated mechanism count — the review
offered either, and both are given because the two numbers answer different questions.

**추론 — one honest qualification the reviewer did not ask for.** "14 reads / 9 names" is now tagged as the
complete count **of fixed-key reads in the stated scope**, not as an unconditional exhaustive count. Sections B
and C are what make that auditable: a dynamically-keyed `ORCA_*` read introduced later would appear in the
cross-check, not in the headline. Asserting exhaustiveness twice is the specific error this finding punished,
and the third attempt deliberately does not repeat it.

#### F-005 (G2, MAJOR, BLOCKING, new in iteration 2) — RESOLVED

**Accepted without reservation.** The contradiction is real and I introduced it. Iteration 2 required a
same-command pair to be verified or refused *"before any process exists"* (ANALYSIS.md MUST-6, AC-11) and said
a failed verification *"spawns nothing"* (WP-13), while citing a lifecycle that **begins** with
`create/attach BOTH sessions`. Those cannot all hold.

**사실 — what the code and the contract actually scope.** `agent_profile.py:1240-1241` attaches the early
guarantee to the declaration-settled cases only: `ADMISSION_REFUSED` is *"reached before any Run exists
**whenever the declaration alone settles it**"*. `:1242-1246` defines
`ADMISSION_PENDING_VERIFICATION` as an obligation discharged *"on RESOLVED values, BEFORE the first delivery of
either role"* — and observing a resolved model needs a process to observe. `SKILL.md:739-741` gives the
structural reason a role-level barrier cannot substitute, `:743-749` fixes the order
(create/attach both sessions → verify worker → verify reviewer → deliver the first task), and `:751-753` states
the actual fail-closed guarantee: an unadmitted delivery is refused `model_selection_pair_unadmitted` and *at
that point* no `worker-start`/`dispatch`/`terminal send` runs. The guaranteed absence is of **task delivery**,
not of process existence.

**What changed.**
* **New §7.3b** — "The three admission states carry THREE DIFFERENT timing guarantees": the citations above,
  the lifecycle block quoted, and a three-row table giving, per state, *when it is decided*, *what is
  guaranteed absent on failure*, and *which existing reason code applies*
  (`WORKER_REVIEWER_MUST_DIFFER` / `AGENT_MODEL_NOT_SUPPORTED` / `model_selection_pair_unadmitted`).
* **§8 MUST-6** restated against those three states: declaration-settled ⇒ decided before any Run, Task,
  Dispatch, session or agent process; `pending` ⇒ both pre-work sessions created, both identities verified
  before the first task delivery, failure ⇒ no task delivered. It no longer claims "before any process exists"
  for the pending path.
* **§14 AC-11** rewritten as a two-part criterion with exactly that split, and with the sentence *"It does not
  guarantee that no process existed, and this criterion no longer claims that."*
* **§12 WP-4a** renamed "the DECLARATION-SETTLED half": it decides `independent`/`refused` before anything is
  created and **routes `pending` to WP-13's barrier instead of refusing it at declaration** — its verification
  row now asserts that a same-command *distinct-model* pair is classified `pending`, **not** refused at Gate A.
* **§12 WP-13** renamed "the PENDING half" and rewritten to implement the contract's own order, with the
  verification changed from "spawns nothing" to **no task delivery** (`model_selection_pair_unadmitted`), plus
  the teardown of the two pre-work sessions and `SKILL.md:753-755`'s refusal for a path that cannot hold both
  sessions open.
* **§16 D2** retimed: its iteration-2 parenthetical ("refuses an unverified same-command pair before any Run
  exists") is corrected to "true only of the declaration-settled cases", the decision is reframed as a
  product-surface choice over a **pending** input, and option (b) is restated as a refusal at the
  **pre-delivery barrier** rather than at Gate A.
* **§10**'s "weaker second door" mitigation retimed to the same per-state wording.

**Why this satisfies the Required Action.** The timing guarantees are split into the three admission states;
declaration-settled cases are decided before any Run/task-agent spawn; `pending_model_verification` permits the
contractually required creation/attachment of both pre-work sessions, requires positive pair admission before
the **first task delivery**, and guarantees only that failure produces **no task delivery**; and MUST-6,
AC-11, WP-4a, WP-13 and D2 now state the same three-state semantics with the existing reason codes. The
criterion is implementable against the contract it cites.

**추론 — and it exposed a precondition worth recording.** §7.3b adds a **미검증** note: whether a standalone
session can be created and its model positively verified *without* delivering work is not established for
either installed CLI — the same question as §15 U5 and the DR-9 `post_ready_delivery` residual. It is a
precondition of WP-13, not of WP-4a, which is a further reason the cross-command MVP is the right first
release and not merely the convenient one.

#### N-001 / N-002 — retained, unchanged

Neither was reopened. §15 U1 still records OS-46/OS-47 as absent from tracked evidence with no invented
content; §3.3 still separates the R10 harness from the shipped entrypoint; §7.1/§7.2/§7.4 still keep model
selection distinct from model verification and effort out of independence evidence.


---

### Iteration 4 — the two findings that remained (F-001 text contradiction + ledger; F-005 stage semantics + unowned barrier)

Resolves `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration3.md` (RESULT: FAIL). That review is
explicitly narrow — *"no new finding ID is required"* — and records **F-002, F-003 and F-004 as NOT
REGRESSED**; none of them was touched. N-001 and N-002 remain retained. It also accepts the underlying
iteration-3 evidence: the tool, the 14/9 count, the blind-spot disclosure, row 53, the class-4 total and the
9-row/5-mechanism mapping are all *"present and independently verified"*. What remained in both findings was
**text that contradicted those corrections**, plus one ledger omission and one unowned barrier. The correction
below is scoped to exactly that.

**How to read the three subsections together.** Each round's text is kept as the record of what that round did;
**the latest subsection governs wherever they differ.** Concretely: iteration 2's paraphrase of AC-11 as
*"admitted before any process exists"* and its *"9 class-1 mechanisms"* phrasing, and iteration 3's
three-final-state timing table, are **superseded by this subsection** — the live statements are §3.1/§3.1a
(9 classified rows ⇔ 5 mechanisms) and §7.3b (two evaluation stages).

#### F-001 — the stale row/mechanism conclusion, and the ledger omission — RESOLVED

**Accepted without reservation.** §3.1a removed the double-counting at :275-293 and then, nine lines later,
the §3 closing paragraph reintroduced *"The 9 class-1 mechanisms"* and listed row-level facets beside the
process boundaries. That contradicted both §3.1a and the v3 inventory it cites.

**What changed — the stale conclusion.** The closing **추론** paragraph of §3.1a's block (the paragraph the
review located at :308-313) is replaced. It now states the established result — **9 classified inventory rows
⇔ the 5 distinct mechanisms M1-M5** — and names its accurate components: M1 the Coordinator prompt's Orca
mandate, M2/M3/M4 the three `subprocess` boundaries, M5 the `ORCA_TERMINAL_HANDLE` coupling. The four facets
are named **as facets, with what each is a facet of**: row 7 (the 19-verb CLI surface) and row 9 (the
command-selection variable) span M2/M3/M4; row 12-capture is a call path through M3; row 33a
(`observe_orca_state`) is the function that issues M4's verbs. A parenthetical records what the paragraph used
to say, so the change is auditable rather than silent.

**What changed — the rest of §3, swept for the same error.** §3.1a's own closing prose previously named only
rows 7 and 9 as facets; it now names **all four** and adds the sentence *"the mechanism count is 5, not 9, and
no sentence in this analysis may say otherwise."* The two other surviving uses of the phrase were checked
individually and are **correct**, because each names genuine distinct mechanisms rather than facets — §3.2's
*"three class-1 mechanisms iteration 1 missed entirely"* (M3, M4, M5) and §9.2's *"two class-1 mechanisms the
new Skill must not route into"* (M3, M4) — and both now carry explicit `M…` labels so a reader can verify that
at a glance instead of re-deriving it.

**What changed — the command ledger.** `evidence/00-commands-run.md` gains an **iteration-4 §T correction
note** that records **both** observations in order: the first run, whose output was embedded with
`sed -n '1,100p'` and therefore **truncated section C to 5 of its 13 lines** (which is what row `N5` captured),
and the rerun that produced the full 50-line output with **13** cross-check lines, after which
`23-orca-env-reads-v3.md` was regenerated and its §2 audit extended to all 14 flagged items. **Row `N5` itself
is left exactly as written** — this ledger records what was observed when it was observed, and the review asked
for the rerun to be *recorded*, not for history to be rewritten. §U4 adds an iteration-4 re-run confirming the
delivered figure still reproduces (13, unchanged).

**Why this satisfies the Required Action.** The stale :308-313 conclusion is replaced with the established
9-row/5-mechanism result and its accurate components, with every facet named as a facet of a specific
mechanism and none presented as an additional mechanism; and the ledger now records both the initial truncated
result and the rerun, by appending a correction note rather than editing the historical line.

#### F-005 — timing by state name, and a barrier no package owned — RESOLVED

**Accepted without reservation, and the reviewer's diagnosis is exactly right.**
`effective_identity_admission` is pure over `(command, model, model_evidence_state)`, so **the same state name
is returned at two different lifecycle points**: `independent` at `:1276-1277` (commands differ, at
declaration) and at `:1295` within the `MODEL_EVIDENCE_VERIFIED` branch `:1293-1298` (same command, both models
verified and distinct — only true once both sessions exist); `refused` at `:1280-1286` / `:1300-1309`
(declaration-settled) and at `:1297` / `:1311-1313` (verified-equal; failed, `mismatch`, `stale` or partial
evidence). Iteration 3's three-row table therefore asserted a timing its own citations contradict. Verified at
HEAD before rewriting (ledger §U5).

**What changed — §7.3b, rewritten.** Retitled *"Admission is evaluated in TWO STAGES; timing is a property of
the stage, not of the state name"* and restructured around the two stages:

* **Stage 1 — declaration evaluation**, before any Run, Task, Dispatch, session or agent process exists; inputs
  are declared values only (`declaration_evidence_state`, `:1340-1342`). Its five-row table: cross-command ⇒
  `independent` (`:1276-1277`); `unverifiable` ⇒ `refused`/`AGENT_MODEL_NOT_SUPPORTED` (`:1280-1281`); no model
  ⇒ `refused`/`WORKER_REVIEWER_MUST_DIFFER` (`:1283-1286`); equal declared models ⇒ same refusal
  (`:1300-1309`); **distinct** declared models ⇒ `pending_model_verification` (`:1300-1309`). Failure guarantee:
  **nothing is created**. `agent_profile.py:1240-1241`'s *"whenever the declaration alone settles it"* is quoted
  as the clause that scopes the guarantee **to the stage, not to the word "refused"**.
* **Stage 2 — pre-delivery re-evaluation**, reached only by a pending pair and only after both sessions exist
  (`SKILL.md:743-749`, lifecycle block quoted). Its three-row table: both `verified` and distinct ⇒
  `independent`, deliver (`:1291-1298`); both `verified` and equal ⇒ `refused` (`:1293-1297`); failed /
  `mismatch` / `stale` / partial ⇒ `refused` (`:1311-1313`). Failure guarantee: **no task delivery** — no
  `worker-start`, `dispatch` or `terminal send`, refused `model_selection_pair_unadmitted`
  (`SKILL.md:751-753`) — explicitly **not** that no process existed. The two reason codes are placed at their
  two layers (the rule's `WORKER_REVIEWER_MUST_DIFFER`, the barrier's `model_selection_pair_unadmitted`), with
  `agent_profile.py:1593-1601` cited for the same split from the gate's side.

It closes with the general statement the last two rounds each missed: *"A state name alone never tells you when
a decision was taken or what its failure guarantees; the pair (stage, state) does"*, plus the note that Row 1 is
evaluated first in both stages but is only ever a stage-1 transition in practice, since a pair reaching stage 2
is by definition same-command.

**What changed — the unowned barrier, now owned.** Iteration 3 had WP-4a route a pending pair to *"WP-13's
pre-delivery barrier"* while also saying WP-13 waits for OS-52, so §16 D2 option (b) depended on a barrier no
listed package created. §12 now splits it:

* **WP-4a** is restated as **stage 1 only** and carries a pending pair **to WP-4b** — a package in the list.
* **WP-4b is new**: *the stage-2 pre-delivery barrier, refusal-only, shipping with the MVP*. It re-evaluates
  the rule at the first task delivery and refuses unless the result is `independent`. It has **no
  model-verification capability of its own and needs none** — without OS-52 no driver can produce a `verified`
  state, so every pending pair falls to `:1311-1313` and is refused, which is the correct fail-closed outcome.
  Its verification row asserts **both directions**: refuses without WP-13, admits once WP-13 supplies two
  verified distinct identities.
* **WP-13** is restated as *the verification legs that let stage 2 admit*, depending on WP-4b rather than
  owning the barrier.
* The dependency graph (`WP-4 → WP-4a → WP-4b → WP-9, WP-13`) and the release cut now include WP-4b in
  WP-0..WP-11, with a paragraph stating why the split was necessary.

**What changed — everything that restates it.** **AC-11** (§14) rewritten as a two-stage criterion, with the
sentence that the stage-2 barrier is *"a release-blocking deliverable in its own right (WP-4b) … it must not be
deferred into WP-13"*. **MUST-6** (§8) rewritten around the two stages with per-stage citations and reason
codes, and the ownership line WP-4a / WP-4b / WP-13. **§16 D2** option (b) now refuses at *WP-4b's stage-2
barrier*, with a new **사실** paragraph recording that iteration 3 left it unowned and a **추론** naming (b)'s
real cost — with no verifier present it is "accept the input and always refuse it" until WP-13 lands, which is
why (a) stays recommended. **§1** and **§10**'s restatements, **§11**'s ordering paragraph (the barrier is not
deferred with the verification), and **§4**'s matrix row (*"two call sites"*, not one) are aligned to the same
wording. **§7.3a**'s condition→answer table gains a **`stage` column** and two previously-folded rows
(verified-equal, requested-equal) so it can no longer be read as a declaration-time-only table.

**Why this satisfies the Required Action.** §7.3b and MUST-6 are rewritten around **two evaluation stages
rather than three final-state labels**; each stage's citations and reason codes match the transitions the
review specified (`:1276-1277` / `:1280-1286` / `:1300-1309` for stage 1; `:1291-1298` / `:1293-1297` /
`:1311-1313` for stage 2); the minimal refusal-only pre-delivery barrier is assigned to **WP-4b, a real work
package that exists before WP-13/OS-52**, so WP-4a no longer routes into an absent package and D2 option (b) is
implementable without being removed; and the stage-based wording is propagated to AC-11, WP-13, D2, §1, §10,
§11, §4 and §7.3a.

#### What was deliberately NOT changed

Per the review's own scope limit: F-002, F-003 and F-004 (recorded NOT REGRESSED) were not reopened; N-001 and
N-002 were not touched; **no evidence file other than `00-commands-run.md` was modified** — the tool, the 14/9
measurement, the blind-spot disclosure, row 53 and the v3 inventory were verified by the reviewer and neither
Required Action asked for a re-tool or a re-measurement; and nothing was re-derived or re-tagged beyond the
sentences the two findings name and the cross-references those edits made inconsistent.


---

### Iteration 5 — the one point that remained (F-005: the capability precondition)

Resolves `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration4.md` (RESULT: FAIL). That review records
**F-001 RESOLVED**, **F-002/F-003/F-004 NOT REGRESSED**, N-001/N-002 retained, and *"no new finding ID is
needed"*. One point remained, and the correction below is scoped to exactly it and its propagation.
**The latest subsection governs** wherever the three earlier rounds differ: iteration 4's claim that WP-4b is
the pre-OS-52 refusal path, and its D2 option (b), are **superseded here**.

#### F-005 — the pre-OS-52 `pending` path bypassed Gate A's capability precondition — RESOLVED by option (i)

**Accepted without reservation. The reviewer is right and I verified every leg at HEAD before rewriting
anything** (ledger §Y1-Y9).

**사실 — the order of checks, which iterations 3 and 4 both wrote around.**
`validate_effective_identity` (`agent_profile.py:1530-1609`) runs the **capability precondition first**
(`:1553-1564`): if any required entry declares a model and `MODEL_SELECTION_VERIFIED_CAPABILITY` is not in
`model_capabilities`, it **raises `AGENT_MODEL_NOT_SUPPORTED`**. Only afterwards (`:1566-1602`) does it call
`effective_identity_admission`, where a *capable* placement's distinct requested models may remain `pending`.
Its own docstring (`:1541-1548`) says the capability *"defaults to EMPTY, and both real production doors …
pass nothing"*. The launcher bypasses nothing (`launcher.py:3018-3021`, with `:3011-3016` stating that the
default `model_driver=None` *"offers an EMPTY set and a declared model is refused with
AGENT_MODEL_NOT_SUPPORTED before the Run exists"*). Locked both directions by
`test_os49_effective_identity.py`: `:350-360` asserts the refusal under the **default** set; `:323-333` reaches
`pending` **only** by passing `model_capabilities=CAPABLE`. Both test modules were run read-only and pass
(ledger §Y7-Y8: 31 and 14 tests, OK).

**사실 — why option (ii) is unavailable, stated as evidence rather than as an assumption.** The capability is
granted **iff** a driver exposes a callable `select_and_verify` (`agent_profile.py:1345-1369`).
`grep -rn "def select_and_verify" scripts/` returns **23 definitions, 22 of them inside `test_*` modules**; the
only non-test definition is **`fake_adapter.py:282`**, the fake adapter. `agent_profile.py` and
`orca_runtime_harness.py` merely consume it. There is **no production driver** that can both request a
selection and positively observe the resolution, which is precisely what `SKILL.md:712-717` says in the Skill's
own words: *"이 release에서 실제 runtime 경로에는 그런 capability가 없으므로, model을 선언한 profile은
`AGENT_MODEL_NOT_SUPPORTED`로 막힌다. 이는 누락이 아니라 설계된 fail-closed 동작이다"*. **추론** Option (ii)
therefore has no honest basis, and the Required Action's own condition — *"you may only choose (ii) if you can
cite real code that does this today"* — is not met. **This correction takes option (i).**

**What changed — §7.3b (the primary fix).** Stage 1 now **opens with the capability precondition**, ahead of
its admission table, as three new 사실/추론 paragraphs plus a new **first table row**:
*"any required role declares a model and the run has NO `MODEL_SELECTION_VERIFIED_CAPABILITY` ⇒ refused —
nothing is created; the admission rule is never reached | `:1553-1564` | `AGENT_MODEL_NOT_SUPPORTED`"*. The
`pending` row is now conditioned *"…and the run HAS the capability"* and cites *"(reached only past
`:1553-1564`)"*. Stage 2's opening sentence now reads that only a **capable** placement can reach it. And the
closing paragraph's claim is corrected: **WP-4b is not the pre-OS-52 refusal path** — it is the stage-2 barrier
*for capable placements*, and on a real pre-OS-52 run it is **unreachable**, because stage 1 has already
refused.

**What changed — everything that restated it.** **MUST-6** (§8): stage 1 must call
**`validate_effective_identity` whole, never `effective_identity_admission` directly**, with the precondition
named as the first thing it does and the note that no production driver supplies the capability, so a
pre-OS-52 declared model is refused *there*; stage 2 is marked capable-only; the ownership line now reads
WP-4a (stage 1 *including the precondition*) / WP-4b (*built with the MVP but unreachable pre-OS-52*) /
WP-13 (*the verification legs, which first make WP-4b reachable*). **AC-11** (§14) is split into **1a** (the
precondition) and **1b** (the admission rule), and adds that **no release option may call
`effective_identity_admission` without the precondition in front of it — that would be the partial bypass this
criterion exists to forbid**. **WP-4a** (§12) now specifies the whole-function call with
`model_capabilities=model_selection_capabilities(<driver>)`, mirrors `launcher.py:3011-3021`, and its
verification row leads with *"a declared model with no capability is refused `AGENT_MODEL_NOT_SUPPORTED`
before any spawn — the behaviour `test_os49_effective_identity.py:350-360` already locks"*; the door-parity
assertion the review flagged at :1255 now holds for the stated reason — **both doors call the same whole
function**. **WP-4b** is restated as refusal-only *for capable placements*, explicitly **unreachable on a real
pre-OS-52 run**, still built and proven against a capable fixture driver, with an added assertion that it is
unreachable on a no-capability run. **WP-13** is restated as supplying the driver whose `select_and_verify`
grants the capability — *"without which WP-4a's precondition refuses the declaration and WP-4b never runs"*.
The **§11 release cut** and **§11's ordering paragraph** now say the pre-OS-52 refusal happens entirely at
stage 1. **§1** and **§10** carry the same wording, §10 adding that calling the admission rule without the
precondition *"would be exactly the partial bypass that makes a second door weaker"*. **§7.3a**'s
condition→answer table gains a preamble stating it is **not the first check**.

**What changed — §16 D2: option (b) is WITHDRAWN.** D2 now opens with the capability fact and its citations,
records that the old option (b) — *"accept the input, create both pre-work sessions, refuse at the stage-2
barrier"* — **cannot happen** because the declaration is refused before any session exists, and states that
option (ii) of the Required Action is unavailable with the grep as evidence. The remaining options both refuse
**at the declaration stage, before any process exists, with no barrier involved**: **(a)** cross-command only,
with a parse-time product-level message (recommended); **(b′)** accept the input and let the **existing** Gate A
refuse it with `AGENT_MODEL_NOT_SUPPORTED`, reusing `validate_effective_identity` unchanged; **(c)** block the
release. A paragraph states plainly that (a) and (b′) are **not** the withdrawn (b) — they differ from it in
*when* they refuse, not merely in wording — and why (a) is recommended: `AGENT_MODEL_NOT_SUPPORTED` is a true
but unhelpful answer to a user who typed two model names.

**Why this satisfies the Required Action.** The capability precondition is now part of stage 1 everywhere it is
described (§7.3b, MUST-6, AC-11 1a, WP-4a, §1, §10, §7.3a's preamble); option **(i)** is taken, so a pre-OS-52
same-command/model declaration **refuses early as `AGENT_MODEL_NOT_SUPPORTED` at the declaration stage, before
any process**; D2 option (b) is removed and replaced by options that refuse at that stage; WP-4b remains the
stage-2 refusal-only barrier **for capable placements** and is stated to be unreachable without a capability;
WP-13 is what makes it reachable; and `validate_effective_identity` is **reused whole, never partially
bypassed** — a requirement now written into MUST-6, AC-11 and WP-4a rather than merely implied.

**추론 — one consequence worth recording.** Resolving this strictly **shrinks** what the pre-OS-52 product
offers: there is no same-command two-model path at all before OS-52, not even a refused-late one. That is the
correct reading of the repository's own fail-closed design (`SKILL.md:712-717` calls it *"설계된 fail-closed
동작"*), and it makes the cross-command MVP of §11 not merely the recommended path but the **only** compliant
one before OS-52.

#### Minor note from the review, fixed in passing

The v3 inventory quotes M2's source as `orca_runtime_harness.py:2216-2226`, a range that ends inside
`_exec_orca`'s docstring; the `subprocess.run` is at **`:2229-2231`** (method `:2223-2235`), verified at HEAD
(ledger §Y9). **The mechanism claim is unaffected.** Per the dispatch, `32-dependency-inventory-v3.md` is left
**byte-identical** and the discrepancy is recorded as errata in `evidence/00-commands-run.md` §Z; the range
quoted in **§3.1a of this analysis** is corrected.

#### What was deliberately NOT changed

F-001 (recorded RESOLVED), F-002, F-003 and F-004 (recorded NOT REGRESSED) were not reopened; N-001 and N-002
were not touched; **no evidence file other than `00-commands-run.md` was modified**; and nothing was
re-derived, re-tooled or re-tagged beyond the sentences F-005 names and the cross-references those edits made
inconsistent.

## Validation

### Commands run

The complete, purpose-annotated ledger is **`artifacts/runs/run_cbeaf0ab09ba/evidence/00-commands-run.md`**,
with an **appended "ITERATION 2" section** — nothing above it was rewritten.
*Iteration 1:* 10 baseline/environment probes (A1–A10), 3 shipped-engine read-only probes (B1–B3), 4
import-closure computations (C1–C4), 7 grep inventories (D1–D7), 6 heartbeats, 1 `worker_done`.
*Iteration 2:* 3 baseline re-verifications (G1–G3), 11 finding-driven citation re-reads (H1–H11, every
citation used in a corrected conclusion re-read at HEAD **before** it was used), 7 reclassification sweeps
(I1–I7, including the new stdlib-only AST tool `evidence/env_reads.py`), 4 heartbeats and 1 `worker_done` on
that round's dispatch ids.
*Iteration 3:* 3 baseline re-verifications (M1–M3), 9 F-001 verifications (N1–N9 — the three missed reads
confirmed at HEAD **before** being counted, the new `evidence/env_reads_v2.py` run, and a hand disposition of
every line its sections B and C flagged), 3 F-005 citation reads (O1–O3), 4 heartbeats and 1 `worker_done` on
that round's ids.
*Iteration 4:* the **§T correction note** to the iteration-3 ledger (both the truncated 5-line observation and
the 13-line rerun, recorded without editing the historical `N5` line), 7 verifications (U1–U7 — baseline,
validator, the delivered count re-reproduced, the per-branch admission-state read at
`agent_profile.py:1270-1315` that confirms the reviewer's stage diagnosis, the pending lifecycle re-read, and
the sweep for every stale row/mechanism phrasing), 3 heartbeats and 1 `worker_done` on that round's ids.
*Iteration 5:* 11 verifications (§Y1–Y11 — the check order inside `validate_effective_identity`, the
`select_and_verify` census that settles option (ii), the launcher's capability derivation, the two locking
tests read-only, the Skill's own fail-closed statement, the M2 range, baseline and validator), the §Z errata
note, 3 heartbeats and 1 `worker_done` on the **new** `task_b5f13248900e` / `ctx_72bc436ef183` ids.
**Y7 and Y8 ran two existing test modules read-only** — `scripts.test_os49_effective_identity` (31 tests, OK)
and `scripts.test_os49_launcher_parity` (14 tests, OK) — which this dispatch explicitly permits; **no full lane
was run and no test was modified, added or skipped.** Every other command was read-only. The full test-suite lanes were **deliberately not run**
(forbidden for this ANALYSIS). The known main CI failure (OS-51, actions run 41474604544) was **not**
reproduced, fixed, worked around, skipped or re-run — only cited; neither was the Decision Policy/Gate
`explicit_user_authority` defect touched.

### `git status --porcelain`

```
?? artifacts/runs/run_0bd6e3d6ba4d/   … (20 pre-existing run dirs, not mine)
?? artifacts/runs/run_cbeaf0ab09ba/   <- this run, the only addition that is mine
?? claude_help.txt
?? codex_help.txt
?? orca_agent_launch_help.txt
?? orca_orchestration_worker_start_help.txt
?? orca_terminal_create_help.txt
```

**No tracked file is modified, added or deleted.** No `M`, `A`, `D` or `R` line exists. The five root
`*_help.txt` files and the other 20 `artifacts/runs/*` directories are pre-existing untracked files that this
dispatch did not read as inputs, delete or move. Nothing under `~/.claude/`, `~/.orca/` or any global setting
was touched; no other run's artifacts were written. The exact output is re-verifiable with
`git status --porcelain`.

### `validate_skills.py`

Re-run read-only again in iteration 5, as the dispatch permits, and **reported, not acted on**:

```
$ python3 scripts/validate_skills.py
Skill validation PASSED (922 checks)
Validated both skills, shared templates/reviews, routing, and policy gates.
exit 0
```

Nothing it flags was fixed, because it flagged nothing. This run is also the evidence cited in §3.0 and in
F-001's resolution that the packaging/validator couplings are **class 4**: 922 checks completed on this host
with **no Orca call at all**.

### Secret hygiene of my own artifacts

`grep -rniE "dcap_|sk-|ghp_|Bearer |token=|ANTHROPIC_API_KEY=|/Users/<user>"` over
`artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md` and `artifacts/runs/run_cbeaf0ab09ba/evidence/` returns no
match other than the literal pattern strings in this paragraph and in `evidence/00-commands-run.md`'s own
hygiene section. No token, no dispatch-capability string, no auth material and no credential **value** or
**reference** appears anywhere. Home paths are written as `/Users/<user>/...`. `standalone_env.py` is cited by
**name only**, exactly as that module's own contract requires (`standalone_env.py:16-18`: *"Only NAMES appear
in this module … and that includes the secret reference"*). The three closure JSONs contain module paths,
import statements and counts only.

### Artifacts written

| path | what |
|---|---|
| `artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md` | this Worker Result |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/00-commands-run.md` | the command ledger |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/import_closure.py` | the stdlib-only closure tool (reproducible) |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/10-import-closure-installed-skill.json` | 55-module closure |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/11-import-closure-installed-skill-eager.json` | 14-module eager closure |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/12-import-closure-repo-launcher.json` | 54-module repo-layout closure |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/20-orca-cli-strings.md` | 37 `orca` CLI string literals |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/21-orca-env-vars.md` | 43 `ORCA_*` names (iteration 1; its "2 production env reads" line is **superseded** by `22-…-v2.md`) |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/22-orca-env-reads-v2.md` | it. 2 — 11 reads / 6 names; **WITHDRAWN**, superseded by `23-…-v3.md` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/env_reads.py` | it. 2 — the first AST env-read sweep; **superseded** by `env_reads_v2.py` (it could not see a conditional `os.environ` owner or a class-attribute key) |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/env_reads_v2.py` | **new (it. 3)** — the corrected sweep: any `environ`-bearing owner, module/class/local key bindings, **plus** an unresolved-key report and a textual cross-check |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/23-orca-env-reads-v3.md` | **new (it. 3)** — **14 reads / 9 names**, the three v2 misses, the hand audit of every flagged line, and the tool's six residual blind spots |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/30-dependency-inventory.md` | the iteration-1 48-row inventory, **SUPERSEDED banner prepended, body unchanged** |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/31-dependency-inventory-v2.md` | it. 2 — the 52-row reclassified inventory; **SUPERSEDED banner prepended, body unchanged** |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/32-dependency-inventory-v3.md` | it. 3 — **53 rows** (v2's table verbatim + row 53, the liveness coupling), totals labelled as classified inventory rows, the deduplicated 5-mechanism class-1 count, the corrected env-read figure. **Unchanged in iteration 4** (the review verified it; the contradiction was in the analysis text, not here) |

**Iterations 4 and 5 each changed `ANALYSIS.md` and appended to `evidence/00-commands-run.md`. No other
evidence file was modified in either round** — `env_reads_v2.py`, `23-orca-env-reads-v3.md` and
`32-dependency-inventory-v3.md` are byte-identical to what iteration 3 delivered and what the iteration-3 and
iteration-4 reviews independently verified. The one known discrepancy inside `32-dependency-inventory-v3.md`
(M2's quoted source range) is recorded as errata in `evidence/00-commands-run.md` §Z rather than edited, per
the iteration-5 dispatch; §3.1a of this analysis carries the corrected range.

---

## Decision Record

**Scope of this record: my own conduct in ANALYSIS iteration 5, not the subject matter.** The request grants
read-only analysis authority within stated limits and explicitly asks that items needing user authority be
RECORDED (§16); recording them is the deliverable, not an open decision of mine.

I crossed no autonomy boundary. Concretely: I modified **no tracked file**; I wrote only under
`artifacts/runs/run_cbeaf0ab09ba/` — `ANALYSIS.md` **in place** and `evidence/00-commands-run.md`
**appended**; **no other evidence file was touched**, and `32-dependency-inventory-v3.md` was deliberately left
byte-identical with its M2 range discrepancy recorded as errata, exactly as the dispatch directed. The two
`unittest` modules I ran (ledger §Y7, §Y8) are **existing targeted tests executed read-only**, which this
dispatch explicitly permits — no test was modified, added or skipped, and **no full lane was run**. I ran no
other forbidden command: no git write verb, no `gh`, no Jira change, no install/upgrade, no nested
orchestration verb, no `orca orchestration reset`, and **no model turn beyond this dispatched session**. I did
not touch `~/.claude/`, `~/.orca/`, global settings, auth or permissions; I did not enter PLAN, DESIGN or
IMPLEMENTATION; and I neither fixed, worked around, hid nor re-ran OS-51 or the Decision Policy/Gate
`explicit_user_authority` defect. I used only the ids injected for **this** dispatch
(`task_b5f13248900e` / `ctx_72bc436ef183`).

**Choosing option (i) was not a product decision reserved to the user.** The Required Action made (ii)
conditional on citing real code that can request *and* positively verify a model selection today. I ran that
census (ledger §Y2): of 23 `select_and_verify` definitions in `scripts/`, 22 are in `test_*` modules and the
only other is `fake_adapter.py:282`. The condition is **not met**, so (i) is the only honest option — a
repository fact, not a preference. It also strictly **shrinks** what the analysis claims the pre-OS-52 product
may offer, and withdrawing D2 option (b) removes an option **I invented** and that the code makes impossible.
D2 itself stays open for the user, with options (a), (b′) and (c).

**The failure mode of the previous rounds, addressed once more.** Before completing I re-read §7.3a, §7.3b,
MUST-6, WP-4a/WP-4b/WP-13, AC-11, the §11 release cut and D2 end-to-end, looking only for a sentence that still
lets a declared model reach `pending` or WP-4b without a capability. That pass is what caught the `pending`
table row, stage 2's opening sentence, WP-4b's verification row, the §11 ordering paragraph and §10's
mitigation bullet.

**This is the final iteration of the run's budget.** If the gate still fails, the run escalates as
`MAX_ITERATIONS_REACHED`; nothing in this record anticipates or pre-empts that judgement, and no claim here is
softened to court a PASS.

No assumption was required for any conclusion: where evidence was absent I recorded 미검증 or 가설 (§15 and the
미검증 note in §7.3b), and where authority was absent I recorded it in §16 rather than deciding it.

```decision-gate
{
  "ledger_schema_version": 1,
  "boundary": "B2",
  "source": "worker",
  "role": "worker",
  "run": "run_cbeaf0ab09ba",
  "phase": "analysis",
  "iteration": 5,
  "responsible_phase": "analysis",
  "state": "CLEAR",
  "reason_code": null,
  "open_decision_item": false,
  "open_item": null,
  "assumption": null,
  "evidence": {},
  "verdict": "",
  "source_binding": "artifacts/runs/run_cbeaf0ab09ba/",
  "recorded_at": "2026-12-17T16:58:50Z",
  "prior_open_decision_items": [],
  "grounds": "Read-only ANALYSIS correction within the granted authority: no tracked file modified (git status --porcelain shows no tracked change at the start and at the end of iteration 5), writes confined to artifacts/runs/run_cbeaf0ab09ba/ (ANALYSIS.md updated in place; evidence/00-commands-run.md appended), no other evidence file touched -- 32-dependency-inventory-v3.md deliberately left byte-identical with its range discrepancy recorded as errata, exactly as the dispatch directed. The two unittest modules run (Y7, Y8) were existing targeted tests executed read-only, which this dispatch explicitly permits; no test was modified, added or skipped and no full lane was run. No forbidden command: no git write verb, no gh, no Jira change, no install/upgrade, no nested orchestration verb, no model turn beyond this dispatched session; no global settings, auth or permission touched; no PLAN/DESIGN/IMPLEMENTATION entered; OS-51 and the Decision Policy/Gate explicit_user_authority defect neither fixed, worked around nor re-run. Only the ids injected for THIS dispatch were used on lifecycle messages. The review's scope was honoured: F-001 (RESOLVED) and F-002/F-003/F-004 (NOT REGRESSED) were not reopened, N-001 and N-002 were left retained, no finding id was invented, and only what F-005 names plus the cross-references those edits made inconsistent was changed. F-005 is accepted without reservation and traced by id in the Review Feedback Resolution section's Iteration 5 subsection. Its resolution does not widen this worker's autonomy and does not exercise a user-reserved choice: option (i) was taken because the Required Action's own condition for option (ii) -- citing real code that requests and positively verifies a model selection today -- is not met, which is a repository FACT established by a census of every select_and_verify definition rather than a product preference, and it strictly SHRINKS what the analysis says the pre-OS-52 product may offer. Withdrawing D2 option (b) removes an option this worker had invented and that the code makes impossible; it leaves D2 itself open, with options (a), (b-prime) and (c), as a user decision. The items that genuinely need user authority remain RECORDED in section 16 (D2, D3, D4) as the request requires, which is this phase's deliverable and not an open decision of this worker's own conduct. The Decision Gate Contract's machine-control fields versus its own CLOSED KEY SET remains the known separately-tracked defect; this record emits only closed-set keys, so it is valid under either reading and the defect stays visible.",
  "scope": "ANALYSIS iteration 5 worker conduct."
}
```
