# evidence/00-commands-run.md — run_90b683d9214e, ANALYSIS iteration 1 (focused revision)

Every command this Worker ran, in order, with its purpose and result. All read-only.
Repository root is written `<REPO>` throughout; no real home path appears in this file.
Baseline for every citation: `main` @ `bd49055acf1555fc79ae563008aee9b9f6ffd3dc`.

## A. Baseline and scope

| # | command | purpose | result |
|---|---|---|---|
| A1 | `git rev-parse --show-toplevel` | resolve `<REPO>` | the repository checkout this terminal started in |
| A2 | `git rev-parse HEAD origin/main` | baseline + drift | both `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` — **no drift from the stated baseline** |
| A3 | `git status --porcelain` | tracked-tree state | no tracked change; untracked `artifacts/runs/*` and five `*_help.txt` only |
| A4 | `find artifacts/runs/run_90b683d9214e -type f`, `find artifacts/runs/run_cbeaf0ab09ba -type f` | inventory this run's inputs and the prior run | prior run: 4 top-level reports, 5 phase reviews, 11 task specs, 12 ledger records, 56 coordinator_audit records, 1 final_review_audit record, 16 evidence files, 1 withdrawn coordinator record |

## B. Digests of the inputs actually relied on (read-only; `shasum -a 256`)

| file | sha256 |
|---|---|
| `artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md` | `f436907fe9acd1db7c47ddba45a5fc4a52ab600a7a1780d3429b773ef7860404` |
| `artifacts/runs/run_cbeaf0ab09ba/ORIGINAL_REQUEST.md` | `3b6167153bcc04e1686fb3dc89ff28b0343eb9c50ec6a3fdc447c7d680e93b84` |
| `artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md` | `b62f31f20066e0e53dee7116e83003188c356d0c960b730e60f24f59bb1094b8` |
| `artifacts/runs/run_cbeaf0ab09ba/FINAL_REVIEW.md` | `fb53ae82c6603886b176ddcd0346f48fe94f208ffd94dabb04401f82f78fa45e` |
| `artifacts/runs/run_cbeaf0ab09ba/FINAL_RESULT.md` | `415642c87a2e93e16524a0b0ef734d326285cbf0e3e96f35bda25fad9932716a` |
| `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS.md` | `efcdfc7f3fa617e309e335f407181add9b5cd384505cd1f23a07b77ef6871de9` |
| `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration2.md` | `9398643a31036a4fff991366c749e0227ed5f8958136a947eaf0402310a7e445` |
| `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration3.md` | `11dfb18780a03d5ef3152b393ddffb620e026caa0e4386df792833e5a84ff5be` |
| `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration4.md` | `e733f915fee5b490e85862251c3048a349a2cf83b6c79e594d1e29bfe61340d5` |
| `artifacts/runs/run_cbeaf0ab09ba/REVIEW_ANALYSIS_iteration5.md` | `663318ab6c2e99bc44f2ec8b7dbdac165a9f23813198d3722bb748cf0a4bd21a` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/00-commands-run.md` | `dc312cb61d171842a21fa5ddb6be81fc792ade0d5c46aa4d758c84ccf80f292d` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/23-orca-env-reads-v3.md` | `8e628f183eb99e46bd7aba8a36b56895c32ccbb777a5857d25a715370c1cc0f0` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/32-dependency-inventory-v3.md` | `f22d7c05abb1d5d5e66fed2463e0665141a631b1360abc5130e8184ee274f033` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/10-import-closure-installed-skill.json` | `58bc4140baefcb5b0017945c6dec08962303d37bdb4ee98b0f6caeb38c88cd18` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/import_closure.py` | `ef71db9081abc78b23fea73a90cc5095215d0b7b62a44105815ccc55c6638f17` |
| `artifacts/runs/run_cbeaf0ab09ba/evidence/env_reads_v2.py` | `c0f22632ae1efeb727c5f8ef6865954aa6d30219c76753080932e6b175cee471` |

The ORIGINAL_REQUEST digest **equals** the Coordinator's pre-recorded value in
`evidence/coordinator/request-artifact-digest.txt`. All 390 lines, §1–§8, were read.

**Not re-measured in this run** (deliberately): the prior run's own `before`/`after` immutability
baseline is `evidence/coordinator/prev-run-run_cbeaf0ab09ba-sha256-before.txt`, written by the
Coordinator, not by this Worker. This Worker computed its own digests of the 16 files above and
compared nothing against an earlier snapshot of its own — see `PROVENANCE_VALIDATION.md` §5 for
what that does and does not establish.

## C. R1 / R2 evidence review (independent, read-only)

| # | command | purpose | result |
|---|---|---|---|
| C1 | `cat .../evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json` | the withdrawn record's actual key set | 22 keys; **`verifies` absent**; `recorded_at` `2026-12-17T15:28:43Z`; `sequence` 1 |
| C2 | `cat .../decision_ledger/000001/record.json` | the republished record | 23 keys; `verifies: null` present; `recorded_at` `2026-12-17T15:31:21.579992+00:00`; `sequence` 1; **`grounds` byte-identical to C1** |
| C3 | `cat .../decision_ledger/000000/record.json` | run-entry declaration | `source: coordinator:run_entry`, `boundary: B1`, `verifies: null` present |
| C4 | `sed -n '1,20p' .../ORCHESTRATOR_LOG.md` | the Coordinator's own disclosure | row 3 `coordinator_decision`: states the omission was of a field "the harness stamps it; I did not", and that the directory was moved to `evidence/coordinator/` and sequence 1 republished |
| C5 | `grep -c "/Users/<user>" .../run_cbeaf0ab09ba/TASK_*.md` | R2 scope | **11 files, 1 occurrence each** — R2's count confirmed exactly |
| C6 | `grep -c "/Users/<user>" .../run_90b683d9214e/TASK_*.md` | whether R2's required action was applied | **2 files, 0 occurrences** — this run's Worker and Reviewer specs are clean |

## D. Source verification at HEAD `bd49055` (read-only reads; no file modified)

| # | what was read | conclusion recorded in |
|---|---|---|
| D1 | `scripts/run_logging.py:2211-2227` (module contract), `:2262-2297` (`read_decision_ledger`), `:2299-2338` (`append_decision_ledger_record`), `:2353-2430` (`open_decision_ledger`), `:16-28` (zero-imports-from-`scripts/` docstring) | ANALYSIS §8.4, DEPENDENCY_MATRIX BUG-E |
| D2 | `scripts/decision_gate.py:142-193` (the 13 + 6 + 21 field groups), `:396-420` (`validate_record`), `:643-716` (`validate_ledger_record`), `:932-1000` (`admit_head` A1→A2→A4) | ANALYSIS §8.4, BUG-A, BUG-E |
| D3 | `scripts/agent_profile.py:1222-1313` (`effective_identity_admission`), `:1340-1343` (`declaration_evidence_state`), `:1345-1369` (`model_selection_capabilities`), `:1530-1609` (`validate_effective_identity`), `:1422-1450` (`driver_type_id`), `:185,197` (reason/capability tokens) | ANALYSIS §7, §8.3 |
| D4 | `scripts/agent_profile.py:94-95` (`DOCUMENT_KEYS`, `PROFILE_KEYS`), `:757-796` (`discover_agent_profiles`), `:799-830` (`select_agent_profile`), `.orca/agent-profiles.example.yaml:22-31` | ANALYSIS §6.4 (ER-007) |
| D5 | `scripts/deterministic_workflow/launcher.py:2944-3035` (`orca_run_routing`, incl. the new `driver_type_id` call), `:449`, `:505`, `:918-968` (authority-upgrade NDJSON torn-tail quarantine) | ANALYSIS §5, §6.2, §8.5 |
| D6 | `scripts/orca_runtime_harness.py:1008-1200` (the OS-14 launch lease, its three refusal names, revocation, "never authority"), `:1256-1300` (round-scoped target disposal), `:3704` (`routing_binding`) | ANALYSIS §5.5 (ER-002) |
| D7 | `scripts/run_logging.py:1103` (`CAPTURE_DISABLED_ERROR`), `:1519-1617` (capture sources), `:1619-1637` (`_capture_repository_state`), `:2982-3010`, `:3145-3205`, `:3244`, `:3889`, `:4040` | ANALYSIS §6.5 (ER-004) |
| D8 | `scripts/deterministic_workflow/standalone_identity.py:213-245` (`make_record`), `:302-312` (`identity_complete`), `:360-435` (ownership verdicts) | DEPENDENCY_MATRIX OS-47 47-1, 47-5 |
| D9 | `scripts/deterministic_workflow/standalone_lifecycle.py:52-67`, `:211-222` (readiness verdicts incl. `deadline_expired`, `unprovable`) | DEPENDENCY_MATRIX OS-47 47-3, 47-4 |
| D10 | `scripts/deterministic_workflow/standalone_preflight.py:61-62`, `:153-230` (`_reap`), `:331-370` (auth probe), `:411-430` (`required_flags`) | DEPENDENCY_MATRIX OS-47 47-6, 47-7 |
| D11 | `scripts/deterministic_workflow/standalone_runtime.py:250-270`, `:1350`, `:1468-1510`, `:1824`, `:2059-2061` | DEPENDENCY_MATRIX OS-47 47-9 |
| D12 | `scripts/deterministic_workflow/standalone_drivers.py:345-365` (`message.model` selector), `standalone_profile.py:40,592-593` (`DRIVER_KINDS`) | ANALYSIS §7.4 (ER-003) |
| D13 | `scripts/release_manifest.py:11-15` (`SKILL_NAMES`), `:150-160` (symlink refusal at `:158-159`), `scripts/validate_skills.py:35-39` (`SKILL_DIRS`) | ANALYSIS §9 (ER-006) |
| D14 | `.github/workflows/ci.yml:27-136` — two lanes × `python-version: ["3.11","3.12","3.13"]` | ANALYSIS §8.6, **six jobs confirmed** |
| D15 | `orca-worker-reviewer-orchestration/SKILL.md:45-58,70-78` (Orca mandate + `ORCA_ORCHESTRATION_UNAVAILABLE`), `:116-124,136-142` (parameters + defaults), `:712-717`, `:739-756` (pair lifecycle) | ANALYSIS §2, §7.3 |
| D16 | `grep -c standalone` over `SKILL.md`, `README.md`, `INSTALL.md` → **0, 0, 0** | ANALYSIS §2.5, REVALIDATED |
| D17 | `grep -rln 'OS-46\|OS-47'` over tracked `*.md`/`*.py`/`*.yml` excluding `artifacts/` → **zero tracked hits** | ANALYSIS §15 U1, REVALIDATED |

## E. Commands deliberately NOT run

No git write verb; no `gh`; no Jira write; no install/upgrade; no `orca orchestration`
task-create / worker-start / dispatch / run-create / terminal verb; no model turn
(`claude -p`, `codex exec`, API) beyond this dispatched session; no full CI lane; no OS-51
rerun or reproduction; no model probe; no fix of any defect; nothing written under
`artifacts/runs/run_cbeaf0ab09ba/` or any other run; nothing written to `~/.claude`, `~/.orca`
or any global settings/auth/permission file.

**Targeted unit modules and validators were NOT re-run in this iteration.** The dispatch permits
them read-only; this revision rested on direct source reads at HEAD instead, and the prior run's
re-runs (`validate_skills.py` 922 checks; `test_os49_effective_identity` 31 tests;
`test_os49_launcher_parity` 14 tests — `run_cbeaf0ab09ba/FINAL_REVIEW.md` Test Review) are cited
as **historical evidence at the same baseline**, not as a measurement of this run. Any conclusion
that depends on a fresh execution is labelled UNVERIFIED in `ANALYSIS_DELTA.md`.

## F. Hygiene of this run's own artifacts

`grep -rn` over everything this Worker wrote under `artifacts/runs/run_90b683d9214e/` for
a real home path, a `dcap_` capability string, and credential-shaped tokens. Result recorded in
`ANALYSIS.md ## Validation`.

---

# ITERATION 2 (correction round) — every command, in order

Resolving `REVIEW_ANALYSIS.md` (sha256 `bd1695dde48e61904905d201946534e11f538ebb949877655a1bcb74090af13d`,
RESULT: FAIL) findings F-001..F-004. All read-only. Repository root written `<REPO>`; no real home path.
Baseline re-verified unchanged: `HEAD == origin/main == bd49055acf1555fc79ae563008aee9b9f6ffd3dc`,
`git status --porcelain` with zero tracked changes at the start **and** at the end.

## I2-A. Baseline, scope and the review

| # | command | purpose | result |
|---|---|---|---|
| I2-A1 | `git rev-parse HEAD origin/main`; `git status --porcelain \| grep -v '^??' \| wc -l` | baseline + drift | both `bd49055…`; **0** tracked changes |
| I2-A2 | `wc -l`, `shasum -a 256` on `REVIEW_ANALYSIS.md` | review identity | 112 lines; `bd1695dd…0af13d` |
| I2-A3 | read `REVIEW_ANALYSIS.md` in full | the authority this round resolves | F-001..F-004 blocking; no non-blocking findings |

## I2-B. F-001 — OS-47 47-4, the deadline boundary

| # | command / read | purpose | result |
|---|---|---|---|
| I2-B1 | `sed -n '1050,1090p' scripts/deterministic_workflow/standalone_lifecycle.py` | the decisive branch | `:1069` reads `if verdict["verdict"] != "ready" and deadline_expired:` — a `ready` verdict is returned unchanged |
| I2-B2 | `sed -n '3425,3460p' .../standalone_runtime.py` | the caller | `await_ready` `:3435-3451`; loop tests the clock only beside a non-ready verdict; `{'state':'READY'}` returned at `:3451` |
| I2-B3 | `sed -n '180,200p' scripts/test_os37_lifecycle.py` | existing coverage | `test_unknown_frame_times_out_rather_than_advancing` — an **unknown signal** expiring; no ready-at-deadline case |
| I2-B4 | `sed -n '1013,1045p'`, `grep -n 'def decide_readiness' -A 20`, `sed -n '350,408p'` on `standalone_lifecycle.py` | the enclosing function, the decision and the three quorum legs | `may_send_prompt:1013-1077`; `decide_readiness:408`; `r_a/r_b/r_c_satisfied:361-406` |
| I2-B5 | `sed -n '1,60p' scripts/test_os37_lifecycle.py` | the production-equivalent fixtures | `MINTED`, `DECLARED`, `LIVE`, `bound()`, `evidence()`, `verdict()` at `:24-47` |
| **I2-B6** | **`python3 <REPO>/artifacts/runs/run_90b683d9214e/evidence/10-47-4-deadline-probe.py`** | **the missing deterministic deadline-boundary probe** | **case 2: a valid ready quorum (R-A/R-B/R-C each `true`) with `deadline_expired=True` returns `{'verdict': 'ready'}`**; case 1 control `ready`; case 3 negative control `unprovable`/`deadline_expired`; AST: `loop_test = verdict['verdict'] != 'ready' and self._clock() < deadline`, returns `:3450` TIMED_OUT / `:3451` READY, sole post-loop guard `verdict['verdict'] != 'ready'`. Output: `10-47-4-deadline-probe.out.json` |

## I2-C. F-002 — the prompt-composition binding

| # | command / read | purpose | result |
|---|---|---|---|
| I2-C1 | `sed -n '1552,1600p'`, `'1605,1645p'`, `'1652,1690p'`, `'1688,1706p'` on `launcher.py` | record, payload, digest, archive, load+verify, reconstruct | `prompt_composition_record:1552-1577` stores `objective`, `requested_phases`, `risk`, resolved absolute `project_root`, the **complete `role_instructions` mapping**; `:1580-1582` canonical payload; `:1585-1592` digest over it; `:1607-1635` write-once archive, existing archive revalidated through the production loader; `:1660-1684` digest-verified load with `STANDALONE_PROMPT_COMPOSITION_MISSING`; `:1688-1702` reconstruct from the same values |
| I2-C2 | `sed -n '2208,2250p' launcher.py` | what the composer re-reads | `resolve_quality_profile(root)` at `:2221-2223` on every build; `INVALID_QUALITY_PROFILE` refusal at `:2224-2229`; `dispatch_context` per render at `:2238-2245` |
| **I2-C3** | **`python3 .../evidence/11-composition-record-probe.py`** | **(a)/(b)/(c) separation on the production functions** | **(a) BOUND**: role text inside the digested payload; digest changes on role-text / risk / phases change; archive round-trip preserves the role text; **tampered archive refused by name**. **(b)**: no `quality`/`policy`/`contract`/`skill` field among the record's seven keys; `SKILL_MD_PATH` / `REVIEWER_VERDICT_CONTRACT` assigned at `orca_runtime_harness.py:169-170` (import time). **(c)**: every `dispatch_context` block recomputed. Output: `11-composition-record-probe.out.json` (writes only inside a `TemporaryDirectory`) |

## I2-D. F-003 — OS-47 47-2 and 47-8 identity and call paths

| # | command / read | purpose | result |
|---|---|---|---|
| I2-D1 | `sed -n '1704,1760p' launcher.py`; `grep -n 'migration_log\|read_standalone_migration' launcher.py` | **47-2 artifact identity** | `standalone_migration_log_path:1704-1710` → **`profile_migrations.ndjson`**; `read_standalone_migrations:1713-1741` **RAISES** `STANDALONE_MIGRATION_REFUSED` on any unparsable entry; callers `:1746`, `:1787`, `:1835`, `:1911`, `:1936` |
| I2-D2 | `grep -n 'def protocol_lines' -A 30 standalone_capture.py` | torn-tail handling | `:1741-1744` pops only an **empty** final piece, so a crash-torn fragment survives as a line |
| I2-D3 | `grep -n '^def ' launcher.py \| awk '$1<=954'`; `sed -n '918,935p'` | the sibling reader | the quarantine lives in **`read_authority_upgrade_records` (`:921-968`)**, whose docstring records that the unfixed reader *"parsed every fragment and RAISED on the torn tail"* — round-10 item 3 fixed it there |
| **I2-D4** | **`python3 .../evidence/13-47-2-migration-ndjson-probe.py`** | **47-2 behaviour** | torn tail → **raised**, `STANDALONE_MIGRATION_REFUSED`, **0 records** (valid prefix discarded); mid-file corruption → raised with the **same code** ⇒ indistinguishable; the sibling reader quarantines and raises only on a complete entry. Output: `13-47-2-migration-ndjson-probe.out.json` |
| I2-D5 | `grep -rn 'preview' deterministic_workflow/*.py`; `grep -rn 'preview_events\|screen_preview\|known_ready_preview'` | **47-8 surface identity** | tier declared `standalone_lifecycle.py:80-82`, shape `:250`; producer `standalone_drivers.py:733-740`; consumers `:1037-1052` and `may_stop:1080-1101` |
| I2-D6 | `sed -n '715,760p' standalone_drivers.py` | where the partial prefix comes from | `text[-2000:]` / `raw[-2000:]` with `start_offset` — truncation at an arbitrary position |
| I2-D7 | `grep -rn 'readiness_evidence('`, `grep -rn 'SURFACE_FUNCTIONS'`, `grep -rn 'known_ready_preview\|may_stop('` (non-test) | **47-8 reachability** | producer reached in production via `standalone_runtime.py:3400`; **`may_stop` has no production caller** — `SURFACE_FUNCTIONS` (`:1105`) is referenced only by `test_os37_lifecycle.py:257,258,296` |
| I2-D8 | `grep -rn 'def classify_refusals_in_capture' -A 32` | the third sub-path | `:915-923` → `refusal_evidence`, a **pattern scan over bytes**, not a structured-record parse; the partial-prefix classification question is **not answered** — recorded as **U16** |

## I2-E. F-004 — the R1 publication paths

| # | command / read | purpose | result |
|---|---|---|---|
| I2-E1 | `sed -n '7800,7870p' orca_runtime_harness.py` | **the production caller** | `_judge_settlement` calls `decision_gate.parse_gate_result` (`:7816`) then `decision_contract.mechanics_identity_defects` (`:7845-7851`), **before** the append |
| I2-E2 | `sed -n '7920,7975p' orca_runtime_harness.py` | stamping and append | twelve harness-owned fields at `:7921-7946` — **including `"verifies": record.get("verifies")` at `:7931`** — four `setdefault`s at `:7947-7950`, append at `:7951`; **no second `validate_ledger_record`** |
| I2-E3 | `sed -n '756,795p'`, `'594,612p'` on `decision_gate.py` | what prevalidation enforces | `parse_gate_result` reconciles line vs fence then calls `validate_gate_record` (`:789`) → `_closed_field_defect` + `validate_record` (`:594-610`) |
| I2-E4 | `grep -n 'def mechanics_identity_defects' -A 45`, `'_mechanics_form_defects' -A 30`, `sed -n '605,680p'` on `decision_contract.py` | the mechanics half | checks `ledger_schema_version`, `boundary`, `source`, `role` — absence **and** out-of-domain — but **not `verifies`** (`grep -c 'verifies'` = **1**, at `:770`, unrelated) |
| **I2-E5** | **`grep -rn 'append_decision_ledger_record' scripts/ orca-worker-reviewer-orchestration/tools/`** | **enumerate every publisher** | non-test production callers: `run_logging.py:2418` (B1 run-entry), **`orca_runtime_harness.py:7951` (B2/B3, prevalidating)**, `e2e_harness.py:1052` (evidence harness). **A non-manual B2 publisher EXISTS ⇒ U15 closed** |
| I2-E6 | `grep -oE 'add_parser\(\s*"[a-z-]+"' run_logging.py`; `grep -cE 'add_parser\(\s*"decision'`; parser list at `:3813-3975` | **the real gap** | nine subcommands; **`decision` count = 0** — no decision-ledger publication verb |
| I2-E7 | `grep -n 'decision_ledger\|run_logging.py' SKILL.md`; `sed -n '3120,3135p'` | how a CLI-driven Coordinator is told to record | `:3127-3128` names `coordinator-audit-write` / `coordinator-audit-read` for the coordinator audit; **no ledger equivalent** |
| I2-E8 | `cat artifacts/runs/run_90b683d9214e/coordinator/publish_gate_record.py` | **this run's** path | `parse_gate_result` → `validate_gate_record` → harness-equivalent stamping → **`validate_ledger_record` on the fully stamped record** → append → `admit_head`; exit 2 = refused before publication, exit 3 = published then `admit_head` refused, reported without mutation. **Run-scoped, untracked, not production code** |
| I2-E9 | re-read the prior run's withdrawn record, `decision_ledger/000001` and `ORCHESTRATOR_LOG.md:5` | the misconduct facts | unchanged from iteration 1: 22 keys without `verifies` vs 23 keys with `verifies: null`, same `sequence` 1, byte-identical `grounds`, move and reuse disclosed |

## I2-F. Re-verification required by the correction rules

| # | command | purpose | result |
|---|---|---|---|
| I2-F1 | recompute SHA-256 for every entry in `evidence/coordinator/prev-run-run_cbeaf0ab09ba-sha256-before.txt` | prior-run immutability | **`snapshot_entries=112`, `current_files=112`, `mismatches=0`, `missing=0`** — recorded in `evidence/14-prior-run-immutability-iter2.json`. (First attempt reported 3 missing; the cause was this Worker's own `lstrip("./")` stripping the leading dot of the three dotfiles, corrected before recording.) |
| I2-F2 | `shasum -a 256` on `ORIGINAL_REQUEST.md` | request identity | `f436907f…7860404`, still equal to the Coordinator's recorded digest |
| I2-F3 | `git status --porcelain` (end of dispatch) | tracked tree | **0** tracked changes; additions are untracked files under `artifacts/runs/run_90b683d9214e/` only |
| I2-F4 | hygiene `grep -rn` over all Worker-authored artifacts | secrets / home paths | recorded in `ANALYSIS.md ## Validation` |

## I2-G. Commands deliberately NOT run in iteration 2

Identical to §E above. In addition: **no test module and no validator was executed in this iteration**
either — the review's own re-runs (`test_os37_lifecycle`, `test_os49_effective_identity`,
`test_os49_launcher_parity`, `test_os48_ownership_locks`: 120 tests, passing) are cited as **the
Reviewer's** measurement, not this Worker's. The four new probes are read-only and deterministic; three
write only inside a `tempfile.TemporaryDirectory`, and `10-` writes nothing at all. **No fix of any
defect was implemented**, no tracked file was touched, and nothing under
`artifacts/runs/run_cbeaf0ab09ba/` was written, moved, renamed or deleted.

---

# ITERATION 3 (correction round 2) — §I3

Resolving `REVIEW_ANALYSIS_iteration2.md` (sha256
`e708de88dc5040dafb7ff5255c07f06c1df095ab37b8f1236644498468634e98`, RESULT: FAIL) findings **F-004**
and **F-005**. That review **resolved F-001, F-002 and F-003**, which were not reopened. All commands
read-only. Repository root written `<REPO>`; no real home path. Baseline re-verified unchanged:
`HEAD == origin/main == bd49055acf1555fc79ae563008aee9b9f6ffd3dc`, `git status --porcelain` with zero
tracked changes at the start **and** at the end.

## I3-A. Baseline, scope and the review

| # | command | purpose | result |
|---|---|---|---|
| I3-A1 | `git rev-parse HEAD origin/main`; `git status --porcelain \| grep -v '^??' \| wc -l` | baseline + drift | both `bd49055…`; **0** tracked changes |
| I3-A2 | `wc -l`, `shasum -a 256` on `REVIEW_ANALYSIS_iteration2.md` | review identity | 109 lines; `e708de88…634e98` |
| I3-A3 | read `REVIEW_ANALYSIS_iteration2.md` in full | the authority this round resolves | F-001/F-002/F-003 RESOLVED; F-004 NOT RESOLVED; F-005 NEW; no non-blocking findings |

## I3-B. F-004 — the stale §1 R1 paragraph

| # | command / read | purpose | result |
|---|---|---|---|
| I3-B1 | `sed -n '170,210p' ANALYSIS.md` | locate the contradiction | the corrected four-layer paragraph at `:178-190` is immediately followed by the **surviving iteration-1 paragraph** at `:192-205`, which still asserts "a caller-side composition defect, not a harness stamping defect" and "the absence of a validate-before-publish path … is a genuine structural gap" |
| I3-B2 | rewrite `ANALYSIS.md:192-205` in place | remove the withdrawn claims, retain what the trace does not disturb | now `:192-215`, heading **"RETAINED — the two R1 conclusions the four-layer trace does NOT disturb"**; carries the misconduct, the no-append-only-cure derivation (with "this never depended on which caller published" stated), and gaps (iii) + (iv) only |
| I3-B3 | `grep -n 'F-8 (new)' ANALYSIS.md` | the follow-up ticket carried the withdrawn framing | retitled to **"BUG-E layer (iii) — a post-stamp `validate_ledger_record` on the harness publication path"**, so F-8 and F-13 partition BUG-E's two narrow gaps |
| I3-B4 | `grep -n 'U9–U15' ANALYSIS.md` | §16 cross-reference stale after iteration 2 closed U13–U15 | corrected to "§15 U9–U12 and U16–U17" |
| **I3-B5** | **`grep -n` for `caller-side`, `validate-before-publish`, `unvalidated by construction`, `structural gap` across all five documents** | **the mandated sweep** | **every surviving hit inspected individually; none asserts a withdrawn claim.** `PRODUCT_DECISIONS.md`: **0 hits** for all four. The classification table is in `ANALYSIS.md ## Review Feedback Resolution → Iteration 3 → F-004`; the two `structural gap` hits in `ANALYSIS.md` §8.5 and `PROVENANCE_VALIDATION.md` §4.2 belong to **R2 / BUG-F**, a different finding |

## I3-C. F-005 — making the composition probe reproducible

| # | command / read | purpose | result |
|---|---|---|---|
| I3-C1 | `sed -n '36,78p'`, `'1,35p'`, `'78,100p'` on `evidence/11-composition-record-probe.py` | find the volatile input | `tempfile.TemporaryDirectory()` → `root` → `project_root=root`; everything else (source reads, fixed strings, booleans) is already stable |
| I3-C2 | `sed -n '1552,1600p' scripts/deterministic_workflow/launcher.py` | confirm the mechanism | `prompt_composition_record` stores `str(Path(project_root).resolve())` (`:1574-1575`); `prompt_composition_payload` serialises the whole record (`:1580-1582`); `prompt_composition_digest` hashes that serialisation (`:1585-1592`) — so a random path in, a random digest out |
| I3-C3 | `python3 -c "…Path('/probe/composition-record-root').resolve()…"` ×3 | is a fixed neutral absolute string stable, and must it exist? | returns the string **verbatim** all three times; `exists() == False` — `resolve()` on an absolute path touches no filesystem |
| I3-C4 | patch the probe | the fix the Required Action's first option names | new constant **`PROBE_PROJECT_ROOT = "/probe/composition-record-root"`**, documented as a probe **input**; the `TemporaryDirectory` is **retained as the archive base only**, which the record never contains; the volatile `a_project_root_is_absolute` comparison is replaced by **two** deterministic assertions plus the literal value in `a_project_root_in_record`; a `determinism` block is emitted with `expected_a_digest` and `a_digest_matches_expected` |
| **I3-C5** | **`for i in 1 2 3; do python3 evidence/11-composition-record-probe.py > /tmp/p$i.json; done; shasum -a 256 /tmp/p{1,2,3}.json; diff -q …`** | **the repeated-run check** | **one SHA-256 for all three runs (`315326fd…c028b3`), pairwise `diff -q` IDENTICAL**; emitted `a_digest` = `cad7b43a2ef92244` = the script's declared expectation. Recorded in `evidence/16-composition-probe-repeat-check.out.txt` |
| I3-C6 | `cp /tmp/p1.json evidence/11-composition-record-probe.out.json` | regenerate the committed output | **REPLACED, not banner-kept** — a banner would make the artifact unparseable JSON. The four superseded digests are preserved as facts in the probe docstring, in `16-…out.txt` and here |
| I3-C7 | correct the determinism claims | `## Validation` and the supporting documents | the probe table gains an *"emitted output reproducible?"* column naming `11-`'s iteration-2 failure; the blanket "all … deterministic" sentence is replaced; `PROVENANCE_VALIDATION.md` §5 and §6.4 carry the same correction |

**SUPERSEDED VALUES for `a_digest`, recorded so the change is auditable:** iteration-2 committed
`365f158e95f938fd`; reviewer reruns `7bf638742dd23cf2`, `fdb0bb4d18ddd74d`, `582cb51f0dd5d747`.
Current, reproducible: **`cad7b43a2ef92244`**. **No substantive F-002 assertion changed** — the
stored-field list, the three `a_digest_changes_when_*` inequality checks, the archive round-trip, the
tamper refusal by name, and the (b)/(c) findings are unchanged and run over the same production
functions.

## I3-D. Re-verification required by the correction rules

| # | command | purpose | result |
|---|---|---|---|
| I3-D1 | recompute SHA-256 for every entry in `evidence/coordinator/prev-run-run_cbeaf0ab09ba-sha256-before.txt` | prior-run immutability | **112 / 112, 0 mismatches, 0 missing** — unchanged from iteration 2 and from the Reviewer's own recomputation |
| I3-D2 | `shasum -a 256` on `ORIGINAL_REQUEST.md` | request identity | `f436907f…7860404`, still equal to the Coordinator's recorded digest |
| I3-D3 | re-run `evidence/10-` and `evidence/13-` | confirm the untouched probes still reproduce | both reproduce their committed material results |
| I3-D4 | `git status --porcelain` (end of dispatch) | tracked tree | **0** tracked changes; additions are untracked files under `artifacts/runs/run_90b683d9214e/` only |
| I3-D5 | hygiene `grep -rn` over all Worker-authored artifacts | secrets / home paths | recorded in `ANALYSIS.md ## Validation` |

## I3-E. Commands deliberately NOT run in iteration 3

Identical to §E and §I2-G. In addition: **F-001, F-002 and F-003 were not reopened** and nothing they
touch was re-derived, re-tooled or re-tagged; **no test module and no validator was executed**; no new
probe was written beyond the required repeat check; `ANALYSIS_DELTA.md`, `DEPENDENCY_MATRIX.md` and
`PRODUCT_DECISIONS.md` were re-read and **left unchanged** because the sweep found no contradiction in
them; **no fix of any defect was implemented**; no tracked file was touched; and nothing under
`artifacts/runs/run_cbeaf0ab09ba/` was written, moved, renamed or deleted.
