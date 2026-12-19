# evidence/21-orca-env-vars.md — the `ORCA_*` name inventory (HEAD bd49055)

Generated read-only. Column 'production read' = the name is read from `os.environ` by a non-test, non-fixture module.

## 1. The only two names production code READS from the environment

```
scripts/orca_runtime_harness.py:2217:        configured = os.environ.get("ORCA_CLI_COMMAND")
scripts/run_logging.py:1531:    return os.environ.get("ORCA_CLI_COMMAND", "orca")
```

## 2. Every distinct ORCA_* name in the repository, with occurrence count

| name | occurrences | first non-test definition site |
| --- | --- | --- |
| `ORCA_ADAPTER` | 21 | scripts/deterministic_workflow/launcher.py:2835 |
| `ORCA_ADAPTER_REQUIRES_AGENT_PROFILE` | 19 | scripts/deterministic_workflow/launcher.py:2888 |
| `ORCA_ADAPTER_REQUIRES_OBJECTIVE` | 7 | scripts/deterministic_workflow/launcher.py:2887 |
| `ORCA_ADAPTER_REQUIRES_STATE` | 13 | scripts/deterministic_workflow/launcher.py:2886 |
| `ORCA_AGENT_HOOK_` | 1 | — (docs/Skill only) |
| `ORCA_AGENT_HOOK_ENDPOINT` | 1 | — (docs/Skill only) |
| `ORCA_AGENT_HOOK_TOKEN` | 9 | scripts/deterministic_workflow/standalone_env.py:10 |
| `ORCA_APP_VERSION` | 0 | — (docs/Skill only) |
| `ORCA_APP_VERSION_OBSERVATIONS` | 0 | — (docs/Skill only) |
| `ORCA_APP_VERSIONS` | 0 | — (docs/Skill only) |
| `ORCA_CI_LANGGRAPH_LANE` | 4 | scripts/ci_lane.py:67 |
| `ORCA_CLI_COMMAND` | 65 | scripts/orca_runtime_harness.py:2217 |
| `ORCA_CLI_GUIDE_SNIPPETS` | 0 | — (docs/Skill only) |
| `ORCA_COMMAND_ENV` | 4 | scripts/deterministic_workflow/turn_boundary.py:163 |
| `ORCA_HOOK_` | 2 | scripts/deterministic_workflow/standalone_env.py:12 |
| `ORCA_INTERRUPT_PRIMITIVE_ABSENT` | 7 | scripts/deterministic_workflow/orca_adapter.py:22 |
| `ORCA_ORCHESTRATION_UNAVAILABLE` | 1 | — (docs/Skill only) |
| `ORCA_OS37_E2E` | 39 | — (docs/Skill only) |
| `ORCA_OS37_E2E_CLI` | 1 | — (docs/Skill only) |
| `ORCA_OS37_LIVE_CLI` | 14 | — (docs/Skill only) |
| `ORCA_OS37_R10_EVIDENCE` | 1 | — (docs/Skill only) |
| `ORCA_OS40_` | 1 | scripts/os37_r10_recovery_prompt_e2e.py:364 |
| `ORCA_OS40_CHECKPOINT_DIR` | 10 | scripts/os37_r10_graph_prompt_e2e.py:155 |
| `ORCA_OS40_RUNTIME_STATE_DIR` | 10 | scripts/os37_r10_graph_prompt_e2e.py:154 |
| `ORCA_OS43_COORDINATOR_LIVENESS` | 3 | scripts/orca_runtime_harness.py:7228 |
| `ORCA_PANE_KEY` | 3 | scripts/orca_runtime_harness.py:266 |
| `ORCA_PRIMITIVE_MAP` | 6 | scripts/deterministic_workflow/orca_adapter.py:1738 |
| `ORCA_QUIESCENCE_HOME` | 22 | scripts/deterministic_workflow/turn_boundary.py:1522 |
| `ORCA_QUIESCENCE_RUN_ID` | 22 | scripts/validate_skills.py:3189 |
| `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` | 2 | scripts/deterministic_workflow/turn_boundary.py:1049 |
| `ORCA_RUN_BINDING_CONFLICT` | 7 | scripts/deterministic_workflow/launcher.py:2893 |
| `ORCA_RUN_DECLARATION_UNREADABLE` | 17 | scripts/deterministic_workflow/launcher.py:2896 |
| `ORCA_RUNTIME_ARTIFACT_DIR` | 2 | — (docs/Skill only) |
| `ORCA_RUNTIME_CLOSURE` | 9 | scripts/release_manifest.py:67 |
| `ORCA_RUNTIME_PRIMITIVES` | 39 | scripts/os37_r10_real_agent.py:164 |
| `ORCA_RUNTIME_TEST` | 12 | scripts/ci_lane.py:115 |
| `ORCA_RUNTIME_UNAVAILABLE` | 8 | scripts/deterministic_workflow/launcher.py:2889 |
| `ORCA_SETTLEMENT_BODY` | 0 | — (docs/Skill only) |
| `ORCA_SKILL_DIR` | 4 | scripts/decision_contract.py:135 |
| `ORCA_SKILLS_STANDALONE_SPAWN_TOKEN` | 3 | scripts/deterministic_workflow/standalone_env.py:55 |
| `ORCA_TERMINAL_HANDLE` | 3 | scripts/orca_runtime_harness.py:395 |
| `ORCA_TOKEN` | 1 | — (docs/Skill only) |
| `ORCA_WORKTREE_ID` | 1 | — (docs/Skill only) |
