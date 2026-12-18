# DEPENDENCY_MATRIX.md — run_90b683d9214e (OS-53 focused ANALYSIS revision)

Jira requirements (ORIGINAL_REQUEST §5 **snapshot**, not live access) against source evidence at
`main` @ `bd49055`. Repository root written `<REPO>`. Tags: 사실 = verified at `path:line` at this
baseline; 추론 = inference; 미검증 = not established.

**Ticket status alone proves neither defect presence nor closure** (§5 preamble). Every row below is
classified from source where source exists, and labelled UNVERIFIED where it does not.

---

## 1. Release cut — the three gates D2 imposes

| gate | contents | what proves it | status now |
|---|---|---|---|
| **Internal A** — compliant Standalone cross-command routing | WP-1, WP-2, WP-3, WP-4, WP-4a, WP-4b, WP-5, WP-6, WP-7, WP-8, WP-9, WP-10 | cross-command role-aware run through the shipped entrypoint; immutable execution/recovery binding survives crash+watchdog; existing admission rules invoked **whole** on the standalone door; **no unverifiable model declaration accepted** | **not started.** `StandaloneRuntime.__init__` still takes one profile; the standalone door still constructs no `RunRouting`, so Gate A has no invocation site there (사실, §7.3) |
| **Internal B** — OS-52 catalog + verified execution | WP-12, WP-13, WP-14 (new), WP-15 (new) | alias→FQ-id and effort resolve deterministically; configuration resolution incl. a default profile; **verified** model+effort at execution; same-command distinct-model pair admitted only on positive pre-delivery verification | **not started.** No catalog, no `default_profile` schema key, no production `select_and_verify` (사실, §6.4, §7.3) |
| **Product RC** — OS-53 completion | Internal A + Internal B + WP-11 (layers C/D/E) + WP-16 (standalone FAR audit) + **WP-17 (safety prerequisites — BUG-A P0, OS-47 47-2/47-4/47-5 and the unverified half of 47-3 release-blocking, 47-8 release-blocking unverified)** + legacy regression + docs + trustworthy CI | clean no-Orca POSIX host E2E through the installed Skill's slash invocation; safety; compatibility; six CI jobs on the final reviewed SHA; post-merge main CI on the actual merge SHA; fresh FAR | **not started** |

**사실 — generic `claude` + `codex` is not proof of the target model-token interface.**
`DRIVER_KINDS = ("claude", "codex")` (`scripts/deterministic_workflow/standalone_profile.py:40`)
names **commands**; `INSTALL.md:31-35` states that with generic commands "model selection is the
responsibility of each CLI's current configuration; the Skill does not choose or guarantee a model".
A cross-command pair is `independent` on the command alone — it demonstrates **routing**, never
**model-token support**. Internal A therefore cannot be presented as evidence for Internal B.

---

## 2. Work packages — owner, dependency, reuse, changed contract, PR boundary, evidence, parallelism, release gate

`R` = retained from the prior ANALYSIS unchanged; `V` = revised; `N` = new in this revision.

| WP | id | Scope | Owner | Depends on | Reused component | Changed contract | Proposed PR boundary | Pass / refusal evidence | Parallel? | Release gate |
|---|---|---|---|---|---|---|---|---|---|---|
| WP-0 | R | Baseline CI green at the merge base | **OS-51** | — | `.github/workflows/ci.yml` | none | OS-51's own PR | six jobs green (2 lanes × py3.11/3.12/3.13, `ci.yml:27-136`) | yes | gates every **merge**, not analysis |
| WP-1 | R | Extract the shared prompt contract out of `orca_runtime_harness` into a runtime-neutral module | OS-53 | — | `dispatch_context` + its five builders | module home only; `ORCA_RUNTIME_CLOSURE` list | PR-1 | rendered prompt byte-identical for a fixed input, before vs after | **yes** | Internal A |
| WP-2 | R | One artifact contract; thread `findings`/`evidence`; `project_root` → `drill_down` (MUST-2/3/4) | OS-53 | WP-1 | `task_context`, `artifact_identity` | prompt content | PR-2 | a correction prompt that contains the reviewer's structured findings; `drill_down == --project-root` | no | Internal A |
| WP-3 | R | Final-Reviewer-specific contract on the standalone path (MUST-5) | OS-53 | WP-1 | `_STANDALONE_PROMPT_ROLE`, `contract_phase` | prompt content | PR-2 | FINAL_REVIEWER prompt ≠ PHASE_REVIEWER prompt and carries the §17 FAR obligations | no | Internal A |
| WP-4 | R | Role-aware resolver seam at `session_for` | OS-53 | — | `ActionIntent.role`/`round_kind`, `StandaloneAdapter.start` | `StandaloneRuntime.__init__` only | PR-3 | existing single-profile runs byte-identical; a two-profile run reaches two binaries; `ports.py` digest locks still pass | **yes** | Internal A |
| WP-4a | R | **Gate A stage 1 on the standalone door**, calling `validate_effective_identity` **whole** (capability precondition first) | OS-53 | WP-4 | `agent_profile.validate_effective_identity` | adds a call site; rule unchanged | PR-4 | declared model with no capability ⇒ `AGENT_MODEL_NOT_SUPPORTED` before any spawn; same-command same/no-model pair ⇒ `WORKER_REVIEWER_MUST_DIFFER`; both doors' verdicts asserted **equal** | no | Internal A |
| WP-4b | R | **Stage-2 pre-delivery barrier**, refusal-only, for capable placements | OS-53 | WP-4a | the same rule | adds a barrier | PR-4 | against a capable fixture driver: `pending` pair's first delivery refused `model_selection_pair_unadmitted`, **both directions asserted**; asserted **unreachable** on a no-capability run | no | Internal A |
| WP-5 | **V** | Role-aware execution/recovery binding — now assessed against the **14 paths** and against the **OS-14 lease/durable-cell mechanisms already in tree** | OS-53 | WP-4 | launch authority, profile archive, migration, adoption, resume, watchdog, **journal/authority binding**, `routing_binding`, `driver_type_id` | `STANDALONE_AUTHORITY_SCHEMA` additive bump; **plus a digest of the (b) external policy inputs** — the quality-profile document at the stored root and the SKILL.md-resolved policy/contracts — since iteration 2 established that the record's own (a) stored fields (objective, phases, risk, absolute project_root, the complete role_instructions mapping) are **already** bound by digest, archive and verification (`evidence/11-composition-record-probe.py`) | PR-5 | crash+watchdog recovery of a two-profile run rebuilds **each role's own** profile; relaunch with any changed role profile refused **by name**; a v1 record still resumes; **corrections/repair/revalidation resolve the recorded historical profile, never a mutable default** | no | Internal A |
| WP-6 | **V** | **P2 build generator** — real-file generation from canonical source, per-Skill manifest + import closure, source→package digest map, deterministic generation, normalized archive metadata, stale/missing/unexpected detection | OS-53 | — | `release_manifest`, `build_release`, `verify_package` | `SKILL_NAMES` becomes data; a **generation step** is added; symlink prohibition untouched | PR-6 | package validation passes for the generated Skill; a missing/stale/unexpected generated file **fails** instead of being silent; regenerating twice is byte-identical | **yes** | Internal A |
| WP-7 | R | Validators parameterised; the new Skill's relation to the pairwise assertions declared | OS-53 | WP-6 | `validate_skills.py`, `validate_workflow_graph_docs.py` | `SKILL_DIRS`, `SKILL` path | PR-6 | validators pass with the new Skill present **and** still refuse a loop-skill lifecycle contract | no | Internal A |
| WP-8 | R | The new Skill: directory, runtime-neutral `SKILL.md` (standalone default), templates/reviews, graph-contract + control-plane blocks, Stop-hook roots | OS-53 | WP-6, WP-7 | Skill document structure | a new document; the old `SKILL.md` untouched | PR-7 | validators green; the Stop hook resolves with **only** the new Skill installed | no | Internal A |
| WP-9 | **V** | Independent entrypoint + **configurable defaults** (D4): standalone default, `worker=`/`reviewer=` as **model tokens**, explicit/partial/omitted-role/named-profile/phase/final-reviewer resolution | OS-53 | WP-4, WP-4a, WP-8, WP-14 | `select_agent_profile` precedence | **new document-level default-profile key**; closed schema extended | PR-8 | omitting every flag yields a deterministic pair from configuration, **never a hard-coded engine pair**; missing/invalid default **fails explicitly**; collision refused; no silent fallback | no | Internal A (surface) / Internal B (model tokens) |
| WP-10 | R | Install/release docs: standalone documented, new Skill install, **LangGraph a hard prerequisite** (MUST-1) | OS-53 | WP-8 | `INSTALL.md`, `README.md` | docs | PR-9 | a clean machine follows INSTALL and reaches a COMPLETED run | no | Internal A |
| WP-11 | **V** | **Layered E2E (A–E)** — see §3 | OS-53 | Internal A + Internal B | `os37_r10_*` cited as prior evidence only | tests/evidence | PR-10+ | per-layer, §3 | partly | **Product RC** |
| WP-12 | R | Catalog, alias→FQ-id, effort vocabulary, resolution order, per-provider **launch** contract, additive profile field | **OS-52** | — | `agent_profile` v2 `{command, model}` | a new catalog artifact; `StandaloneProfile` gains a model field through the loader's closed key set | OS-52 PR-1 | alias→id resolution tests; unknown/collision/malformed **rejected**; no raw shell-fragment injection | **yes** | Internal B |
| WP-13 | **V** | **Verification legs for ALL materialized selections** — not same-command only | OS-53 | WP-4b, WP-12 | `write_final_review_audit_record`'s model-provenance fields | the driver gains `select_and_verify`; evidence binding per dispatch | OS-53 PR-11 | §4 of `ANALYSIS_DELTA.md`; model+effort evidence bound to the **actual execution target**, reuse/recovery/staleness checked | no | Internal B |
| WP-14 | **N** | **Configuration resolution**: the default-profile schema key, closed schema, collision detection, invalid/unknown/missing refusal, legacy path confined | **OS-52** (schema) / OS-53 (consumption) | WP-12 | `select_agent_profile`, `discover_agent_profiles` | `DOCUMENT_KEYS` extended | OS-52 PR-2 | whole-definition selection; no partial field merging across sources; legacy behaviour reachable **only** from the legacy path | yes | Internal B |
| WP-15 | **N** | **Model+effort verified execution**: effort axis on the launch contract, applied-vs-requested separation, refusal for unverified combinations | **OS-52** | WP-12 | `standalone_drivers` structured-record selector | provider launch/verification contract | OS-52 PR-3 | requested args, CLI-reported identity, applied model+effort and independent evidence recorded **separately**; unverified ⇒ refusal, never degradation | no | Internal B |
| WP-16 | **N** | **Standalone FAR audit/provenance producer** (ER-004) | OS-53 | WP-1, WP-5 | `write_final_review_audit_record` schema | a **new producer**; `capture=False` stops being the standalone answer | OS-53 PR-12 | a standalone FAR dispatch yields a record binding run/task/dispatch, delivered Task Spec digest, retained redacted input **and its verifiable relationship to the original payload**, delivery evidence, fresh-reviewer session, execution ownership, model/effort evidence, reviewed artifact/baseline/**commit** digest, verdict, settlement, ledger binding | no | **Product RC** |
| WP-17 | **N**, revised in iter 2 | **Release-blocking safety subset** (ER-008): **BUG-A** (P0) + the OS-46/OS-47 items §4/§5 classify RELEASE-BLOCKING — now naming **47-2** (migration NDJSON torn tail: valid prefix discarded, torn tail indistinguishable from mid-file corruption), **47-4** (a valid ready quorum returns `ready` with `deadline_expired=True`, and no deadline journal row is written on that path), **47-5** (non-positive pid/pgid/sid accepted at `make_record`), the unverified half of **47-3**, and **47-8** as RELEASE-BLOCKING UNVERIFIED pending one traced sub-path | OS-47 / OS-46 / a new BUG-A ticket | — | existing protections | per item | separate PRs per ticket | per item, §4/§5; for 47-2 and 47-4 a **behaviour-based** regression asserting the probe cases in `evidence/10-` and `evidence/13-` now fail closed | **yes** | **Product RC** (BUG-A is a **P0 prerequisite**) |

### Dependency graph (추론)

```
WP-0 ──────────────────────────────── gates every MERGE of production change
WP-1 → WP-2, WP-3
WP-4 → WP-4a → WP-4b → WP-9, WP-13
WP-4 → WP-5
WP-6 → WP-7 → WP-8 → WP-9, WP-10
WP-12 → WP-13, WP-14, WP-15
WP-14 → WP-9
WP-1, WP-5 → WP-16
Internal A (WP-1..WP-10) + Internal B (WP-12..WP-15) + WP-16 + WP-17 → WP-11 C/D/E → Product RC
```

Parallelisable from day one: **WP-1, WP-4, WP-6, WP-12**. `WP-17`'s items are independent of every
OS-53 package except that **BUG-A gates any package that must record a decision**.

**사실 — OS-14 Orca-driver completion and an Orca upgrade are NOT prerequisites of any package
above.** No WP requires `orca agent launch`, `worker-start --model`, or a hosted verification channel.
The only OS-14 contact is WP-5's **reuse of mechanisms already merged at this baseline**
(`driver_type_id`, the launch lease's durable cells), which is reading existing in-tree code, not
waiting on OS-14 delivery. **추론 — no circular OS-52/OS-53 dependency:** OS-52 owns catalog, schema,
resolution and the provider launch/verification contract; OS-53 owns the seam, the binding, the
lifecycle and the evidence. One shared resolver, consumed in one direction.

### Phase-entry vs merge vs release

| boundary | requirement |
|---|---|
| **ANALYSIS → PLAN/DESIGN entry** | separate user approval (ORIGINAL_REQUEST §8). No baseline-health precondition; analysis/design may proceed on a red baseline if safe and truthful. |
| **production merge** | WP-0 (OS-51 restored, six jobs green on the final reviewed SHA), fresh FAR, post-authorized-merge main push CI on the **actual merge SHA**, and BUG-A closed for anything that records a decision. A red baseline may **never** be waived. |
| **Internal A / Internal B** | internal milestones. Neither is a product release nor OS-53 completion (D2). |
| **Product RC** | all of the above plus the Product RC row of §1. |

---

## 3. WP-11 evidence layers (ER-005)

| layer | what it proves | what satisfies it | status |
|---|---|---|---|
| **A** deterministic engine/fixtures | the graph, repair, crash/restart and replay behaviour | existing `test_os37_*`/`test_os48_*`/`test_os49_*` modules + `fake_adapter` | **exists** (사실: 14 `test_os48_*`, 13 `test_os49_*` modules present) |
| **B** shipped Standalone launcher | `run_workflow.py --adapter standalone` drives real CLIs end to end | a new E2E through the shipped composition root | **not established.** `docs/conformance/OS37_CONFORMANCE.md` records "A fully green TERMINAL STATUS for the Orca-free workflow — not established" |
| **C** actual installed-Skill slash invocation | the Skill, installed outside the checkout, invoked as `/worker-reviewer-orchestration`, reaches a terminal status | a clean-host run; see RC coverage below | **not established**, and **A/B + historical R10 cannot satisfy it** |
| **D** OS-52 verified integration | model+effort requested, applied and independently evidenced | Internal B plus a representative same-command distinct-model pair | **not established** |
| **E** negative / recovery / legacy regression | unsupported selections, stale/mismatch/partial evidence, UNKNOWN, duplicate dispatch/settlement, recovery/adoption binding, ownership, legacy compatibility | a negative-test suite | **partly exists** for the engine; **not established** for the entrypoint |

**Product RC coverage required (ER-005, verbatim obligations):** clean local POSIX host with **no**
Orca installation, binary, server, process or session marker and **no** legacy-Skill fallback; install
only the new Skill and documented dependencies; execute **outside** the repository checkout from a
supported host **without** manual state/profile JSON or a runtime flag; actual Claude/Codex
**mixed-provider** dispatch; default / partial / explicit and supported phase & final-reviewer
model+effort routing; a verified **same-command distinct-model** representative pair; an intentional
Worker defect → Reviewer FAIL → correction → PASS; a **fresh FAR**; clarification → durable pause →
response → resume; the layer-E negative tests; legacy compatibility; package/validators; **all six CI
jobs on the final reviewed PR SHA**; and **post-authorized-merge main push CI against the actual merge
SHA**.

**Declared host/OS/CLI scope (사실 + 미검증).** Install target is `~/.claude/skills` (`INSTALL.md:9`)
and the Stop-hook integration is Claude-Code-specific, so **Claude Code on macOS/Linux** is the
evidence-supported initial host candidate; the runtime envelope is POSIX, with Windows/ConPTY named
follow-up scope (`docs/STANDALONE_CLI_ADAPTER_PLAN.md:22-31,86-88`). **Codex as an agent *driver*** is
supported (`DRIVER_KINDS`, `standalone_profile.py:40`) and is **distinct** from **Codex as Coordinator
host**, which remains **미검증** — nothing in this repository installs or loads a Skill into Codex.
**No Windows and no additional host is claimed.**

---

## 4. OS-46 — Coordinator turn/API failure recovery

**Ownership (추론, from §5 of the request).** OS-46 owns **recovery initiation and convergence**;
OS-53 owns **correct role-aware execution/recovery binding**. OS-46 is **not** claimed shipped.

| checkpoint | requirement | source evidence at HEAD | classification | release dependency |
|---|---|---|---|---|
| **W1** `worker_done` durable | a settled completion survives Coordinator turn/process termination | `scripts/deterministic_workflow/standalone_journal.py` is an append-only settlement ledger that refuses a contradicting report (`:611`, "whether an incoming settlement report contradicts what the ledger already settled") and records an already-settled intent (`:457`) | **UNVERIFIED** as an OS-46 checkpoint — the journal is the Standalone settlement record, not the Coordinator-side `worker_done` durability OS-46 names | **CONDITIONAL** on OS-53 binding (WP-5) |
| **W2** delivery consumed/acknowledged | a delivery is recorded as consumed exactly once | the OS-44 Coordinator delivery/quiescence audit exists (`scripts/run_logging.py:2432-2460` and the audit family below it) and exists precisely because an earlier stall "left no evidence of a delivery having been" consumed | **CONFIRMED OUTSTANDING (partial)** — the record family exists; convergence from it is OS-46's | **RELEASE-BLOCKING** for RC (no duplicate delivery) |
| **W3** Worker settled/released | settlement and release are distinct and both durable | `WORKER_RESOURCE_OUTCOMES = ("reuse","retain","release","unsupervised")` and the release-receipt rules (`scripts/orca_runtime_harness.py:398-426`) | **RESOLVED** for the receipt vocabulary; **UNVERIFIED** for sweep idempotency | **CONDITIONAL** |
| **W4** Reviewer task runnable | the dependent Reviewer task is promoted exactly once | observed in the prior run's own log (edge-triggered dependency promotion, `run_cbeaf0ab09ba/ORCHESTRATOR_LOG.md`) — **historical evidence of behaviour, not a source citation** | **UNVERIFIED** | **CONDITIONAL** |
| **W5** exactly one owned Reviewer dispatch | convergence target: termination at any adjacent boundary reaches W5 or a legitimate terminal/decision state **without manual wake-up** | no source implementing an out-of-band Coordinator supervisor was located; `watchdog_*`/`recovery_runtime` supervise the **Standalone runtime**, not the Coordinator loop | **CONFIRMED OUTSTANDING** | **RELEASE-BLOCKING** for RC |

**사실 — the hard limitation, REVALIDATED.** `grep -rln 'OS-46\|OS-47'` over tracked
`*.md`/`*.py`/`*.yml` excluding `artifacts/` returns **zero hits** at HEAD. Every classification above
is therefore made by **matching the Jira snapshot's described behaviour against mechanisms that exist
under other ticket names**, and is labelled accordingly. **No WP claims to close OS-46.**
Preservation of OS-43/OS-44 protections is a constraint on every row, not a finding.

---

## 5. OS-47 — Standalone lifecycle and preflight hardening

Each item: the Jira focus, the source read, the four-way classification and the separate
release-dependency classification. Deferral is justified only with **actual supported-surface and
call-path evidence**, never with a weaker label.

| ID | Focus | Source evidence at HEAD | Classification | Release dependency |
|---|---|---|---|---|
| **47-1** | stale process-table observation vs recycled/foreign PID; typed *unverifiable* preserved after signal | `standalone_identity.py:360` declares the verdict domain `verified | not_owned | unverifiable`; `:369-385` states a missing/untrimmed `process_incarnation` is **`unverifiable`, never `exited`**, and that "a reaped pid and a recycled pid look" alike so absence "does not upgrade it to `exited`"; `:394` names the recycled-pid-on-a-different-tty case; `:423-433` gives `unverifiable: identity_unreadable` for a record lacking identity fields and `not_owned: identity_changed` for a mismatch | **RESOLVED** (사실) | **SAFE DEFERRED** — the protection is present on the read path that matters, with call-path evidence at `:369-435` |
| **47-2** | torn trailing migration NDJSON record; distinguish mid-file corruption/tampering; preserve the valid prefix | **Artifact identity ESTABLISHED in iteration 2** (`evidence/13-47-2-migration-ndjson-probe.py`): the runtime has a dedicated **`standalone/profile_migrations.ndjson`** (`launcher.standalone_migration_log_path:1704-1710`), distinct from `authority_upgrades.ndjson`. Its reader `read_standalone_migrations` (`:1713-1741`) splits with `protocol_lines` — which pops only an **empty** final piece (`standalone_capture.py:1741-1744`), so a crash-torn fragment survives as a line — and then **RAISES** `STANDALONE_MIGRATION_REFUSED` on the first unparsable entry (`:1738-1741`), **discarding the valid prefix** and returning the **same reason code** for a torn tail as for mid-file corruption (probe: both raise, identical code, 0 records returned). The authority-upgrade reader `read_authority_upgrade_records` (`:921-968`) does the opposite — round-10 item 3 **fixed exactly this defect there**, its docstring recording that the unfixed reader *"parsed every fragment and RAISED on the torn tail"* and turned every later read into a permanent `STANDALONE_MIGRATION_REFUSED` (`:928-934`). Production call path: `:1746` → `:1787`, `:1835`, `:1911`, `:1936` | **CONFIRMED OUTSTANDING** (사실, by direct probe) — iteration 1 cited the **wrong artifact** and its RESOLVED reading is **WITHDRAWN** | **RELEASE-BLOCKING** — migration/recovery is named critical, the artifact identity is now established, and the repository fixed this same defect class in the sibling reader |
| **47-3** | prevent direct interrupt of an already-settled dispatch; no `COMPLETED` regression | `standalone_lifecycle.py:57` `SETTLED_STATES = frozenset({"COMPLETED","FAILED"})`; `:1158` "I-3: `COMPLETED`/`FAILED` have exactly ONE entry edge each"; `:318` "why S3's result can never reach `COMPLETED`"; `:140` "settlement; named, never COMPLETED"; `:1306` `_settle` reaches `COMPLETED` only through the profile's predicate | **RESOLVED** for the no-regression half (사실: a single entry edge makes a post-settlement upgrade unreachable). **미검증** for the *interrupt-refusal* half — no refusal of an interrupt **targeting** a settled dispatch was located | **RELEASE-BLOCKING** — settlement is named critical, and the unverified half is the half that matters |
| **47-4** | a deadline-expired readiness must not return ready; journal state consistent | **Direct probe, iteration 2** (`evidence/10-47-4-deadline-probe.py`): `may_send_prompt` rewrites the verdict to `deadline_expired` **only when** `verdict != "ready"` (`standalone_lifecycle.py:1069-1077`), so a **genuinely valid ready quorum** (R-A, R-B, R-C each independently true) evaluated with `deadline_expired=True` returns **`{'verdict': 'ready'}`** unchanged. Its own docstring (`:1023-1025`) delegates the guarantee to *"the caller"*. The caller `await_ready` (`standalone_runtime.py:3435-3451`) tests the clock **only** in the while-condition beside a non-ready verdict (`loop_test: verdict['verdict'] != 'ready' and self._clock() < deadline`) and returns `{'state': 'READY'}` at `:3451` with the only post-loop guard being `verdict['verdict'] != 'ready'` — no clock re-check — while its deadline journal row is written on the non-ready branch alone (`:3443-3449`). `scripts/test_os37_lifecycle.py:184-194` covers only an **unknown signal** expiring. The vocabulary declarations iteration 1 cited (`:52-67`, `:211-222`) are real but do not constrain this path | **CONFIRMED OUTSTANDING** (사실, by direct probe) — iteration 1's **RESOLVED** reading rested on vocabulary declarations and is **WITHDRAWN** | **RELEASE-BLOCKING** — readiness/delivery is named critical, and both the verdict and the journal-consistency halves of the Jira requirement are unmet on this interleaving |
| **47-5** | **reject non-positive PID/PGID/SID before the ownership record** | `standalone_identity.py:213` `make_record(**fields)`; `:233-235` validates `pid`, `pgid`, `sid` **only** as `isinstance(..., int)` and `not isinstance(..., bool)` — **there is no positivity check**, so `pid=0` or `pid=-1` constructs successfully. The positivity requirement exists **elsewhere**, in `identity_complete` (`:302-312`, `pid > 0 and start_id > 0`), which is a *comparison* helper for a REQUIRED identity proof, not the record-construction gate | **CONFIRMED OUTSTANDING** (사실, narrow and precise: the gap is at `make_record`, the mitigation is downstream) | **RELEASE-BLOCKING** — process identity is named critical and the Jira item specifies the check **before** the ownership record. **미검증:** whether `identity_complete` fences every consumer, including `may_killpg` (`:331`), which takes a `pgid` |
| **47-6** | bounded / non-blocking preflight reaping; no unbounded `waitpid` after EOF | `standalone_preflight.py:153-166` `_reap(blocking)` passing `0 if blocking else os.WNOHANG`, "split out because the probe ends two ways — the pty reaching EOF and `waitpid`"; `:184` blocking reap and `:191` non-blocking reap on the two paths; `:219` `os.waitpid(pid, os.WNOHANG)`; `:226` a final `os.waitpid(pid, 0)` | **UNVERIFIED** — the non-blocking split exists (사실), but whether **every** post-EOF path is bounded was not established: the unconditional `os.waitpid(pid, 0)` at `:226` was read in isolation, not traced to its guard | **CONDITIONAL** — liveness is named critical, so it may not be deferred on a label; it needs the call-path trace |
| **47-7** | validate auth-probe required flags **before** spawn | `standalone_preflight.py:331-370` runs the auth probe and resolves to exactly three outcomes (pass / `auth_probe_interactive` / `auth_probe_unreadable`), "there is no fourth thing for it to do"; `:411-430` checks `profile.required_flags` against the binary's help text and refuses `profile_flag_unsupported`; `:61-62` declares both reason codes | **RESOLVED** for the flag check (사실). **미검증** for strict ordering — that the flag check precedes **spawn** in every call path was not traced | **CONDITIONAL** — preflight is a safety surface; the ordering claim needs the trace |
| **47-8** | preserve structured preview record boundaries; a partial prefix is non-classifiable | **Surface and call path ESTABLISHED in iteration 2** (`evidence/15-47-8-preview-surface-trace.md`): `screen_preview` is a declared tier (`standalone_lifecycle.py:80-82`, shape at `:250`); the producer is `StandaloneDriver.readiness_evidence` (`standalone_drivers.py:696`, observation at `:733-740`), whose `text[-2000:]` / `raw[-2000:]` truncation **creates a partial prefix by construction**, and it is live in production via `standalone_runtime.py:3400`. Three consumer sub-paths: **(1) readiness — cannot happen**, because `decide_readiness` **takes no `supplementary` parameter** (`:408-413`: *"that omission is the enforcement"*) and supplementary can only ADD a refusal (`:1037-1044`); **(2) stop permission — not reachable**, `may_stop`'s `known_ready_preview` → `may_stop: True` (`:1095-1096`) has **no production caller** (`SURFACE_FUNCTIONS` `:1105` is referenced only by `test_os37_lifecycle.py:257,258,296`); **(3) refusal classification over a truncated preview — NOT TRACED** | **UNVERIFIED** — two of three sub-paths provably safe or provably unreachable; the third is live and is the one the Jira text describes | **RELEASE-BLOCKING UNVERIFIED** — iteration 1's SAFE DEFERRED is **WITHDRAWN**: ER-008 permits a preview deferral only when **demonstrably** safe and AC-16 requires actual call-path evidence, and one untraced live sub-path is not a demonstration. **NOT APPLICABLE** is available for sub-path (2) alone, never for the item |
| **47-9** | release distinguishes a **proven exit** from unreadable ownership; identity-fenced reap | `standalone_runtime.py:1350` "it asks the process table (identity-fenced: pid, tty, group AND the" …; `:1468-1469` "A structured result with no proven exit is a report from a process that may still be running; a proven exit with no result record is a process that ended"; `:1509` "this branch is reached for EVERY proven exit"; `:1678` "proven exit with a failed verdict — a typed FAILED settlement"; `:1824` names a pid that "could not be proven exited"; `:2059-2061` records the release as "proven exited and its …" vs "NOT proven exited and is retained by name"; `standalone_identity.py:243-245` `fence()` = `session_id:process_incarnation` | **RESOLVED** (사실) — the distinction is explicit, typed, and carried into the release record | **SAFE DEFERRED**, with the call-path evidence above |

**Summary (REVISED in iteration 2 — review findings F-001 and F-003).**

| classification | items |
|---|---|
| **RESOLVED** | 47-1, 47-9; 47-3 and 47-7 **in part** (the halves named in their rows) |
| **CONFIRMED OUTSTANDING** | **47-2**, **47-4**, **47-5** |
| **UNVERIFIED** | **47-6**, **47-8**, and the named halves of 47-3 and 47-7 |
| **NOT APPLICABLE** | **none at item level** — every item names a surface this runtime has. Sub-path (2) of 47-8 alone qualifies, with direct evidence |

| release dependency | items |
|---|---|
| **RELEASE-BLOCKING** | **47-2**, **47-4**, **47-5**, and the unverified half of **47-3** |
| **RELEASE-BLOCKING UNVERIFIED** | **47-8** |
| **CONDITIONAL** | **47-6**, the unverified half of **47-7** |
| **SAFE DEFERRED** | **47-1**, **47-9** only |

**추론 — what changed, and the rule now applied uniformly.** Iteration 1 classified 47-2 and 47-4
RESOLVED / SAFE DEFERRED and 47-8 UNVERIFIED / SAFE DEFERRED. All three labels are **WITHDRAWN**.
Iteration 2 reclassifies them from **direct implementation evidence** — a deterministic probe of the
production readiness function for 47-4, a deterministic probe of the real migration NDJSON reader for
47-2, and a full producer/consumer trace for 47-8 — and the evidence points the opposite way in the
first two cases. **SAFE DEFERRED is now used only where the item is RESOLVED with direct call-path
evidence** (47-1 at `standalone_identity.py:369-435`; 47-9 at `standalone_runtime.py:1350-2061` plus
`standalone_identity.fence():243-245`). It is never used as a softer word for "not established":
ORIGINAL_REQUEST ER-008 permits a migration/preview deferral only when **demonstrably safe**, and
AC-16 requires **actual supported-surface and call-path evidence**, so an item whose decisive
behaviour is untraced is **RELEASE-BLOCKING UNVERIFIED** and an item whose probe contradicts the
requirement is **CONFIRMED OUTSTANDING**.

**사실 — adjacent record-family behaviour establishes nothing about a missing surface**, and
iteration 1 leaned on exactly that for 47-8 (`run_logging.py:1693-1722`, a different family) and on
the wrong artifact for 47-2 (the authority-upgrade log rather than
`standalone/profile_migrations.ndjson`). Both inferences are withdrawn and replaced by direct reads.

**사실 — no existing protection is regressed and no workaround is proposed.** Every row above is a
read; nothing was fixed, skipped, relabelled or routed around. Future regressions for these items must
preserve the OS-31/40/42/43/44 contracts and must prove that **negative or unknown evidence never
becomes absence, ownership, readiness or release success** — which is the same fail-closed direction
`standalone_identity.py:369` and `standalone_lifecycle.py:220-222` already encode. Jira additionally
asks for behaviour-based regression, mirrors/package/six-job CI and a fresh FAR; **no fix is executed
here**.

---

## 6. OS-51, OS-52, OS-53 and the adjacent tickets

| ticket | relation to OS-53 | evidence | status |
|---|---|---|---|
| **OS-51** restore main CI | gates **merges** (WP-0), nothing else. A trustworthy baseline is required before production merges; analysis/design may proceed on red | historical: PR #40 CI 6/6; main push run 41474604544 = 5/6 (py3.12 / LangGraph absent), `JSONDecodeError` in `scripts/os48_cut_harness.py` metadata read. **사실** `scripts/os48_cut_harness.py` and `scripts/os48_lock_support.py` exist at HEAD. **미검증** the cause — "existence-before-complete-publication" is a hypothesis, explicitly not proven. **Not reproduced or re-run here** | **open** |
| **OS-52** catalog / effort / default routing | **mandatory for OS-53 completion** (D2). Owns WP-12, WP-14, WP-15 | §1, §2 | **not started** |
| **OS-53** independent Skill | owns WP-1..WP-11, WP-13, WP-16 | §1, §2 | **not started** |
| **OS-14** Claude driver / lease | **not a prerequisite.** Its PR-1 foundation is **merged at this baseline** and WP-5 *reads* it; OS-14 completion and company PortKey/GLM verification stay separate | `orca_runtime_harness.py:1008-1200`; `agent_profile.py:1422-1450` | partly landed |
| **OS-15** 1.0 / license | out of scope; D2 says so | — | separate |
| **OS-6 / OS-11 / OS-39** | **미검증 overlap.** None appears in tracked source at HEAD beyond `docs/ROADMAP.md`'s OS-6 (Progress/Idle/Nudge, Milestone 3, planned), which is the natural owner of a per-run status/nudge surface (prior F-6). OS-11 and OS-39 could not be read | `docs/ROADMAP.md:197` | **overlap not assessable**; no silent closure proposed |
| **OS-27 / OS-40 / OS-37 / OS-48 / OS-49** | **reused foundations**, historical; no auto-close, rename or removal | the engine modules and their test suites | shipped |

---

## 7. Bug candidates

Each: evidence or declared unverified cause, affected runtime/host, impact on existing protection,
ticket overlap, proposed owner/priority/release dependency, and what regression evidence would prove
it fixed. **Proposals only — nothing was created, edited or closed.**

### BUG-A — Decision Policy / Gate closed-key mismatch

* **Evidence (사실).** `decision_gate.CLOSED_LEDGER_RECORD_FIELDS` is the union of exactly three
  groups — 13 required (`:142-156`), 6 mechanics (`:157-164`), 21 contract-evidence
  (`:167-188`) — and `explicit_user_authority` is in **none** of them, while
  `scripts/decision_policy.py:457-461,561-562,871-872,906-918` treats it as a record-level fact. A
  record declaring it is refused by `_closed_field_defect` (`:582`, `:406-409`) as
  `GATE_INPUT_MALFORMED`.
* **Affected runtime/host.** Both runtimes, every host. It is a policy/schema coupling, not a
  standalone-only gap.
* **Protection impact.** It does not weaken a gate — it makes a **policy-valid record unpublishable**.
  The chain `NEEDS_INPUT → gate → ledger → clarification → resume` cannot complete for any decision
  whose grounds are explicit user authority, **without a schema or evidence bypass**, and a bypass is
  exactly what the request forbids.
* **Overlap.** None located. Independent of OS-47.
* **Owner / priority / release dependency.** New ticket; **P0 safety prerequisite for product
  delivery** (ER-008). It **blocks** any WP that must record a decision; it does **not** block
  ANALYSIS or DESIGN work.
* **Regression evidence.** A policy-valid `NEEDS_INPUT` record declaring explicit user authority is
  published, admitted, drives a clarification, and the run resumes — with **no** key outside the
  closed set and **no** validation relaxed.
* **Disposition vs the prior ANALYSIS.** The prior conclusion "**blocks nothing** and should not be
  bundled into it" (prior §12) is **WITHDRAWN**. It was true only of OS-53's *code* packages; it is
  false of **product delivery**, which D2 ties to a working decision-first path.

### BUG-B — Standalone Gate A categorical independence enforcement gap

* **Evidence (사실).** `validate_effective_identity` has exactly two production call sites —
  `skill_policy.py:590` (the Coordinator door) and `launcher.py:3018` inside `orca_run_routing`, which
  only `build_orca_adapter` calls. A standalone launch constructs **no `RunRouting`**, so Gate A is
  never reached. The rule is declared categorical "on both runtimes, at every schema version"
  (`agent_profile.py:1200-1204`), and `launcher.py:3011-3014` states "Every validation the
  Coordinator's door applies must also land here or the shipped launcher becomes a weaker entrance
  into the same runtime."
* **Affected runtime/host.** The **currently shipped** standalone path, every host.
* **Protection impact.** A MEDIUM/HIGH single-profile standalone run is dispatched today although the
  repository's own rule evaluates it to `ADMISSION_REFUSED` / `WORKER_REVIEWER_MUST_DIFFER`
  (`:1283-1286`, same command + no model on either side).
* **Overlap.** OS-49 defined the rule; OS-53 WP-4a/WP-4b install the call sites.
* **Owner / priority / release dependency.** OS-53 (or its own ticket); **MAJOR**; **release-blocking
  for Internal A**.
* **Regression evidence.** Both doors return the **same verdict for the same input**, asserted;
  a same-command same/no-model MEDIUM/HIGH pair is refused **before any spawn**; LOW-risk no-review
  semantics unchanged.

### BUG-C — Standalone prompt / artifact / correction-context inconsistency

* **Evidence (사실).** Three defects in one prompt: (i) `dispatch_context` hard-codes
  `drill_down=(str(PROJECT_ROOT),)` (`orca_runtime_harness.py:1822`) while `--project-root` reaches
  only the quality-profile resolution (`launcher.py:2222-2228`); (ii) the prompt names `WORKER.md` /
  `REVIEW.md` "in the working directory" (`launcher.py:2259,2268,2278`) while the **same prompt's**
  artifact contract names `artifacts/runs/<run_id>/<PHASE>.md` (`task_context.py:297-336` →
  `artifact_identity.py:127-160`), and nothing in production reads either file; (iii)
  `build_standalone_prompt_composer` never passes `findings=` / `evidence=` (`launcher.py:2238-2245`),
  so a standalone **content correction** receives no structured reviewer findings and no
  `approved_baseline`.
* **Affected runtime/host.** The shipped standalone path.
* **Protection impact.** The bounded correction loop is driven by prose instead of data, and a
  reviewer can be pointed at the wrong tree.
* **Overlap.** None; these exist with or without OS-53.
* **Owner / priority / release dependency.** OS-53 WP-2/WP-3; **MAJOR**; **release-blocking for
  Internal A** (MUST-2/3/4/5).
* **Regression evidence.** A correction prompt containing the reviewer's structured findings; exactly
  **one** artifact contract in the prompt; `drill_down == --project-root`; a FINAL_REVIEWER prompt
  distinct from a PHASE_REVIEWER prompt.

### BUG-D — Standalone FAR contract and provenance gap

* **Evidence (사실).** `write_final_review_audit_record` (`run_logging.py:3145-3205`) defaults
  `capture=True` (`:3168`); with `capture=False` the stored Task Spec, the delivery evidence **and the
  repository state** are all replaced by `CAPTURE_DISABLED_ERROR` (`:1103`, `:3196-3201`, `:3244` —
  `_capture_repository_state()` at `:1619-1637` is `capture`-gated too). The only CLI path is
  `--no-capture` (`:3889` → `:4040`). The Skill's `## Final Result` template additionally requires an
  `## Orca Orchestration State` section (`SKILL.md:2264`).
* **Affected runtime/host.** Every standalone FAR.
* **Protection impact.** A standalone FAR audit record is producible but carries **no provenance**:
  no delivered Task Spec, no delivery evidence, and — a point the prior analysis did not record — **no
  reviewed baseline/commit digest**, which ER-004 explicitly requires.
* **Overlap.** Partly the prior U4; the record **schema** is reusable (it already carries
  `reviewer_requested_model` / `reviewer_resolved_model` / `reviewer_model_state` /
  `reviewer_model_request_method` / `reviewer_model_request_evidence`, `:3157-3163`). The **producer**
  is missing.
* **Owner / priority / release dependency.** OS-53 WP-16; **MAJOR**; **release-blocking for Product
  RC**.
* **Regression evidence.** The WP-16 row of §2, including the verifiable relationship between the
  retained redacted input and the original payload, and redaction preserved **simultaneously** with
  integrity. **Orca receipts are not standalone evidence.**

### BUG-E — Coordinator ledger writer misuse / append-only violation

*(Root cause and affected surface **REVISED in iteration 2**, review finding F-004. The full
four-layer trace is `evidence/12-r1-publication-paths.md`.)*

* **The misconduct — UNCHANGED, directly evidenced.** **사실** The withdrawn record
  (`run_cbeaf0ab09ba/evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json`:
  22 keys, **no `verifies`**, `sequence` 1) and the republished record
  (`run_cbeaf0ab09ba/decision_ledger/000001/record.json`: 23 keys, `verifies: null`, `sequence` 1,
  **byte-identical `grounds`**) show a published record moved out of `decision_ledger/` and the same
  sequence republished, disclosed by the Coordinator itself at
  `run_cbeaf0ab09ba/ORCHESTRATOR_LOG.md:5`. No reading of the append-only contract permits it.
* **The terminal-by-construction consequence — UNCHANGED, and independent of the caller question.**
  **사실** `admit_head` validates **every** record, not only the head (`decision_gate.py:986-988`),
  then requires a gapless `0..n-1` (`:989-994`, A4-iv); `read_decision_ledger` **surfaces** a malformed
  published record rather than dropping it (`run_logging.py:2278-2293`). **추론** So a malformed
  published record makes every later `admit_head` refuse permanently, and neither a new record at a
  higher sequence nor a deletion cures it.
* **WITHDRAWN — the universal structural claim.** Iteration 1 asserted *"no validate-before-publish
  path"* and publication *"unvalidated by construction"* from the low-level writer alone. **사실** The
  standard runtime caller `OrcaRuntimeHarness._judge_settlement`
  (`scripts/orca_runtime_harness.py:7800-7865`, appending at `:7951`) calls
  `decision_gate.parse_gate_result` — which itself calls `validate_gate_record`, enforcing the closed
  field set and the OS-28 policy (`decision_gate.py:756-790`, `:594-610`) — and then
  `decision_contract.mechanics_identity_defects` (`:7845-7851`), **before** the append. Both claims are
  withdrawn.
* **WITHDRAWN — the contradiction of the prior disclosure.** **사실** The harness **does** stamp
  `verifies`: `record.update({... "verifies": record.get("verifies") ...})` at
  `orca_runtime_harness.py:7931` creates the key, valued `None` when the agent omitted it. Iteration 1
  called the disclosure's *"the harness stamps it; I did not"* unsupported on the strength of the
  writer; measured against the harness it is **accurate**.
* **RESOLVED — a non-manual B2 publisher exists.** **사실** Enumerating every non-test caller of
  `append_decision_ledger_record` across `scripts/` and `orca-worker-reviewer-orchestration/tools/`
  yields exactly three: `run_logging.open_decision_ledger:2418` (B1 run-entry, composed from the
  module's own template), `orca_runtime_harness._judge_settlement:7951` (**B2/B3**, prevalidating), and
  `e2e_harness.py:1052` (an evidence harness, not a shipped Coordinator path). Iteration 1's U15 is
  closed.
* **Root cause — NARROWED to two claims, both traced.**
  **(iii) No post-stamp re-validation.** **사실** After the harness stamps its twelve fields
  (`:7921-7946`) there is **no second `validate_ledger_record`** before the append. Neither
  prevalidation step requires `verifies` — it is a *mechanics* field, outside
  `REQUIRED_LEDGER_RECORD_FIELDS`, and `_mechanics_form_defects` checks only
  `ledger_schema_version`, `boundary`, `source` and `role` (`decision_contract.py:652-663`). So the
  as-published shape is guaranteed by the **completeness of the stamping set**, not by a check.
  **추론** At HEAD the stamping set does cover every mechanics field, so this is a **robustness gap,
  not a live defect**, and it is stated as such.
  **(iv) No CLI publication verb for the decision ledger — the real gap.** **사실**
  `run_logging.py`'s CLI exposes nine subcommands (`:3813-3975`): `orchestrator-event`,
  `timing-event`, `timing-dispatch-start`, the three `final-review-audit-*`,
  `coordinator-audit-write`, `coordinator-audit-read`, `run-status`.
  `grep -cE 'add_parser\(\s*"decision'` returns **0**. **사실** `SKILL.md:3127-3128` explicitly
  addresses a Coordinator *driving orchestration through the CLI* and names
  `coordinator-audit-write` / `coordinator-audit-read` for the coordinator audit — and **no equivalent
  for the decision ledger**, because none exists. **추론** The decision ledger is the only one of the
  module's three append-only record families with no CLI publication verb, so an LLM Coordinator
  outside the Python harness has **no supported publication path** for a B2/B3 record and must
  hand-compose one — with neither layer (ii)'s prevalidation nor layer (iii)'s stamping. That is the
  path the prior Coordinator used, in its own words (*"my first manual transcription into
  decision_ledger/000001"*).
* **Affected runtime/host — NARROWED.** Not "every run on either runtime". It is: **(a)** any
  Coordinator publishing a boundary record **outside** `OrcaRuntimeHarness._judge_settlement` — i.e.
  the CLI-driven Coordinator `SKILL.md:3127` contemplates, on either runtime; plus **(b)** the
  post-stamp robustness gap on the harness path itself. Runs driven entirely by the Python harness are
  **not** affected by (a).
* **Root-cause confidence.** The misconduct and the terminal-by-construction consequence are
  **directly evidenced**. Gap (iv) is **directly evidenced** (an absent CLI verb and a Skill section
  that routes around it). Gap (iii) is **directly evidenced as a structure** but carries **no
  demonstrated failure** at HEAD. **미검증:** whether a documented escalation procedure for an
  already-poisoned ledger existed — none was located in `SKILL.md`, and a failed grep is not proof of
  absence.
* **Protection impact.** The append-only, fail-closed provenance contract. Note the direction: the
  reader and the gate behaved **correctly** — they refused. What is missing is a supported way for a
  CLI-driven Coordinator to *get it right before publishing*, and a defined way to *escalate after*.
* **Overlap.** Shares a surface with BUG-A (both are closed-schema/record-validity failures reaching
  the same gate) but is a distinct defect.
* **Owner / priority / release dependency.** New ticket; **MAJOR**; **release-blocking for Product
  RC** (truthful release). **Priority rationale, revised:** it rests on gap (iv) — a missing supported
  publication path for the Coordinator the shipped Skill describes — **not** on a universal absence of
  validation, which iteration 1 wrongly asserted and which §2 of the evidence file disproves.
  Deterministic safeguards remain **separate bug work, not new code in this run**.
* **Regression evidence.** A CLI-driven Coordinator has a **supported** publication path that
  validates the fully stamped record **before** publication and refuses without writing; the harness
  path re-validates after stamping; a malformed published record terminates its run through a
  **defined escalation** rather than through a move; no published sequence is ever reused; and all of
  it is asserted **without** weakening A4 or the closed field set.
* **This run's mitigation, scoped.** `artifacts/runs/run_90b683d9214e/coordinator/publish_gate_record.py`
  — the helper the current Coordinator uses — does `parse_gate_result` → `validate_gate_record` →
  harness-equivalent stamping → **`validate_ledger_record` on the fully stamped record** → append →
  `admit_head`, exiting 2 without publishing on a validation refusal and exiting 3 without mutating on
  an `admit_head` refusal. **추론** It closes (iii) and (iv) **for this run only**. It is an untracked,
  run-scoped artifact: not production code, not shipped in either Skill, covered by no test or CI job,
  and **not evidence that the product has such a path**.

### BUG-F — Agent-facing home-directory disclosure

* **Evidence (사실).** 11 prior task specs, 1 occurrence each (independently counted here). 0
  occurrences in this run's 2 task specs — so the required action is being applied.
* **Affected runtime/host.** Coordinator-authored agent-facing artifacts, every host.
* **Protection impact.** Artifact hygiene (G4). No capability token, credential or API key was found
  in either run's specs.
* **Overlap.** None; not an OS-47 item.
* **Owner / priority / release dependency.** New ticket; **MINOR**; **CONDITIONAL** for Product RC
  (hygiene of shipped/retained artifacts). Canonical execution/worktree and ownership identities must
  be preserved internally; redaction must **never** alter actual target identity, and a sanitized copy
  must preserve its integrity links.
* **Regression evidence.** A pre-dispatch inspection of every agent-facing input, using supported
  mechanisms, shows no real home name, credential, capability token or unnecessary personal data —
  **and no production validator is added during this analysis**.
* **Cause classification.** Structural gap (no pre-dispatch check exists at HEAD) with a conduct
  trigger. Lessons in model memory are **not** proof of enforcement.
