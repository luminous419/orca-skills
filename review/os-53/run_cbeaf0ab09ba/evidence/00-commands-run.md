# evidence/00-commands-run.md — command ledger (OS-53 ANALYSIS, run_cbeaf0ab09ba, iteration 1)

Every command/probe run for this ANALYSIS, with its purpose. All are READ-ONLY; none mutates a tracked
file, global settings, Orca state, or another run's artifacts. Home paths are written as `/Users/<user>/...`.
Baseline: `main` @ `bd49055acf1555fc79ae563008aee9b9f6ffd3dc`.

## A. Baseline / environment

| # | Command | Purpose | Result |
|---|---|---|---|
| A1 | `git rev-parse HEAD` | confirm baseline | `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` |
| A2 | `git status --porcelain` | confirm tracked tree clean | only `??` run dirs + 5 `*_help.txt`; no tracked change |
| A3 | `orca --version` | runtime identity | `1.4.197` |
| A4 | `claude --version` | host CLI identity | `2.1.260 (Claude Code)` |
| A5 | `codex --version` | host CLI identity | `codex-cli 0.153.2` |
| A6 | `python3 --version` | interpreter | `Python 3.11.8` |
| A7 | `python3 -c "import importlib.metadata as m; m.version('langgraph')"` | pinned engine runtime | `0.2.76` (matches `requirements-langgraph.txt`) |
| A8 | `orca orchestration worker-start --help` | confirm the stated 1.4.197 constraint | `--model`/`--effort` present; help states *"Neither can combine with --terminal"* |
| A9 | `orca agent launch --help` | confirm the stated 1.4.197 constraint | `Unknown command: agent launch` — **unsupported**, as stated |
| A10 | `ls .orca/` | quality-profile presence | only `agent-profiles.example.yaml`, `quality-profile.example.yaml`; **`.orca/quality-profile.yaml` ABSENT** (profile_status: absent confirmed) |

## B. Shipped-engine read-only probes

| # | Command | Purpose | Result |
|---|---|---|---|
| B1 | `python3 orca-worker-reviewer-orchestration/tools/run_workflow.py --help` | the real CLI surface | exit 0; flags listed in ANALYSIS §5. **No `scripts/run_workflow.py` exists** — the only entrypoint is the Skill's `tools/` copy (see C3) |
| B2 | `python3 orca-worker-reviewer-orchestration/tools/run_workflow.py --check-runtime` | runtime gate | exit 0 — `deterministic workflow runtime ready (langgraph 0.2.76)` |
| B3 | `python3 scripts/validate_skills.py` | repository Skill validator (report only, fix nothing) | exit 0 — `Skill validation PASSED (922 checks)` / `Validated both skills, shared templates/reviews, routing, and policy gates.` |

The full test-suite lanes (`python3 -m scripts.ci_lane run --lane present|absent`) were **deliberately NOT run**:
the dispatch forbids them for this ANALYSIS phase (hours, host-load sensitive).

## C. Import-closure computation (A1)

Tool: `evidence/import_closure.py` — stdlib-only (`ast`, `os`, `re`, `json`, `sys`); executes no analysed code.
It walks the AST, follows every import that resolves to a file inside the given roots, and marks an import
`[deferred]` when its statement sits inside a function body (i.e. a lazy import, not a module-load requirement).

| # | Command | Output | Result |
|---|---|---|---|
| C1 | `python3 evidence/import_closure.py orca-worker-reviewer-orchestration/tools/run_workflow.py orca-worker-reviewer-orchestration/tools` | `10-import-closure-installed-skill.json` | **55 modules** |
| C2 | `CLOSURE_EAGER_ONLY=1 python3 evidence/import_closure.py <same>` | `11-import-closure-installed-skill-eager.json` | **14 modules** at module-load time |
| C3 | `python3 evidence/import_closure.py scripts/deterministic_workflow/launcher.py . scripts` | `12-import-closure-repo-launcher.json` | **54 modules** — identical set to C1 minus `run_workflow.py` |
| C4 | per-file `diff scripts/<f>.py orca-worker-reviewer-orchestration/tools/<f>.py` over all 11 shared top-level modules and all 41 `deterministic_workflow/*.py` | — | **zero differences**: the Skill `tools/` tree is a byte-identical mirror of `scripts/`, plus one extra file (`tools/run_workflow.py`) that `scripts/` does not have |

Key derived facts (see `20-orca-cli-strings.md` and ANALYSIS §3):
* every import of `orca_runtime_harness` and of `orca_adapter` in the closure is `[deferred]` (function-level);
* no module in the closure imports a third-party package except `langgraph` (3 modules);
* `scripts/` carries no `__init__.py`, so `from scripts import …` resolves as a PEP-420 namespace package.

## D. Grep inventories (A1)

| # | Command | Output |
|---|---|---|
| D1 | `grep -rnE "['\"]orca['\" ]" scripts/*.py scripts/deterministic_workflow/*.py \| grep -v '^scripts/test_'` | `20-orca-cli-strings.md` — 37 hits |
| D2 | `grep -rnoE "ORCA_[A-Z0-9_]+" scripts/ orca-worker-reviewer-*/ docs/ *.md .github/` | 43 distinct `ORCA_*` names (`21-orca-env-vars.md`) |
| D3 | `grep -rnE "environ(\.get)?[\(\[][\"']ORCA_" scripts/*.py scripts/deterministic_workflow/*.py \| grep -v '^scripts/test_'` | **2 production reads only**: `orca_runtime_harness.py:2217`, `run_logging.py:1531` (both `ORCA_CLI_COMMAND`) |
| D4 | `grep -c standalone orca-worker-reviewer-orchestration/SKILL.md README.md INSTALL.md` | **0 / 0 / 0** |
| D5 | `grep -rn "OS-4[67]\|OS-5[123]" --include='*.md' --include='*.py' .` (excluding `artifacts/`) | **no tracked file mentions OS-46, OS-47, OS-51, OS-52 or OS-53** |
| D6 | `grep -rln "MODEL_SELECTION\|model_selection" scripts/deterministic_workflow/*.py scripts/*.py` | `launcher.py`, `pause_store.py`, `orca_adapter.py`, `contracts.py`, `fake_adapter.py`, `agent_profile.py`, `orca_runtime_harness.py`, `validate_skills.py` — **no `standalone_*` module** |
| D7 | `python3 -c "import decision_gate; 'explicit_user_authority' in decision_gate.CLOSED_LEDGER_RECORD_FIELDS"` | `False` (also `ambiguity`, `explicit_requirement_conflict` → `False`); closed set has 40 members |

## E. Orca lifecycle messages sent by this worker (not analysis probes)

`orca orchestration send --type heartbeat …` — 6 heartbeats during the investigation, plus exactly one
`worker_done` at the end. No `task-create`, `worker-start`, `dispatch`, `run-create`, `run-use`,
`terminal create/close` or `reset` was ever run.

## F. Secret hygiene

No command output in this evidence directory contains a token, a dispatch capability string, an auth
reference value, or an absolute home path. `standalone_env.py` is cited by NAME only, exactly as that module
itself requires. Verified by: `grep -rniE "dcap_|sk-|token=|Bearer |/Users/<user>" artifacts/runs/run_cbeaf0ab09ba/` → no hit outside this sentence.

---

# ITERATION 2 (correction round) — appended, nothing above was rewritten

Dispatch: ANALYSIS iteration 2, correction of the iteration-1 FAIL review
(`artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS.md`). Same baseline `bd49055`, same read-only limits.

## G. Baseline re-verification

| # | Command | Purpose | Result |
|---|---|---|---|
| G1 | `git rev-parse HEAD` | baseline unchanged | `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` |
| G2 | `git status --porcelain \| grep -vE '^\?\? '` | no tracked change, start and end | empty both times |
| G3 | `python3 scripts/validate_skills.py` | read-only validator, re-run | exit 0 — `Skill validation PASSED (922 checks)` |

## H. Finding-driven verification (each citation re-read at HEAD before it was used)

| # | What was read | Purpose | Finding |
|---|---|---|---|
| H1 | `sed -n '719,760p' orca-worker-reviewer-orchestration/SKILL.md` | F-002: the independence rule as the Skill states it | categorical, three answers, pre-delivery pair admission, LOW-risk carve-out at `:758-761` |
| H2 | `sed -n '1195,1320p' scripts/agent_profile.py` | F-002: the rule in code | `effective_identity_admission`; the per-branch line numbers used in §7.3a were taken from here |
| H3 | `grep -rn "validate_effective_identity\|effective_identity_admission\|effective_identity_independent" scripts/*.py scripts/deterministic_workflow/*.py \| grep -v test_` | F-002: where the rule is ENFORCED | only `skill_policy.py:590` and `launcher.py:3018` (inside `orca_run_routing`) — **no standalone invocation site** |
| H4 | `sed -n '1530,1614p' scripts/agent_profile.py` | F-002: Gate A's own behaviour | `is_legacy` early return; capability precondition; required+resolved pair scope |
| H5 | `sed -n '3008,3037p' scripts/deterministic_workflow/launcher.py` | F-002: the two-doors rule | `:3011-3014` *"Every validation the Coordinator's door applies must also land here…"* |
| H6 | `grep -n "declaration_evidence_state" -A 25 scripts/agent_profile.py`, `model_selection_capabilities` | F-002: evidence-state derivation | `""` → `MODEL_EVIDENCE_NONE`; capability IFF `select_and_verify` is callable; `None` ⇒ empty set |
| H7 | `sed -n '15,30p' scripts/deterministic_workflow/artifact_identity.py` | F-004(ii): what the cited lines actually say | the byte-identical **path**; nothing about a profile |
| H8 | `grep -rn "repair_attempt" standalone_runtime.py standalone_adapter.py` | F-004(ii): is a repair profile-bound anywhere? | **no hits** — nothing standalone reads `repair_attempt` |
| H9 | `sed -n '130,165p' scripts/deterministic_workflow/executor.py` | F-004(ii): the correct citation | `:133-139` — *"The SAME role, the SAME phase and the SAME round are re-asked"*, `role, kind = new["pending_role"], new["round_kind"]` |
| H10 | `sed -n '4078,4152p' standalone_runtime.py` (re-read) | F-004(i) | one `profile`; `session_for`/`adopt_session` pass it unconditionally; `:4094` one preflight cache per RUN |
| H11 | `sed -n '575,600p' scripts/skill_policy.py` | F-002: the Coordinator door's Gate A | *"no real placement in this environment can request a model selection and positively observe the resolution"* |

## I. F-001 reclassification sweeps

| # | Command | Output | Finding |
|---|---|---|---|
| I1 | `python3 evidence/env_reads.py` (new, stdlib-only AST sweep resolving module-level `NAME = "ORCA_…"` bindings) | `22-orca-env-reads-v2.md` | **11 reads of 6 names**, not the 2 iteration 1 reported — the iteration-1 regex matched only literal keys |
| I2 | AST scan of production modules for `("orchestration"\|"terminal"\|"skills", "<verb>")` command tuples | §2 of `31-…-v2.md` | **19 verbs across 3 groups**, not the "9" iteration 1 reported; `gate-list`/`task-list`/`worker-list` reached from **inside the engine package** |
| I3 | `grep -nE "['\"]orca['\" ]\|subprocess" turn_boundary.py`; `sed -n '222,250p'` | row 6, 33a | `turn_boundary._default_runner` `subprocess.run([orca, …])`; `ORCA_COMMAND_ENV = "ORCA_CLI_COMMAND"` at `:163` |
| I4 | `sed -n '1515,1545p' scripts/run_logging.py` | row 5 | `_orca_command()` / `_run_orca_json()` — a second independent `subprocess.run([orca, …])` |
| I5 | `sed -n '975,1000p' recovery_runtime.py` + `grep -n "runner"` | row 11 | the Orca read is behind an **injected, optional** `runner` (`:879`, guarded at `:988`) — a correctly split row |
| I6 | trace of `capture_stored_task_spec` / `capture_delivery_evidence` callers | row 12, §15 U4 | reached from `write_final_review_audit_record` (`:3193-3201`), **flag-gated** by `capture`; non-test callers are only `run_logging.main` and `e2e_harness.py:1859` |
| I7 | `grep -n "write_final_review_audit_record" -A 20 run_logging.py` | §15 U4, WP-13 | the signature already carries `reviewer_requested_model` / `reviewer_resolved_model` / `reviewer_model_state` (`:3157-3163`) |

## J. Orca lifecycle messages sent in iteration 2

`orca orchestration send --type heartbeat …` — 4 heartbeats, plus exactly one `worker_done` at the end, all on
the **new** `task_a899ea64b90e` / `ctx_dc7e216b08ff` ids. The iteration-1 ids were not reused. No
`task-create`, `worker-start`, `dispatch`, `run-create`, `run-use`, `terminal create/close` or `reset` was run.

## K. Artifacts written in iteration 2

* `ANALYSIS.md` — updated **in place** (same path, no suffix), with `## Review Feedback Resolution` added
  immediately before `## Validation`.
* `evidence/31-dependency-inventory-v2.md` — **new**, the reclassified inventory.
* `evidence/30-dependency-inventory.md` — a 4-line SUPERSEDED banner prepended; **body unchanged**.
* `evidence/env_reads.py` + `evidence/22-orca-env-reads-v2.md` — **new**, the corrected env-read measurement.
* `evidence/00-commands-run.md` — this section appended; nothing above it rewritten.

## L. Secret hygiene (re-run)

`grep -rniE "dcap_[A-Za-z0-9_-]{8}|sk-[A-Za-z0-9]{8}|ghp_[A-Za-z0-9]{8}|Bearer [A-Za-z0-9]|/Users/<user>name"`
over `ANALYSIS.md` and `evidence/` → no match outside the literal pattern strings in the hygiene paragraphs
themselves. No token, dispatch-capability string, auth material, credential value or credential **reference**
appears. `standalone_env.py` is still cited by NAME only.

---

# ITERATION 3 (correction round 2) — appended, nothing above was rewritten

Dispatch: ANALYSIS iteration 3, correction of `REVIEW_ANALYSIS_iteration2.md` (F-001 residual, F-005 new;
F-002/F-003/F-004 resolved and NOT reopened). Same baseline `bd49055`, same read-only limits.

## M. Baseline re-verification

| # | Command | Purpose | Result |
|---|---|---|---|
| M1 | `git rev-parse HEAD` | baseline unchanged | `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` |
| M2 | `git status --porcelain \| grep -vE '^\?\? '` | no tracked change, start and end | empty both times |
| M3 | `python3 scripts/validate_skills.py` | read-only validator, re-run | exit 0 — `Skill validation PASSED (922 checks)` |

## N. F-001 — the three missed reads, confirmed at HEAD before being counted

| # | Command | Finding |
|---|---|---|
| N1 | `sed -n '1030,1052p' turn_boundary.py` | `STOP_HOOK_RUN_ENV = "ORCA_QUIESCENCE_RUN_ID"` (`:1035`); `STOP_HOOK_CAP_ENV = "ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP"` (`:1049`) |
| N2 | `sed -n '1070,1082p' turn_boundary.py` | `:1077` `(env if env is not None else os.environ).get(STOP_HOOK_CAP_ENV)` — conditional owner, confirmed |
| N3 | `sed -n '1326,1350p' turn_boundary.py` | `:1345` the same shape for `STOP_HOOK_RUN_ENV`, confirmed |
| N4 | `sed -n '7220,7250p' orca_runtime_harness.py` | `LIVENESS_ENV = "ORCA_OS43_COORDINATOR_LIVENESS"` (`:7228`), read at `:7241` as `os.environ.get(self.LIVENESS_ENV, "1")` — class-attribute key, confirmed |
| N5 | `python3 evidence/env_reads_v2.py` | **14 reads / 9 names**; section B lists 1 unresolved key; section C lists 5 unaccounted `environ`/`getenv` lines |
| N6 | `sed -n '115,127p' standalone_profile.py` | B/C-1 disposition: `ALLOWED_CREDENTIAL_NAMES` is closed to 3 non-`ORCA_` names, `ALLOWED_CONFIG_ROOT_NAMES` to `{CODEX_HOME}` |
| N7 | `grep -nE "parent\[\|parent\.get\(" standalone_env.py` | C-2 disposition: only `parent[name]` for `TIER_A_INHERITED` (`:190-191`) and `parent.get("PATH","")` (`:200`) — no `ORCA_*` key |
| N8 | `sed -n '1910,1945p' turn_boundary.py` + `sed -n '1752,1800p'` | C-3 disposition: the `environ` alias at `:1917` is only *passed* to `stop_hook_block_cap` (`:1930`), `stop_hook_run_id` (`:1936`) and `unbound_session_decision` (`:1940`, which forwards to `stop_hook_block_cap`) — the reads it feeds are `:1077`/`:1345`, already counted |
| N9 | `grep -rnE "\b(env\|environ\|parent\|environment)\.(get\|pop\|setdefault)\(\|…\[" scripts/ (prod scope, excluding os.environ)` | no further non-literal-key environment read resolves to an `ORCA_*` name |

**New tool:** `evidence/env_reads_v2.py` — stdlib-only AST sweep; accepts any owner whose subtree contains an
`environ` node, resolves module-level / class-level / function-local `NAME = "<str>"` keys reached as a bare
name or `self.NAME` / `cls.NAME` / `Class.NAME`, accepts `.get` / `.pop` / `.setdefault` / subscript /
`os.getenv`, **reports unresolved keys** instead of dropping them, and **cross-checks itself textually**.
Its six residual blind spots are enumerated in its docstring and in `23-orca-env-reads-v3.md` §3.

## O. F-005 — the pending-pair lifecycle, read before the criterion was rewritten

| # | Command | Finding |
|---|---|---|
| O1 | `sed -n '737,757p' SKILL.md` | the lifecycle block `create/attach BOTH sessions → verify worker → verify reviewer → deliver the first task` (`:743-749`); the fail-closed guarantee is `model_selection_pair_unadmitted` with no `worker-start`/`dispatch`/`terminal send` *at that point* (`:751-753`); `:753-755` refuses a route that cannot hold both sessions |
| O2 | `sed -n '1236,1248p' agent_profile.py` | `ADMISSION_REFUSED` is *"reached before any Run exists **whenever the declaration alone settles it**"* (`:1240-1241`) — the qualifier that scopes the early guarantee; `ADMISSION_PENDING_VERIFICATION` discharges *"on RESOLVED values, BEFORE the first delivery of either role"* (`:1242-1246`) |
| O3 | `sed -n '1530,1614p' agent_profile.py` (re-read) | `validate_effective_identity` is pure and performs no I/O — which is what makes the declaration-settled guarantee achievable |

## P. Orca lifecycle messages sent in iteration 3

4 heartbeats plus exactly one `worker_done`, all on the **new** `task_0c1f2e93d4d5` / `ctx_7712c24f9810` ids.
The iteration-1 and iteration-2 ids were not reused. No `task-create`, `worker-start`, `dispatch`,
`run-create`, `run-use`, `terminal create/close` or `reset` was run. No full test lane; no model turn beyond
this dispatched session; OS-51 and the decision-gate defect untouched.

## Q. Artifacts written in iteration 3

* `ANALYSIS.md` — updated **in place**; `## Review Feedback Resolution` gained an **Iteration 3** subsection
  (the iteration-2 text kept, now under its own "Iteration 2" subheading); §3 header/§3.1/§3.2 and new §3.1a,
  §7.3b, plus MUST-6, WP-4a, WP-13, AC-11, AC-1, D2 and §10's risk bullet retimed/corrected.
* `evidence/env_reads_v2.py`, `evidence/23-orca-env-reads-v3.md` — **new** (the corrected sweep and its result).
* `evidence/32-dependency-inventory-v3.md` — **new**; v2's row table reproduced **verbatim** (programmatically,
  not retyped) plus row 53.
* `evidence/31-dependency-inventory-v2.md` — a 6-line SUPERSEDED banner prepended; **body unchanged**.
* `evidence/00-commands-run.md` — this section appended; nothing above it rewritten.

## R. Secret hygiene (re-run)

`grep -rniE "dcap_[A-Za-z0-9_-]{8}|sk-[A-Za-z0-9]{8}|ghp_[A-Za-z0-9]{8}|Bearer [A-Za-z0-9]|/Users/<user>name"`
over `ANALYSIS.md` and `evidence/` → no match outside the literal pattern strings in the hygiene paragraphs.
No token, dispatch-capability string, auth material, credential value or credential **reference** appears.
`standalone_env.py` is still cited by NAME only, and the credential names quoted in the §2 hand audit of
`23-orca-env-reads-v3.md` are the repository's own closed allow-list constants, not values.

### S. Iteration-3 self-catch (recorded, not smoothed over)

The first draft of `23-orca-env-reads-v3.md` embedded only `sed -n '1,100p'` of the tool's output and
therefore truncated its section C to 5 of 13 lines. Caught before delivery by re-running
`python3 evidence/env_reads_v2.py` and comparing the trailer count (13, not 5). The file now embeds the
**complete** output, §2 dispositions **all 14** flagged items (1 unresolved key + 13 cross-check lines), and
the tool's closing sentence was corrected: it had asserted that every section-C line "is a comment, a
docstring, an import, an environment WRITE, or a non-subscript mention", which was not literally true (four are
alias assignments and three are parameter passes). It now states that the tool classifies none of them and that
the evidence file dispositions each by hand.

Additional lines audited as a result, none of them an `ORCA_*` read:
`turn_boundary.py:2051-2052` (alias → `current_session_id`, which reads `SESSION_ID_ENV` =
`"CLAUDE_CODE_SESSION_ID"`, `:1040,1115-1117`); `review_isolation.py:1017,2197` (parameter annotations);
`review_isolation.py:1045-1046` (`env.get("PATH", os.defpath)`); `review_isolation.py:2209-2211`
(`environ.get("DEVELOPER_DIR", "")`); `turn_boundary.py:1935,1940` (parameter passes, the latter forwarding to
`stop_hook_block_cap(env)` at `:1796`).

---

# ITERATION 4 (correction round 3) — appended, nothing above was rewritten

Dispatch: ANALYSIS iteration 4, correction of `REVIEW_ANALYSIS_iteration3.md` (F-001 residual text
contradiction + ledger omission; F-005 residual stage/timing contradiction + unowned barrier). F-002/F-003/F-004
confirmed NOT REGRESSED by that review and **not touched**; N-001/N-002 retained. Same baseline `bd49055`.

## T. CORRECTION NOTE to the iteration-3 ledger — line N5 (appended, the original line is NOT edited)

The iteration-3 row `N5` (above, line 163) records the tool run as producing *"section C lists **5**
unaccounted `environ`/`getenv` lines"*. **That was the first, truncated observation and it is superseded.**
Both observations, in order:

| when | command | section C result | what was done with it |
|---|---|---|---|
| first run, iteration 3 | `python3 evidence/env_reads_v2.py > /tmp/<scratch>/envv2.md` | the file was then embedded into the evidence with `sed -n '1,100p'`, which **truncated section C to 5 of its 13 lines**; `N5` recorded what was visible at that moment | the truncation was caught **before delivery**, by re-running the tool and comparing its trailer count |
| rerun, iteration 3 | `python3 evidence/env_reads_v2.py > /tmp/<scratch>/envv2_full.md` (full output, 50 lines) | **13** cross-check lines | `23-orca-env-reads-v3.md` was **regenerated** embedding the complete output, and its §2 now dispositions **all 14** flagged items (1 unresolved key + 13 cross-check lines) |
| verification, iteration 4 | `python3 evidence/env_reads_v2.py \| tail -3` | **13** — unchanged | confirms the delivered evidence matches the tool at HEAD |

`N5` is left exactly as written because this ledger records what was observed when it was observed; the
iteration-3 section `S` already narrated the catch, and **this note is the ledger entry the review found
missing**. The delivered figure has always been **14 reads / 9 names, 1 unresolved key, 13 cross-check lines**;
only `N5`'s section-C number was the stale, pre-rerun observation.

## U. Iteration-4 verification and baseline

| # | Command | Purpose | Result |
|---|---|---|---|
| U1 | `git rev-parse HEAD` | baseline unchanged | `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` |
| U2 | `git status --porcelain \| grep -vE '^\?\? '` | no tracked change, start and end | empty both times |
| U3 | `python3 scripts/validate_skills.py` | read-only validator, re-run | exit 0 — `Skill validation PASSED (922 checks)` |
| U4 | `python3 evidence/env_reads_v2.py \| tail -3` | the delivered count still reproduces | 14 reads / 9 names; 13 cross-check lines |
| U5 | `awk 'NR>=1270 && NR<=1315' scripts/agent_profile.py` | F-005: which branch returns which state, with exact lines | `:1276-1277` independent (commands differ); `:1280-1281` refused/`AGENT_MODEL_NOT_SUPPORTED`; `:1283-1286` refused/`WORKER_REVIEWER_MUST_DIFFER`; the `MODEL_EVIDENCE_VERIFIED` branch `:1293-1298` — **verified-distinct → independent at `:1295`**, **verified-equal → refused at `:1297`** (cited in the analysis as `:1291-1298` and `:1293-1297`, matching the review); `:1305-1309` requested-distinct → pending, requested-equal → refused; `:1311-1313` partial/`mismatch`/`stale` → refused. **Confirms the reviewer: `independent` and `refused` are each returned from two different stages.** |
| U6 | `sed -n '737,757p' SKILL.md` (re-read) | F-005: the pending lifecycle and its guarantee | `:743-749` create/attach BOTH sessions → verify worker → verify reviewer → deliver; `:751-753` an unadmitted delivery is refused `model_selection_pair_unadmitted` with no `worker-start`/`dispatch`/`terminal send`; `:753-755` a path that cannot hold both sessions refuses the route |
| U7 | `grep -n "class-1 mechanisms\|9 class-1" ANALYSIS.md` | F-001: find every stale row/mechanism phrasing | 3 sites found; 1 replaced (§3 conclusion), 2 confirmed correct and given explicit `M3/M4/M5` labels |

## V. Orca lifecycle messages sent in iteration 4

3 heartbeats plus exactly one `worker_done`, all on the **new** `task_6f3f0fc6bd17` / `ctx_8b4ee4c166d0` ids.
Earlier iterations' ids were not reused. No `task-create`, `worker-start`, `dispatch`, `run-create`, `run-use`,
`terminal create/close` or `reset` was run. No full test lane; no model turn beyond this dispatched session;
OS-51 and the decision-gate defect untouched.

## W. Artifacts written in iteration 4

* `ANALYSIS.md` — updated **in place**; `## Review Feedback Resolution` gained an **Iteration 4** subsection.
  Changed: §3 stale conclusion, §3.1a prose, §7.3a admission table (a `stage` column), **§7.3b rewritten around
  two evaluation stages**, §8 MUST-6, §12 WP-4a / **new WP-4b** / WP-13 / dependency graph / release cut, §14
  AC-11, §16 D2, §4 matrix row, §1 and §10 restatements, §11 ordering.
* `evidence/00-commands-run.md` — this section appended, including the §T correction note for `N5`.
* **No other evidence file was modified.** `23-orca-env-reads-v3.md`, `32-dependency-inventory-v3.md`,
  `env_reads_v2.py` and every superseded file are unchanged from iteration 3 — the review verified them and
  neither Required Action asked for a re-tool or a re-measurement.

## X. Secret hygiene (re-run)

`grep -rniE "dcap_[A-Za-z0-9_-]{8}|sk-[A-Za-z0-9]{8}|ghp_[A-Za-z0-9]{8}|Bearer [A-Za-z0-9]|/Users/<user>name"`
over `ANALYSIS.md` and `evidence/` → no match outside the literal pattern strings in the hygiene paragraphs.
No token, dispatch-capability string, auth material, credential value or credential reference appears.

---

# ITERATION 5 (correction round 4, FINAL BUDGET) — appended, nothing above was rewritten

Dispatch: ANALYSIS iteration 5, correction of `REVIEW_ANALYSIS_iteration4.md`. That review records **F-001
RESOLVED**, F-002/F-003/F-004 **NOT REGRESSED**, N-001/N-002 retained, and *"no new finding ID is needed"* —
**one** point remained, F-005: the pre-OS-52 D2 option (b) path contradicts Gate A's capability precondition.
Same baseline `bd49055`.

## Y. F-005 — the capability precondition, verified at HEAD before anything was rewritten

| # | Command | Purpose | Result |
|---|---|---|---|
| Y1 | `awk 'NR>=1530 && NR<=1609' scripts/agent_profile.py` | the order of checks inside `validate_effective_identity` | **confirmed:** `:1553-1564` raises `AGENT_MODEL_NOT_SUPPORTED` for ANY required declared model when `MODEL_SELECTION_VERIFIED_CAPABILITY` is absent; `effective_identity_admission` is only called at `:1579` (block `:1566-1602`). The docstring `:1541-1548` states the default is EMPTY and that *"both real production doors … pass nothing"* |
| Y2 | `grep -rn "def select_and_verify" scripts/ --include="*.py"` | F-005 option (ii): is there an honest pre-OS-52 driver? | **23 definitions, 22 of them in `test_*` modules; the only non-test one is `fake_adapter.py:282`.** `agent_profile.py` and `orca_runtime_harness.py` only *consume* it. **No production driver implements it → option (ii) is unavailable → option (i) is the only honest resolution** |
| Y3 | `grep -rln "select_and_verify" scripts/ --include="*.py" \| grep -v test_` | the same, as a file list | `agent_profile.py`, `orca_runtime_harness.py`, `deterministic_workflow/fake_adapter.py` — consumers plus the fake |
| Y4 | `awk 'NR>=3006 && NR<=3035' launcher.py` | does the launcher bypass the check? | **no** — `:3018-3021` calls `validate_effective_identity(routing, model_capabilities=model_selection_capabilities(model_driver))`; the comment `:3011-3016` states *"the default `model_driver=None` offers an EMPTY set and a declared model is refused with AGENT_MODEL_NOT_SUPPORTED before the Run exists"* |
| Y5 | `awk 'NR>=323 && NR<=360' scripts/test_os49_effective_identity.py` | the locked behaviour, both directions | `:350-360` `test_a_declared_model_without_a_capability_is_refused` calls `validate_effective_identity(routing(document,"p"))` with the **default** capability set and asserts `REASON_MODEL_NOT_SUPPORTED`; `:323-333` reaches `pending` **only** by passing `model_capabilities=CAPABLE` |
| Y6 | `awk 'NR>=693 && NR<=720' SKILL.md` | the Skill's own statement | `:712-717` — *"이 release에서 실제 runtime 경로에는 그런 capability가 없으므로, model을 선언한 profile은 `AGENT_MODEL_NOT_SUPPORTED`로 막힌다. 이는 누락이 아니라 설계된 fail-closed 동작이다"* |
| Y7 | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.test_os49_effective_identity -v` | run the targeted Gate-A tests read-only (permitted by this dispatch) | **OK — 31 tests**, including both `test_a_declared_model_without_a_capability_is_refused` and `test_two_distinct_declared_models_pass_gate_a_as_PENDING_not_admitted` |
| Y8 | `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.test_os49_launcher_parity -v` | the launcher-door parity tests, read-only | **OK — 14 tests** |
| Y9 | `awk 'NR>=2223 && NR<=2237' scripts/orca_runtime_harness.py` | the review's minor note on the M2 range | **confirmed:** `_exec_orca` is `:2223-2235`, its docstring ends at `:2227`, and `subprocess.run` is at **`:2229-2231`** |
| Y10 | `git rev-parse HEAD`; `git status --porcelain \| grep -vE '^\?\? '` | baseline and tracked tree | `bd49055…`; empty at start and end |
| Y11 | `python3 scripts/validate_skills.py` | read-only validator, re-run | exit 0 — `Skill validation PASSED (922 checks)` |

**No test was modified, added or skipped.** Y7 and Y8 ran two existing modules read-only, which this dispatch
explicitly permits; no full lane was run.

## Z. ERRATA — the M2 source range (review's non-blocking note)

`evidence/32-dependency-inventory-v3.md` quotes M2's source as `orca_runtime_harness.py:2216-2226`. That range
ends inside `_exec_orca`'s docstring; the `subprocess.run([orca, …])` call is at **`:2229-2231`** (the method
spans `:2223-2235`). **The mechanism claim is unaffected** — M2 *is* a `subprocess.run` of the `orca` binary.
Per the dispatch, `32-dependency-inventory-v3.md` is **left byte-identical** and this is the errata note; the
range quoted in `ANALYSIS.md` §3.1a was corrected to `:2229-2231` (method `:2223-2235`).

## AA. Orca lifecycle messages sent in iteration 5

3 heartbeats plus exactly one `worker_done`, all on the **new** `task_b5f13248900e` / `ctx_72bc436ef183` ids.
Earlier iterations' ids were not reused. No `task-create`, `worker-start`, `dispatch`, `run-create`, `run-use`,
`terminal create/close` or `reset` was run. No model turn beyond this dispatched session; OS-51 and the
decision-gate defect untouched.

## AB. Artifacts written in iteration 5

* `ANALYSIS.md` — updated **in place**; `## Review Feedback Resolution` gained an **Iteration 5** subsection.
  Changed: §1's stage restatement, §3.1a's M2 range, §7.3a's table preamble, **§7.3b** (capability precondition
  added as stage 1's first check; `pending` marked capability-gated; stage-2 reachability; the WP-4b claim
  corrected), §8 MUST-6, §10's risk bullet, §11's ordering paragraph, §12 WP-4a / WP-4b / WP-13 / release cut /
  barrier rationale, §14 AC-11 (now 1a + 1b), §16 **D2 (option (b) withdrawn)**.
* `evidence/00-commands-run.md` — this section appended.
* **No other evidence file was modified**; `32-dependency-inventory-v3.md` in particular is byte-identical, per
  the dispatch's instruction, with its range discrepancy recorded in §Z above.

## AC. Secret hygiene (re-run)

`grep -rniE "dcap_[A-Za-z0-9_-]{8}|sk-[A-Za-z0-9]{8}|ghp_[A-Za-z0-9]{8}|Bearer [A-Za-z0-9]|/Users/<user>name"`
over `ANALYSIS.md` and `evidence/` → no match outside the literal pattern strings in the hygiene paragraphs.
No token, dispatch-capability string, auth material, credential value or credential reference appears.
