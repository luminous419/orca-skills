# Evidence: Orca CLI command strings in the engine closure (HEAD bd49055)

## grep -nE "(\"|')orca( |\")" over scripts/ and the Skill tools mirror
```
scripts/orca_runtime_harness.py:343:    "orca orchestration run-create --objective <text> --json",
scripts/orca_runtime_harness.py:346:    "orca orchestration task-create --spec <text> [--deps <json_array>]",
scripts/orca_runtime_harness.py:347:    "orca orchestration task-list [--status <status>] [--ready]",
scripts/orca_runtime_harness.py:348:    "orca orchestration dispatch --task <task_id> --to <handle>",
scripts/orca_runtime_harness.py:349:    "orca orchestration dispatch-show --task <task_id>",
scripts/orca_runtime_harness.py:350:    "orca orchestration worker-start --task <task_id>",
scripts/orca_runtime_harness.py:352:    "orca orchestration worker-show --dispatch <dispatch_id> --json",
scripts/orca_runtime_harness.py:353:    "orca orchestration check --wait --types worker_done,escalation,question",
scripts/orca_runtime_harness.py:354:    "orca orchestration worker-release --dispatch <dispatch_id> --json",
scripts/orca_runtime_harness.py:355:    "orca orchestration worker-retain --dispatch <dispatch_id> --json",
scripts/orca_runtime_harness.py:360:    "orca terminal create",
scripts/orca_runtime_harness.py:361:    "orca terminal send",
scripts/orca_runtime_harness.py:2218:        executable = configured or shutil.which("orca")
scripts/orca_runtime_harness.py:3235:                "orchestration": "orca skills get orchestration",
scripts/orca_runtime_harness.py:3236:                "orca-cli": "orca skills get orca-cli",
scripts/run_logging.py:1097:    "orca orchestration task-list --run <run_id> --json"
scripts/run_logging.py:1100:    "orca orchestration dispatch-show --task <task_id> --json"
scripts/run_logging.py:1531:    return os.environ.get("ORCA_CLI_COMMAND", "orca")
scripts/review_isolation.py:3175:    orca: str = "orca",
scripts/review_isolation.py:3408:    orca: str = "orca",
scripts/os37_r10_real_agent.py:121:                    if entry and not os.path.exists(os.path.join(entry, "orca"))]
scripts/os37_r10_real_agent.py:138:    resolved = shutil.which("orca", path=env.get("PATH", ""))
scripts/deterministic_workflow/watchdog_observation.py:93:    "F5": ("checkpoint", "orca"),
scripts/deterministic_workflow/watchdog_observation.py:94:    "F6": ("orca",),
scripts/deterministic_workflow/watchdog_observation.py:95:    "F7": ("orca",),
scripts/deterministic_workflow/watchdog_observation.py:268:        "durable_wait": wait.support, "orca": orca.support,
scripts/deterministic_workflow/turn_boundary.py:229:    return os.environ.get(ORCA_COMMAND_ENV) or shutil.which("orca") or "orca"
scripts/deterministic_workflow/turn_boundary.py:1471:    "orca turn-end boundary: this turn end was NOT gated. The boundary wanted to refuse "
scripts/deterministic_workflow/turn_boundary.py:1547:    "orca turn-end boundary: run_workflow.py was not found under "
scripts/deterministic_workflow/turn_boundary.py:1590:    "orca turn-end boundary: run_workflow.py is still not found under "
scripts/deterministic_workflow/turn_boundary.py:1606:    "orca turn-end boundary: this turn end was NOT gated. run_workflow.py was not found "
scripts/deterministic_workflow/turn_boundary.py:1746:    "orca turn-end boundary: this session is still bound to no Orca Run. The hook has "
scripts/deterministic_workflow/launcher.py:2835:ORCA_ADAPTER = "orca"
scripts/deterministic_workflow/standalone_env.py:117:        candidate = Path(entry) / "orca"
scripts/deterministic_workflow/standalone_env.py:254:    found = shutil.which("orca", path=env.get("PATH", ""))
scripts/deterministic_workflow/standalone_env.py:257:            f"the child PATH still resolves 'orca' at {found!r}; the standalone runtime "
scripts/deterministic_workflow/standalone_env.py:276:            "orca_on_path": shutil.which("orca", path=env.get("PATH", "")) is not None}
```
