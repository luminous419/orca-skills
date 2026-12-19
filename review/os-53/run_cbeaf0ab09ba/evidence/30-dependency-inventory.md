> **SUPERSEDED for classification and totals by `31-dependency-inventory-v2.md`** (review finding F-001).
> The rows below are kept verbatim for traceability; the class assignments and the derived totals in this
> file are the iteration-1 ones and are withdrawn. Read v2 for the corrected classification, the split rows,
> the recomputed totals, the enumerated Orca CLI verb surface, and the corrected `ORCA_*` env-read count.

# evidence/30-dependency-inventory.md — full Orca dependency inventory (A1)

Baseline `main` @ `bd49055`. Classes are ORIGINAL_REQUEST §5 A1's five:

1. **real external Orca runtime dependency** — needs an `orca` binary/API/Run at execution time
2. **source-level coupling to Orca modules** — imports/reads an Orca-named module of THIS repo
3. **shared policy / schema coupling** — one contract legitimately shared by both runtimes
4. **name-only historical compatibility** — the word "orca" with no runtime consequence
5. **optional legacy Orca-only feature** — ships, is Orca-only, and nothing standalone needs it

"Remove?" = must be removed or re-homed before a machine with no Orca can run the new Skill.

| # | Surface | Source path:line | Function / symbol | Actual call path | Class | Remove? | Reusable? |
|---|---|---|---|---|---|---|---|
| 1 | Coordinator prompt | `orca-worker-reviewer-orchestration/SKILL.md:45-74` | §2 "Mandatory Orca Orchestration Contract" | the Coordinator (an LLM) reads it and MUST create real Orca Run/Task/Dispatch; `<ORCA> skills get orchestration` / `orca-cli` | **1** | **YES** | structure yes, text no — must be rewritten runtime-neutral |
| 2 | Coordinator prompt | `orca-worker-reviewer-orchestration/SKILL.md:72-77` | `STATUS: BLOCKED` / `REASON: ORCA_ORCHESTRATION_UNAVAILABLE` | fail-closed when no Orca guide loads | **1** | **YES** | the fail-closed *shape* yes; the Orca trigger no |
| 3 | Coordinator prompt | `orca-worker-reviewer-orchestration/SKILL.md:116-151` | §4 Runtime Parameters | `worker=`/`reviewer=`/`max-iterations=`/`phases=`/`profile=`/`risk=` — **no `runtime=`, and the word `standalone` appears 0 times in the whole file** | **1** | **YES** | yes, extended with role→model/driver |
| 4 | Coordinator prompt | `orca-worker-reviewer-orchestration/SKILL.md:775+` | §6 "Orca-native Worker Placement" | worktree/terminal placement via Orca | **5** | re-home | the placement *concept* maps to profile `worktree` |
| 5 | Skill name / slash command | `orca-worker-reviewer-orchestration/` (dir), `release_manifest.py:11-15`, `validate_skills.py:35-39` | `ORCHESTRATION_SKILL_NAME`, `SKILL_DIRS` | directory name is the command name and the manifest key | **4** + **1** (packaging) | **YES** (new name) | the manifest machinery yes |
| 6 | Policy resolution | `scripts/decision_contract.py:137,153` | `_ORCHESTRATION_SKILL = "orca-worker-reviewer-orchestration"` | `candidate_skill_paths()` → repo-layout fallback | **2** | **YES** | yes — make the skill-dir name a parameter |
| 7 | Policy resolution | `scripts/decision_contract.py:135,147-149` | `SKILL_DIR_ENV = "ORCA_SKILL_DIR"` | env override for the SKILL.md location | **4** | rename | yes |
| 8 | Policy resolution | `scripts/decision_contract.py:157-186` | `resolve_policy()` | fail-closed `DECISION_POLICY_REQUIRED` if no SKILL.md found | **3** | no | **yes, unchanged** |
| 9 | Prompt composition | `scripts/deterministic_workflow/launcher.py:2899-2902` | `_skill_md_path()` → `harness.SKILL_MD_PATH` | standalone → launcher → harness → `decision_contract.candidate_skill_paths` | **2** | re-home | yes |
| 10 | Prompt composition | `scripts/deterministic_workflow/launcher.py:2904-2917` | `_import_orca_runtime()` | **deferred** import of `orca_runtime_harness`; called by `build_standalone_prompt_composer` (`:2208`), `_skill_md_path`, `orca_run_routing` | **2** | **YES** (extract) | the *functions used* yes; the Orca-driving class no |
| 11 | Prompt composition | `scripts/orca_runtime_harness.py:1719-1881` | `dispatch_context()` | the ONLY renderer of the agent prompt — used by BOTH `--adapter orca` and `--adapter standalone` | **3** (contract) living inside a **2** (Orca module) | **extract, do not fork** | **yes, must be shared** |
| 12 | Prompt composition | `scripts/orca_runtime_harness.py:131` | `PROJECT_ROOT = Path.cwd() if _INSTALLED_LAYOUT else REPO_ROOT` | reaches `dispatch_context:1821` `drill_down=(str(PROJECT_ROOT),)` | **2** + defect | **YES** | the *concept* yes, the resolution no |
| 13 | Prompt composition | `scripts/orca_runtime_harness.py:140,1825-1828` | `REPO_QUALITY_PROFILE` | import-time fallback when `quality_profile=None` | **2** | re-home | yes |
| 14 | Prompt composition | `scripts/orca_runtime_harness.py:169-170` | `SKILL_MD_PATH`, `REVIEWER_VERDICT_CONTRACT` | module-import side effect; reads SKILL.md from disk | **2** | re-home | yes |
| 15 | Orca CLI invocation | `scripts/orca_runtime_harness.py:1953,2216-2239` | `OrcaRuntimeHarness._resolve_orca()`, `_exec_orca()`, `call()` | every `orca …` subprocess | **1** | retain for the compat path | no (Orca-only, by design) |
| 16 | Orca CLI invocation | `scripts/orca_runtime_harness.py:3211,3217` | `orca skills get orchestration` / `orca-cli` | preflight guide load | **1** | retain for compat | no |
| 17 | Orca CLI invocation | `scripts/orca_runtime_harness.py:3272,3279,3425,3471,5944,6023,6119,8730,8969` | `terminal create`, `orchestration run-create`, `task-create`, `task-list`, `worker-start`, `terminal send`, `check`, `worker-release`, `terminal close` | the Orca dispatch lifecycle | **1** | retain for compat | no |
| 18 | Orca adapter | `scripts/deterministic_workflow/orca_adapter.py` (1748 lines) | `OrcaAdapter` | `--adapter orca` only; imported **deferred** at `launcher.py:3038+` | **5** | retain, do not ship as required | no |
| 19 | Orca adapter | `scripts/deterministic_workflow/orca_adapter.py:601,1738` | `ORCA_INTERRUPT_PRIMITIVE_ABSENT`, `ORCA_RUNTIME_PRIMITIVES` | typed refusal of `interrupt` at 1.4.197 | **1** (refusal) | retain | the *honesty pattern* yes |
| 20 | Fake adapter | `scripts/deterministic_workflow/fake_adapter.py` | deferred `orca_runtime_harness` import | the `--demo` / scripted path reuses harness vocabulary | **2** | re-home | yes |
| 21 | Env — consumed | `scripts/orca_runtime_harness.py:2217`, `scripts/run_logging.py:1531` | `ORCA_CLI_COMMAND` | **the only two `os.environ` reads of an `ORCA_*` name in production code** | **1** / **4** | re-home | yes |
| 22 | Env — refusal codes | `launcher.py:2889,2893,2896,3104,3630,3804-3858,4157`; `standalone_preflight.py:728` | `ORCA_RUNTIME_UNAVAILABLE`, `ORCA_ADAPTER_REQUIRES_*`, `ORCA_RUN_*` | **string constants in refusal messages, not env reads** | **4** | rename only | yes |
| 23 | Env — Stop hook | `turn_boundary.py:1013-1607`; SKILL.md:2951 | `ORCA_QUIESCENCE_HOME`, `ORCA_QUIESCENCE_RUN_ID`, `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` | the Claude Code Stop-hook turn-end boundary | **4** (named) + **1** (hook host) | rename | yes — it is a **Claude Code** hook, not an Orca one |
| 24 | Env — child scrub | `standalone_env.py:63-66,105-133,248-257` | `FORBIDDEN_CHILD_ENV_PREFIXES` incl. `"ORCA_"`; `_orca_directories()`; `assert_orca_unreachable()` | removes every PATH dir holding an `orca` binary and RAISES if the child can still resolve `orca` | **4 — anti-dependency** | **NO — keep** | **yes, keep verbatim** |
| 25 | Env — spawn token | `standalone_env.py:55` | `ORCA_SKILLS_STANDALONE_SPAWN_TOKEN` | this repo's own diagnostic marker, authorizes nothing | **4** | rename only | yes |
| 26 | Config resolution | `scripts/quality_profile.py:27` | `DEFAULT_PROFILE_PATH = ".orca/quality-profile.yaml"` | `resolve_quality_profile(root)`; reached by `launcher.py:2222-2228` on the standalone path | **4** (dir name) + **3** (schema) | rename dir (compat-read both) | **yes** |
| 27 | Config resolution | `scripts/agent_profile.py:74-75` | `.orca/agent-profiles.yaml` (project + `~/`) | `orca_run_routing` (`launcher.py:2944+`) — **Orca path only** | **4** + **5** | re-home | **yes** — v2 already carries per-role `{command, model}` (`:103,248-258`) |
| 28 | Agent routing | `scripts/agent_profile.py:197` | `MODEL_SELECTION_VERIFIED_CAPABILITY` | Gate A/B on the Orca path | **3** | no | yes — the vocabulary is runtime-neutral |
| 29 | Audit / ledger | `scripts/deterministic_workflow/audit.py`, `audit_wrapper.py` | run-scoped append-only audit | pure filesystem under `artifacts/runs/<run>/` | **none** | no | **yes, unchanged** |
| 30 | Decision ledger | `scripts/decision_gate.py:142-195` | `CLOSED_LEDGER_RECORD_FIELDS` (40) | gate record validation | **3** | no | **yes, unchanged** |
| 31 | Artifact identity | `scripts/deterministic_workflow/artifact_identity.py:120-168` | `run_artifact_root`, `artifact_basename` | `artifacts/runs/<run_id>/<PHASE>.md` | **none** | no | **yes, unchanged** |
| 32 | Run logging | `scripts/run_logging.py:1522,1531` | `ORCA_RUNTIME_CLOSURE`, `ORCA_CLI_COMMAND` | run-scoped log CLI | **4** / **1** | re-home | yes |
| 33 | Recovery / watchdog | `watchdog_*.py`, `recovery_*.py`, `launcher.py:3909-4502` | `watchdog once/run/status`, `recover` | `_add_adapter_selection` offers `fake|orca|standalone`; `--adapter orca` needs `--run-owner` | **3** core + **5** Orca branch | no | **yes** |
| 34 | Observation | `watchdog_observation.py` (4 `orca` string hits) | `RunObservationPort.orca_state` | the port METHOD is named `orca_state`; the standalone implementation answers it from its own journal | **4** (name) | rename later | **yes** |
| 35 | Packaging | `scripts/release_manifest.py:11-15` | `SKILL_NAMES` 2-tuple | `release_files`, `verify_source_tree` | **1** (packaging) | **YES** | the machinery yes |
| 36 | Packaging | `scripts/release_manifest.py:101-141` | `required_skill_paths()` with `if skill_name == ORCHESTRATION_SKILL_NAME` | the `tools/` payload ships for exactly one skill name | **1** | **YES** | yes |
| 37 | Packaging | `scripts/release_manifest.py:174-181` | `unexpected Skill package files` | any file under a `SKILL_NAMES` root that is not in `required` FAILS the build | **1** | **YES** | yes |
| 38 | Validator | `scripts/validate_skills.py:35-39,116,1680,3391-3403` | `SKILL_DIRS`, `LIFECYCLE_SKILL_DIR`, the ~16 `loop_skill must not contain …` assertions | 922 checks, hard-coded to exactly two skill names | **1** | **YES** | yes, parameterised |
| 39 | Validator | `scripts/validate_workflow_graph_docs.py:16` | `SKILL = ROOT/"orca-worker-reviewer-orchestration"/"SKILL.md"` | graph-contract ↔ engine agreement | **1** | **YES** | **yes, unchanged logic** |
| 40 | CI | `.github/workflows/ci.yml:26-137` | `langgraph-present` / `langgraph-absent` × py3.11/3.12/3.13 | runs `validate_skills.py`, `validate_workflow_graph_docs.py`, `ci_lane`, `verify_package.py`, `build_release` | **3** | extend | **yes** |
| 41 | Install docs | `INSTALL.md:5-7,45-51` | "Prerequisites: **Orca**"; "The orchestration variant additionally requires Orca built-in `orchestration`/`orca-cli`" | human procedure | **1** | **YES** | structure yes |
| 42 | Install docs | `INSTALL.md`, `README.md` | the word `standalone` | **0 occurrences in either file** | **gap** | **YES (add)** | — |
| 43 | Engine entrypoint | `orca-worker-reviewer-orchestration/tools/run_workflow.py:19-25` | the dual-layout import shim | `scripts/run_workflow.py` **does not exist**; the only entrypoint is inside the Skill directory | **2** (layout) | re-home | yes |
| 44 | Engine entrypoint | `launcher.py:3151-3208` | `build_parser()` | `--adapter {fake,orca,standalone}`, `--standalone-profile`, `--agent-profile`; **no `worker=`/`reviewer=`/model/effort flags** | **3** | extend | yes |
| 45 | PTY / drivers | `standalone_pty.py`, `standalone_drivers.py`, `standalone_capture.py`, `standalone_lifecycle.py`, `standalone_identity.py`, `standalone_interrupt.py`, `standalone_journal.py`, `standalone_preflight.py`, `standalone_profile.py` (≈13.5k lines) | the whole OS-37/48 runtime | stdlib only; no Orca symbol anywhere | **none** | no | **yes, unchanged** |
| 46 | Historical harness | `scripts/os37_r10_real_agent.py` (842), `os37_r10_graph_prompt_e2e.py`, `os37_r10_recovery_prompt_e2e.py`, `os37_r10_standalone_e2e.sh`, `os37_r10_fixture.py` | the R10 real-agent evidence harness | **composes its own prompts and calls `build_standalone_adapter` once per dispatch**; `:349-367` records that `graph.EXECUTE_INTENT` is **not** traversed | **not a dependency** — experimental harness | n/a | **as evidence only, never as E2E proof of the shipped entrypoint** |
| 47 | Fake agent shim | `scripts/orca_runtime_harness.py:149` | `FAKE_AGENT_SHIM = REPO_ROOT/"scripts"/"fake_bin"/"fake-agent"` | repository-local; absent in an installed tree — `orca_run_routing:2950+` refuses without routing for exactly this reason | **2** | **YES** | no |
| 48 | Third-party | `requirements-langgraph.txt` | `langgraph==0.2.76` + 4 pins | 3 modules in the closure import `langgraph` | **none** (not Orca) | no | yes |

## Derived totals

* Import closure of the shipped entrypoint: **55 modules**, of which **41** are the engine package.
* Modules in the closure that import an Orca-named module: **3** (`launcher.py`, `orca_adapter.py`, `fake_adapter.py`) — **every one of them deferred**.
* Modules in the closure that contain an `orca`-executable / `orca <verb>` string literal: **6** — `orca_runtime_harness.py` (15), `turn_boundary.py` (7), `standalone_env.py` (4, all of them *removals*), `watchdog_observation.py` (4), `run_logging.py` (3), `launcher.py` (1).
* Production `os.environ` reads of an `ORCA_*` name: **2**.
* `standalone_*` modules referencing the model-selection vocabulary: **0**.
