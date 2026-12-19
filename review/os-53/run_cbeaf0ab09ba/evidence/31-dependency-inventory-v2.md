> **SUPERSEDED by `32-dependency-inventory-v3.md`** (review finding F-001, iteration 2). Its §1 table is
> reproduced there verbatim plus one new row (53, the `ORCA_OS43_COORDINATOR_LIVENESS` coupling); its §3
> totals are relabelled as classified inventory rows with a separate deduplicated mechanism count; and its §4
> environment-read figure of "11 reads / 6 names" is WITHDRAWN in favour of 14 reads / 9 names. Kept for
> traceability.

# evidence/31-dependency-inventory-v2.md — Orca dependency inventory, RECLASSIFIED (A1, iteration 2)

**Supersedes `30-dependency-inventory.md`** for classification and totals. Written in response to review
finding **F-001**, which showed that iteration 1 assigned class 1 to rows whose cited code executes with no
Orca present. Baseline `main` @ `bd49055`.

## 0. The classification rule, applied strictly

The five classes are ORIGINAL_REQUEST §5 A1's, quoted and then applied **literally**:

1. **real external Orca runtime dependency** — the cited code path **executes an `orca` binary, calls an Orca
   API, or requires an Orca Run/Task/Dispatch/terminal to exist, at execution time**. The test is mechanical:
   does this path `subprocess.run([orca, …])`, or read an identifier only an Orca runtime mints?
2. **source-level coupling to Orca modules** — imports or reads an **Orca-named Python module of this
   repository** (`orca_runtime_harness`, `orca_adapter`), or a module-level constant defined inside one.
3. **shared policy / schema coupling** — one contract legitimately shared by both runtimes.
4. **name-only historical compatibility** — the token "orca" appears (a directory name, an env-var name, a
   refusal code, a method name) with **no runtime consequence**: the code runs identically with no Orca installed.
5. **optional legacy Orca-only feature** — ships, is Orca-only, and nothing on the standalone path needs it.

**Two corrections of method, both forced by F-001.**

* *A refusal is not a dependency.* A symbol that exists **only** to refuse when Orca is absent
  (`ORCA_RUNTIME_UNAVAILABLE`, `ORCA_INTERRUPT_PRIMITIVE_ABSENT`, `ORCA_ORCHESTRATION_UNAVAILABLE`) is **class
  4** — a name. It is listed next to the class-1 row it protects, never counted as one.
* *A name-bound build artifact is not a runtime dependency.* `release_manifest.SKILL_NAMES`,
  `required_skill_paths`, `validate_skills.SKILL_DIRS` and `validate_workflow_graph_docs.SKILL` all execute to
  completion with no Orca on the machine (evidence B3: `validate_skills.py` passed 922 checks on this host
  without any Orca call). They are **class 4** — name couplings — and the *work* they imply is packaging work,
  not Orca-removal work.

**Non-dependency rows.** Three kinds of row belong in the inventory for completeness but are **not
dependencies** and are therefore **excluded from the class totals**, marked `—` with a reason:
`gap` (something missing, e.g. "`standalone` appears 0 times in README.md"), `anti` (code that *prevents* an
Orca dependency, e.g. `standalone_env`), and `neutral` (code with no Orca relation at all, e.g. the PTY stack).
Inventing a sixth *dependency* class would misreport them; forcing them into one of the five would be worse.

## 1. The reclassified inventory

| # | Surface | Source path:line | Symbol | Executes `orca` / needs an Orca Run? | Class | Removal needed for an Orca-free machine? | Reusable? |
|---|---|---|---|---|---|---|---|
| 1 | Coordinator prompt | `orca-worker-reviewer-orchestration/SKILL.md:45-74` | §2 Mandatory Orca Orchestration Contract | **yes** — `<ORCA> skills get orchestration` / `orca-cli`, then real Run/Task/Dispatch | **1** | **yes** | structure yes, text no |
| 1a | Coordinator prompt | `SKILL.md:72-77` | `REASON: ORCA_ORCHESTRATION_UNAVAILABLE` | no — it is row 1's **refusal** half | **4** | rename | the fail-closed shape yes |
| 2 | Coordinator prompt | `SKILL.md:116-151` | §4 Runtime Parameters | no — `worker=`/`reviewer=`/`phases=`/`risk=` are runtime-neutral; **no `runtime=` axis exists** | **—** gap | n/a (add the axis) | yes, extended |
| 3 | Coordinator prompt | `SKILL.md:775+` | §6 Orca-native Worker Placement | **yes when used** (Orca terminals/worktrees) | **5** (its implementation is row 7's class 1) | re-home | the placement concept maps to profile `worktree` |
| 4 | Orca CLI process boundary | `scripts/orca_runtime_harness.py:2216-2226` | `_resolve_orca()`, `_exec_orca()` | **yes** — the one `subprocess.run([orca, …])` of the harness | **1** | retain for the compat path | no, by design |
| 5 | Orca CLI process boundary | `scripts/run_logging.py:1530-1548` | `_orca_command()`, `_run_orca_json()` | **yes** — a second, independent `subprocess.run([orca, …])` | **1** | **yes** (see row 19) | the redaction machinery yes |
| 6 | Orca CLI process boundary | `scripts/deterministic_workflow/turn_boundary.py:228-240` | `orca_command()`, `_default_runner()`, `_orca_json()` | **yes** — a third `subprocess.run([orca, …])`, **inside the engine package** | **1** | **yes** for the new product's turn boundary | the boundary logic yes |
| 7 | Orca CLI verbs | 17+ verbs; see §2 below | `orchestration run-create/run-show/task-create/task-list/task-update/worker-start/worker-list/worker-show/worker-release/worker-abandon/dispatch-show/gate-list/check`, `terminal create/send/list/close/action`, `skills get` | **yes** | **1** | retain for compat | no |
| 8 | Orca runtime identity | `orca_runtime_harness.py:2718,5935,8946,9649` | `ORCA_TERMINAL_HANDLE` (via `SELF_HANDLE_ENV`) | **yes** — an identifier only an Orca runtime mints | **1** | **yes** | no |
| 9 | Orca binary selection | `orca_runtime_harness.py:2217`, `run_logging.py:1531`, `turn_boundary.py:229` (via `ORCA_COMMAND_ENV`, `:163`) | `ORCA_CLI_COMMAND` | **yes** — it names the binary that is then executed | **1** | **yes** | no |
| 10 | Orca adapter | `scripts/deterministic_workflow/orca_adapter.py` (1748 lines) | `OrcaAdapter` | **yes when selected**; imported **deferred** (`launcher.py:3038+`) | **5** | retain; must never be a required import | no |
| 10a | Orca adapter | `orca_adapter.py:601,1738` | `ORCA_INTERRUPT_PRIMITIVE_ABSENT`, `ORCA_RUNTIME_PRIMITIVES` | no — a typed **refusal** inside row 10 | **4** | rename | the honesty pattern yes |
| 11 | Recovery | `scripts/deterministic_workflow/recovery_runtime.py:876-893,988-992` | the **injected, optional** `runner` (`runner: Any = None`, guarded by `if self.runner is not None`) | **conditionally** — only when a runner is injected | **3** core **+ 5** for the Orca branch | no (the core); the branch is optional | **yes** |
| 12 | Final-review audit | `scripts/run_logging.py:3193-3201` → `:2981-3010`, `:1574-1620` | `write_final_review_audit_record(..., capture=…)` → `capture_stored_task_spec` / `capture_delivery_evidence` | **conditionally** — `capture=True` executes `orca`; `capture=False` records `CAPTURE_DISABLED_ERROR` | **3** (the writer) **+ 1** (the gated capture) | the capture, yes; the writer, no | **yes** — and its signature already carries `reviewer_requested_model` / `reviewer_resolved_model` / `reviewer_model_state` |
| 13 | Prompt composition | `scripts/deterministic_workflow/launcher.py:2904-2917` | `_import_orca_runtime()` (deferred) | no — the import alone runs no Orca command | **2** | **yes** (extract) | the functions used, yes |
| 14 | Prompt composition | `launcher.py:2899-2902` | `_skill_md_path()` → `harness.SKILL_MD_PATH` | no | **2** | re-home | yes |
| 15 | Prompt composition | `orca_runtime_harness.py:1719-1881` | `dispatch_context()` | no — pure text assembly | **3** (the contract; reached through row 13's class 2) | **extract, do not fork** | **yes, must be shared** |
| 16 | Prompt composition | `orca_runtime_harness.py:131` (+ `:118`), consumed at `:1821` | `PROJECT_ROOT` → `drill_down=(str(PROJECT_ROOT),)` | no | **2** + a defect | **yes** | the concept yes, the resolution no |
| 17 | Prompt composition | `orca_runtime_harness.py:140`, `:1825-1828` | `REPO_QUALITY_PROFILE` | no | **2** | re-home | yes |
| 18 | Prompt composition | `orca_runtime_harness.py:169-170` | `SKILL_MD_PATH`, `REVIEWER_VERDICT_CONTRACT` (import-time disk read) | no | **2** | re-home | yes |
| 19 | Run logging | `run_logging.py:1522` | `ORCA_RUNTIME_CLOSURE` (a manifest list name) | no | **4** | rename | yes |
| 20 | Fake adapter | `scripts/deterministic_workflow/fake_adapter.py` (deferred harness import) | `orca_runtime_harness` vocabulary reuse | no | **2** | re-home with row 15 | yes |
| 21 | Fake-agent shim | `orca_runtime_harness.py:149` | `FAKE_AGENT_SHIM` (a repository-local path) | no | **2** | **yes** | no |
| 22 | Policy resolution | `scripts/decision_contract.py:137,153` | `_ORCHESTRATION_SKILL = "orca-worker-reviewer-orchestration"` | no — a **directory name** string, not a module | **4** | **yes** (parameterise) | yes |
| 23 | Policy resolution | `decision_contract.py:135,147` | `SKILL_DIR_ENV = "ORCA_SKILL_DIR"` | no | **4** | rename | yes |
| 24 | Policy resolution | `decision_contract.py:157-186` | `resolve_policy()` | no | **3** | no | **yes, unchanged** |
| 25 | Decision ledger | `scripts/decision_gate.py:142-195` | `CLOSED_LEDGER_RECORD_FIELDS` (40) | no | **3** | no | **yes, unchanged** |
| 26 | Agent routing | `scripts/agent_profile.py:1200-1214,1222-1313,1530-1610` | the **categorical** effective-identity rule, `effective_identity_admission`, `validate_effective_identity` | no | **3** | no — it must be **extended to the standalone door** | **yes, unchanged** |
| 27 | Agent routing | `agent_profile.py:197` | `MODEL_SELECTION_VERIFIED_CAPABILITY` | no | **3** | no | yes |
| 28 | Config resolution | `scripts/quality_profile.py:27` | `DEFAULT_PROFILE_PATH = ".orca/quality-profile.yaml"` | no | **4** (the directory name) | rename, compat-read both | yes |
| 28a | Config resolution | `quality_profile.py:514-560` | the quality-profile **schema** | no | **3** | no | **yes, unchanged** |
| 29 | Config resolution | `scripts/agent_profile.py:74-75` | `.orca/agent-profiles.yaml` (project + `~/`) | no | **4** (the directory name) | rename, compat-read both | yes |
| 29a | Config resolution | `agent_profile.py:103,248-258` | the v2 `{command, model}` role-value **schema** | no | **3** | no | **yes** — the catalog substrate |
| 29b | Agent routing | `launcher.py:2944-3037` | `orca_run_routing()` — only `build_orca_adapter` calls it | no (routing itself) | **5** | re-home the routing, drop the Orca framing | yes |
| 30 | Env — refusal codes | `launcher.py:2889,2893,2896,3104,3630,3804-3858,4157`; `standalone_preflight.py:728` | `ORCA_RUNTIME_UNAVAILABLE`, `ORCA_ADAPTER_REQUIRES_*`, `ORCA_RUN_*` | no — **string constants in refusal messages, never env reads** | **4** | rename only | yes |
| 31 | Env — own storage | `launcher.py:87,92,2830,107` | `ORCA_OS40_RUNTIME_STATE_DIR`, `ORCA_OS40_CHECKPOINT_DIR` | no — this project's own directories | **4** | rename | yes |
| 32 | Env — CI lane | `scripts/ci_lane.py:67,481` | `ORCA_CI_LANGGRAPH_LANE` | no | **4** | rename | yes |
| 33 | Env — Stop hook | `turn_boundary.py:1013-1607`; `SKILL.md:2829-2951` | `ORCA_QUIESCENCE_HOME`, `ORCA_QUIESCENCE_RUN_ID`, `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` | no — the **host is Claude Code** (`CLAUDE_PROJECT_DIR`, `CLAUDE_CODE_SESSION_ID`) | **4** | rename | **yes** — it is a Claude Code hook |
| 33a | Turn boundary | `turn_boundary.py:370-380,703-712` | `observe_orca_state` → `task-list`/`worker-list`/`gate-list` | **yes** | **1** (reached through row 6) | **yes** for the new product | the verdict logic yes |
| 34 | Env — spawn token | `standalone_env.py:55` | `ORCA_SKILLS_STANDALONE_SPAWN_TOKEN` | no — this repo's own diagnostic marker | **4** | rename only | yes |
| 35 | Env — child scrub | `standalone_env.py:63-66,105-133,248-257` | `FORBIDDEN_CHILD_ENV_PREFIXES` incl. `"ORCA_"`; `_orca_directories()`; `assert_orca_unreachable()` | no — it **removes** every PATH dir holding `orca` and **raises** if the child can still resolve it | **—** anti | **no — keep verbatim** | **yes, verbatim** |
| 36 | Observation | `watchdog_observation.py` | `RunObservationPort.orca_state` (method **name**) | no — the standalone implementation answers it from its own journal | **4** | rename later | **yes** |
| 37 | Watchdog core | `watchdog_*.py`, `coordinator_liveness.py`, `launcher.py:3909-4502` | `watchdog once/run/status`, `recover` | no (core); the `--adapter orca` branch is row 10 | **3** core **+ 5** branch | no | **yes** |
| 38 | Packaging | `scripts/release_manifest.py:11-15` | `SKILL_NAMES` 2-tuple, `ORCHESTRATION_SKILL_NAME` | **no** — runs with no Orca | **4** | **yes** (name coupling) | the machinery yes |
| 39 | Packaging | `release_manifest.py:101-141` | `required_skill_paths()`, `if skill_name == ORCHESTRATION_SKILL_NAME` | **no** | **4** | **yes** | yes |
| 40 | Packaging | `release_manifest.py:174-181` | the `unexpected Skill package files` rule | **no** | **4** | **yes** | yes |
| 41 | Validator | `scripts/validate_skills.py:35-39,116,1680-3743` | `SKILL_DIRS`, `LIFECYCLE_SKILL_DIR`, ~16 pairwise `must not contain` assertions | **no** — 922 checks passed on this host with no Orca call | **4** | **yes** | yes, parameterised |
| 42 | Validator | `scripts/validate_workflow_graph_docs.py:16` | `SKILL = ROOT/"orca-worker-reviewer-orchestration"/"SKILL.md"` | **no** | **4** | **yes** (1 line) | **yes, logic unchanged** |
| 43 | CI | `.github/workflows/ci.yml:26-137` | both lanes × py3.11/3.12/3.13 | **no** | **—** neutral | extend | **yes** |
| 44 | Install docs | `INSTALL.md:5-7,45-51` | "Prerequisites: **Orca**"; "the orchestration variant additionally requires Orca built-in `orchestration`/`orca-cli`" | documents rows 1/4/7 | **—** doc of class 1 | **yes** (rewrite) | structure yes |
| 45 | Install docs | `INSTALL.md`, `README.md` | the word `standalone` — **0 occurrences in either** | — | **—** gap | **yes (add)** | — |
| 46 | Engine entrypoint | `orca-worker-reviewer-orchestration/tools/run_workflow.py:19-25` | the dual-layout import shim | no — neither import target is Orca-named | **—** neutral (a *repository*-layout coupling) | re-home | yes |
| 47 | Engine entrypoint | `launcher.py:3151-3208` | `build_parser()`; the `orca` member of `--adapter` | no (parser); row 10 when chosen | **5** (that one choice) | no | yes, extended |
| 48 | PTY / drivers / capture / lifecycle / identity / interrupt / journal / preflight / profile | 9 `standalone_*` modules, ≈13.5k lines | the whole OS-37/48 runtime | **no** — stdlib only, no Orca symbol anywhere | **—** neutral | no | **yes, unchanged** |
| 49 | Audit / artifact identity / stores | `audit.py`, `audit_wrapper.py`, `standalone_journal.py`, `artifact_identity.py`, `checkpoint_store.py`, `durable_store.py`, `runtime_state.py` | run-scoped append-only state | **no** — plain filesystem | **—** neutral | no | **yes, unchanged** |
| 50 | Engine policy core | `graph.py`, `routing.py`, `state.py`, `executor.py`, `contracts.py`, `ports.py`, `graph_spec.py` | the OS-40 engine | **no** | **—** neutral | no | **yes, unchanged** |
| 51 | Historical harness | `scripts/os37_r10_*` (1874 lines) | the R10 real-agent evidence harness | no | **—** neutral (experimental) | n/a | as prior evidence only |
| 52 | Third-party | `requirements-langgraph.txt` | `langgraph==0.2.76` + 4 pins | no | **—** neutral (not Orca) | no | yes |

## 2. The Orca CLI verb surface, enumerated

Derived by scanning production modules (tests, fixtures and the `os37_r10_*`/`os48_*` harnesses excluded) for
command tuples passed to an `orca` process boundary:

```
orchestration: run-create, run-show, task-create, task-list, task-update, worker-start,
               worker-list, worker-show, worker-release, worker-abandon, dispatch-show,
               gate-list, check
terminal:      create, send, list, close, action
skills:        get
```

Iteration 1 reported "the 9 CLI verbs". That undercounted: the real surface is **19 verbs across 3 command
groups**, and two of them (`gate-list`, `task-list`/`worker-list` via `turn_boundary`) are reached from
**inside the engine package**, not only from `orca_runtime_harness`.

## 3. Recomputed class totals

Counting **mechanisms, not documents**: each row counts once in each class it carries (a split row counts in
both), and `—` rows do not count.

| class | definition | rows | count |
|---|---|---|---|
| **1** real external Orca runtime dependency | executes `orca` / needs an Orca Run at execution time | 1, 4, 5, 6, 7, 8, 9, 12 (capture half), 33a | **9** |
| **2** source-level coupling to Orca modules | imports/reads `orca_runtime_harness` / `orca_adapter` or a constant inside one | 13, 14, 16, 17, 18, 20, 21 | **7** |
| **3** shared policy / schema coupling | one contract shared by both runtimes | 11 (core), 12 (writer), 15, 24, 25, 26, 27, 28a, 29a, 37 (core) | **10** |
| **4** name-only historical compatibility | "orca" appears; the code runs identically with no Orca | 1a, 10a, 19, 22, 23, 28, 29, 30, 31, 32, 33, 34, 36, 38, 39, 40, 41, 42 | **18** |
| **5** optional legacy Orca-only feature | ships, Orca-only, standalone needs none of it | 3, 10, 11 (branch), 29b, 37 (branch), 47 | **6** |
| **—** non-dependency | gap (2, 45), anti (35), doc (44), neutral (43, 46, 48, 49, 50, 51, 52) | 11 rows | **not counted** |

### What changed versus iteration 1, and why

| moved | from | to | reason |
|---|---|---|---|
| `release_manifest.SKILL_NAMES` / `required_skill_paths` / unexpected-files (38-40) | 1 | **4** | the code executes with no Orca; the coupling is to a **directory name** |
| `validate_skills.SKILL_DIRS` (41) | 1 | **4** | same; 922 checks passed on this host with no Orca call |
| `validate_workflow_graph_docs.SKILL` (42) | 1 | **4** | same |
| `ORCA_QUIESCENCE_*` (33) | 1 + 4 | **4** | the hook host is Claude Code; **but** its Orca state read is split out as row **33a** = class 1 |
| `ORCA_INTERRUPT_PRIMITIVE_ABSENT` (10a) | 1 | **4** | a refusal token is not a dependency |
| `ORCA_ORCHESTRATION_UNAVAILABLE` (1a) | 1 | **4** | same |
| `decision_contract._ORCHESTRATION_SKILL` (22) | 2 | **4** | it names a **directory**, not a module |
| the dual-layout import shim (46) | 2 | **—** neutral | neither import target is Orca-named |
| `INSTALL.md` prerequisites (44) | 1 | **—** doc | documentation of rows 1/4/7, not a second mechanism |
| `run_logging` orca subprocess (5) | *absent* | **1** | **newly found**: a second independent `subprocess.run([orca, …])` |
| `turn_boundary` orca subprocess (6, 33a) | *absent* | **1** | **newly found**: a third one, **inside the engine package** |
| `recovery_runtime` optional runner (11) | *absent* | **3 + 5** | **newly found**, and correctly split: core is Orca-free, the branch is guarded |
| final-review audit capture (12) | "none" | **3 + 1** | **newly found**: `capture_stored_task_spec` reads the Task spec through the Orca CLI |
| `ORCA_TERMINAL_HANDLE` (8) | *absent* | **1** | **newly found**: 4 production env reads of an Orca-minted identifier |

## 4. Corrected measurement: `ORCA_*` environment reads

Iteration 1 reported **"exactly two production `os.environ` reads of an `ORCA_*` name"**. That was an artefact
of a grep that only matched a **literal** key immediately after the bracket
(`environ(\.get)?[\(\[]["']ORCA_`), so every read through a module-level constant was invisible. Recomputed
with an AST sweep that resolves module-level `NAME = "ORCA_…"` bindings:

| path:line | name | how | class |
|---|---|---|---|
| `scripts/orca_runtime_harness.py:2217` | `ORCA_CLI_COMMAND` | literal | **1** |
| `scripts/run_logging.py:1531` | `ORCA_CLI_COMMAND` | literal | **1** |
| `scripts/deterministic_workflow/turn_boundary.py:229` | `ORCA_CLI_COMMAND` | via `ORCA_COMMAND_ENV` (`:163`) | **1** |
| `scripts/orca_runtime_harness.py:2718` | `ORCA_TERMINAL_HANDLE` | via `SELF_HANDLE_ENV` | **1** |
| `scripts/orca_runtime_harness.py:5935` | `ORCA_TERMINAL_HANDLE` | via `SELF_HANDLE_ENV` | **1** |
| `scripts/orca_runtime_harness.py:8946` | `ORCA_TERMINAL_HANDLE` | via `SELF_HANDLE_ENV` | **1** |
| `scripts/orca_runtime_harness.py:9649` | `ORCA_TERMINAL_HANDLE` | via `SELF_HANDLE_ENV` | **1** |
| `scripts/decision_contract.py:147` | `ORCA_SKILL_DIR` | via `SKILL_DIR_ENV` | **4** |
| `scripts/deterministic_workflow/launcher.py:92` | `ORCA_OS40_RUNTIME_STATE_DIR` | via `RUNTIME_STATE_DIR_ENV` | **4** |
| `scripts/deterministic_workflow/launcher.py:107` | `ORCA_OS40_CHECKPOINT_DIR` | via `CHECKPOINT_DIR_ENV` | **4** |
| `scripts/ci_lane.py:481` | `ORCA_CI_LANGGRAPH_LANE` | via `LANE_ENV` | **4** |

**11 reads, 6 distinct names, of which 2 names (7 reads) are class 1.** The iteration-1 figure is withdrawn.

## 5. What the reclassification does NOT change

The import-closure measurements are unaffected (they were computed by AST, not by grep): 55 modules from the
installed entrypoint, 14 eager, 54 from the repository launcher, every `orca_runtime_harness` / `orca_adapter`
import deferred, `langgraph` the only third-party package. The conclusion those support — that **the engine
package is importable and installable with no Orca present** — stands, and the corrected class-1 set
(9 mechanisms, none of them in `graph/routing/state/executor/ports/contracts` or in any `standalone_*` module)
is the sharper statement of it.
