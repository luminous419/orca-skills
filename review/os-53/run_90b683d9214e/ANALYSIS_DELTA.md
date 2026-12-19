# ANALYSIS_DELTA.md — run_90b683d9214e

What this revision changed relative to `artifacts/runs/run_cbeaf0ab09ba/ANALYSIS.md`
(sha256 `b62f31f2…1094b8`), and why. Concise and cross-referenced; the reasoning lives in
`ANALYSIS.md`, not here. Baseline `main` @ `bd49055` for both runs.

Dispositions: **REUSED** (carried unchanged, still correct) · **REVALIDATED** (re-verified at HEAD this
run) · **REVISED** (changed by new evidence or by D1–D4) · **WITHDRAWN** (no longer asserted) ·
**UNVERIFIED** (asserted by neither run).

---

## 1. ER-001 … ER-008 dispositions

### ER-001 — Product delivery scope (D2) — **REVISED**

| old claim | old location | new disposition |
|---|---|---|
| "WP-0..WP-11 (including WP-4a and WP-4b) is a **complete, compliant independent product**" | prior §12 release cut, §14 | **REVISED.** It is **Internal A**, an internal milestone. D2 makes OS-52 catalog + verified model/effort integration **mandatory** for product delivery. |
| "the cut is between [WP-11 and WP-12], not between 'single profile' and 'role aware'" | prior §12 | **REUSED** as to *where* the cut falls; **REVISED** as to what the first side *is*. |
| "OS-53 can start, and can **ship**, before OS-52 exists" | prior §11 | **WITHDRAWN.** It may *start* and may reach Internal A; it may not **ship** as a product. |
| cross-command `claude`+`codex` admissible with no model verification | prior §7.3a | **REVALIDATED** (`agent_profile.py:1276-1277`) — and newly **bounded**: it proves routing, never the model-token interface (`INSTALL.md:31-35`; `DRIVER_KINDS` names commands). |
| release cut shape | prior §12, §13 | **REVISED** into three gates: **Internal A / Internal B / Product RC** — `ANALYSIS.md` §11, §13; `DEPENDENCY_MATRIX.md` §1. |

New: **WP-14, WP-15** (OS-52: configuration resolution; verified model+effort execution), **WP-16**
(standalone FAR audit producer), **WP-17** (release-blocking safety subset).

### ER-002 — Immutable routing and policy binding — **REVISED**

| old claim | old location | new disposition |
|---|---|---|
| "the seam between them is **one injected object with one method**" at `session_for` | prior §1, §5.3, §11 | **REUSED** as the *resolution* seam — and **REVISED** as a sufficiency claim: a resolver alone binds nothing. §5.2 now separates **six** layers (routing snapshot / effective resolution / per-dispatch binding / actual session identity / requested configuration / observed identity+effort). |
| "the thirteen call paths" (table header), 14 rows | prior §5.2 | **REVISED** — the count was internally inconsistent (13 in the heading, 14 rows). This revision states **14 paths** and adds the request's named ones that the old table folded or omitted: **fresh FAR**, **downstream revalidation**, **preflight**, **reuse/adoption**, **migration**, **journal/authority binding**. |
| OS-14 launch lease is "designed for the **Orca** adapter seam" and is a candidate "investigated, NOT adopted" | prior §7.4 row 4 | **REVISED.** True as to *scope*; **incomplete as to the baseline**. `bd49055` is the merge of PR #40, so the launch lease, its three driver-local refusal names, revocation, round-scoped target disposal (`orca_runtime_harness.py:1008-1200,1256-1300`), `routing_binding()` (`:3704`) and **`agent_profile.driver_type_id`** (`:1422-1450`) are **already in the tree the prior analysis measured**. `orca_run_routing` already calls `driver_type_id` on the Orca door (`launcher.py:3018-3034`). WP-5 now reuses these rather than inventing a parallel mechanism. |
| §6.3(6) "same `project_root` does not prove unchanged policy" → verdict **SOUND** | prior §6.3(6) | **REVISED to PARTIALLY SOUND, then NARROWED in iteration 2** (review finding F-002; probe `evidence/11-composition-record-probe.py`). Three categories, kept apart: **(a) stored scalar/mapping inputs are BOUND** — `objective`, `requested_phases`, `risk`, the absolute `project_root` and the **complete `role_instructions` mapping including its text** are in the record (`launcher.py:1552-1577`), inside the digest over its whole canonical serialisation (`:1585-1592`), archived write-once (`:1607-1635`), **verified against the bound digest** with a typed refusal for a mismatch (`:1660-1684`) and reconstructed from those same values (`:1688-1702`); the probe confirms the digest moves with the role text, risk and phases, and that a tampered archive is refused by name. **(b) external document/code content is NOT content-bound** — only the ROOT PATH is: `resolve_quality_profile(root)` re-reads the quality-profile document on every composer build including the recovery rebuild (`:2221-2223`), and `SKILL_MD_PATH` / `REVIEWER_VERDICT_CONTRACT` resolve at harness import (`orca_runtime_harness.py:169-170`) with `resolve_policy()` per render. **(c) resolved projections are RECOMPUTED** per render and stored nowhere. So the gap is exactly (b) plus what (c) derives from it: a **changed-but-valid** external document is applied silently, while an **invalid** profile is refused pre-dispatch (`INVALID_QUALITY_PROFILE`, `:2224-2229`). **WITHDRAWN:** iteration 1's grouping of (a) with (b) and its claim that risk, phases and role-instruction text are unpinned. See `ANALYSIS.md` §1, §6.3(6). |
| `role_key -> profile_digest` resolver + one `routing_digest` | prior §5.4 A | **REUSED as a proposal**, **REVISED in scope**: it must also cover correction/repair/revalidation resolving the **recorded historical** profile (not a mutable default), fresh-FAR as its own resolution, and v1/v2/single-profile record compatibility with **refusal** of unsupported recovery and **no forced migration**. |

### ER-003 — Model/effort verification vs pair independence — **REVISED (scope widened)**

| old claim | old location | new disposition |
|---|---|---|
| Gate A stage 1 = `validate_effective_identity` **whole**, capability precondition **before** the admission rule | prior §7.3b, §8.3 MUST-6, §14 AC-11 | **REVALIDATED at HEAD**: `agent_profile.py:1530-1564` (precondition), `:1566+` (rule); `:1345-1369` grants the capability iff `select_and_verify` is callable; no production driver supplies it. **REUSED unchanged.** |
| the two-stage timing derivation (`independent` at `:1276-1277` **and** `:1291-1298`; `refused` in four places) | prior §7.3b | **REVALIDATED** line by line. **REUSED.** |
| WP-13 scope = "**same-command two-model pairs only**" | prior §12 WP-13 | **REVISED — this is the correction the request names.** Verification applies to **all materialized model/effort selections**: explicit or configured, cross-command **and** same-command, phase **and** final-reviewer roles, fresh / reused / recovered sessions. A different command satisfies the categorical **independence** rule but is **not** proof of the actual requested model or effort. |
| "effort is never independence evidence" | prior §7.4 | **REUSED, unchanged and reaffirmed** (`agent_profile.py:186-191`). Effort-only differences never establish distinct models. |
| the four candidates investigated, not adopted | prior §7.4 | **REUSED**, with row 4 corrected per ER-002 above. |
| the independence rule itself | — | **UNCHANGED — and unchangeable here.** Altering it requires user approval; this revision proposes no change to it. |

New in ER-003: a **fail-closed delivery barrier** bound to the **actual execution target**, and the
explicit separation of *requested launch arguments* / *CLI-reported identity* / *applied model+effort*
/ *independent evidence* extended from the Orca path's vocabulary to every standalone selection.
Bounded experiment specifications are in `ANALYSIS.md` §15; **no model probe was run**.

### ER-004 — Standalone FAR audit/provenance — **REVISED (sharpened)**

| old claim | old location | new disposition |
|---|---|---|
| U4 "partly resolved": the writer is Orca-free, the Orca contact is a flag-gated capture, so the record **is** writable on a standalone run | prior §15 U4 | **REVALIDATED as to mechanism** and **REVISED as to conclusion**: writable ≠ provenance. `capture=False` is **not valid provenance by itself**. |
| "it is `input.md` / the delivery evidence specifically — not the record — that is Orca-bound" | prior §15 U4 | **REVISED — incomplete.** `_capture_repository_state()` (`run_logging.py:1619-1637`) is **also** `capture`-gated (`:3244`), so a `--no-capture` record loses the **reviewed baseline/commit digest** too — a binding ER-004 explicitly requires. |
| the model-provenance **record shape** already exists | prior §15 U4 | **REUSED** (`run_logging.py:3157-3163`). The **producer** is what is missing. |
| no plan for a standalone audit producer | — | **NEW: WP-16**, release-blocking for Product RC, with the full binding list. **No implementation.** |

### ER-005 — Installed-Skill E2E and release criteria — **REVISED (expanded)**

| old claim | old location | new disposition |
|---|---|---|
| WP-11 = one Orca-free E2E through the shipped entrypoint | prior §12 WP-11 | **REVISED** into **five evidence layers A–E** (`DEPENDENCY_MATRIX.md` §3). **A/B and historical R10 cannot satisfy C/D** — the prior analysis said this of R10 (prior §3.3) and is **REUSED**; it is now also said of A/B. |
| R10 ≠ entrypoint E2E | prior §3.3, N-002 | **REUSED, unchanged.** |
| host scope: Claude Code on macOS/Linux evidence-supported; Codex-as-host 미검증 | prior §9.4, U6 | **REUSED and REVALIDATED.** Codex as **driver** ≠ Codex as **Coordinator host**. No Windows, no additional host claimed. |
| RC coverage criteria | — | **NEW and explicit**: clean no-Orca POSIX host, install outside the checkout, no manual state/profile JSON or runtime flag, mixed-provider dispatch, default/partial/explicit + phase/final routing, a verified same-command distinct-model pair, defect→FAIL→correction→PASS, fresh FAR, clarification→pause→resume, negative tests, legacy compatibility, **six CI jobs on the final reviewed SHA**, **post-merge main CI on the actual merge SHA**. |

### ER-006 — Packaging (D3 = P2) — **REVISED**

| old claim | old location | new disposition |
|---|---|---|
| "P1 is the only option that changes no stated project policy"; recommended | prior §9.3, §16 D3 | **WITHDRAWN.** D3 selects **P2** and says **do not default to a third committed mirror**. |
| "P2 is blocked by `release_manifest.release_files:152-154` raising on symlinks" | prior §9.3, §16 D3 | **REVISED — correct fact, wrong consequence.** The refusal is `if path.is_symlink(): raise PackageError` at **`scripts/release_manifest.py:158-159`** (the prior line range was off by ~6 and named the enclosing function). It forbids a **symlink**, not a generated **real file**. D3's build-time real-file copy is unaffected. |
| "P3 breaks standard-library-only and the `cp -R` install model" | prior §9.3 | **REUSED as a fact**, **REVISED as a framing**: a Python packaging format is not *inherently* a third-party runtime dependency. Moot either way — D3 does not approve the conversion. |
| D3 as an open user decision | prior §16 D3 | **WITHDRAWN** — decided. |
| the generator's own requirements | — | **NEW: WP-6** = per-Skill manifest + import closure, **source→package digest map**, deterministic generation, normalized archive metadata, stale/missing/unexpected detection, generated-artifact reviewability, CI validation of **both** source and distributions, legacy direct-copy install preserved, and a standalone distribution requiring **no** Orca import, legacy Skill or repository source. **No builder and no generated file was implemented.** |

### ER-007 — Configuration-driven default routing (D4) — **REVISED**

| old claim | old location | new disposition |
|---|---|---|
| D4 "how is the DEFAULT cross-command pair chosen?" with options (a)/(b)/(c) | prior §16 D4 | **WITHDRAWN as a user decision** (D4 decides it) and **REVISED into a design finding**. |
| the existing Skill defaults to `claude-glm`/`claude-gemma` (`SKILL.md:138-139`) | prior §16 D4 | **REVALIDATED** (`SKILL.md:136-142`) — and it is exactly the **hard-coded pair** D4 forbids in the new product. |
| per-role resolution order | prior §11 OS-52 item 3 | **REVALIDATED** against `.orca/agent-profiles.example.yaml:22-31`: phase worker `explicit worker=` > `phases.<phase>.worker` > `defaults.worker`; phase reviewer likewise; **final reviewer `final_review.reviewer` > explicit `reviewer=` > `defaults.reviewer`** — a *different* order, deliberately, and D4 requires it stay **separate** from generic phase selection. |
| whole-definition selection, no cross-source field merging | — | **NEW 사실, not in the prior analysis**: `discover_agent_profiles` (`agent_profile.py:789-795`) and `select_agent_profile` (`:816-830`) take the project-local definition **whole** and discard the user-global one entirely — "not consulted for fields the winner happens to omit". D4's requirement is **already satisfied** at this layer. |
| **the schema gap** | — | **NEW 사실, and the core ER-007 finding**: `DOCUMENT_KEYS = ("version","profiles")` and `PROFILE_KEYS = ("defaults","phases","final_review")` (`agent_profile.py:94-95`) contain **no `default_profile` key at any level**. D4's required precedence *"explicit named profile > project `default_profile` > user `default_profile` > documented compatibility"* has **no schema representation today**; `select_agent_profile(None)` returns `SELECTION_OMITTED` and reads **neither** source file (`:803-805`). This is a **closed-schema extension** (WP-14), owned by OS-52, consumed by OS-53. |
| legacy confinement | — | **NEW**: `agent_profile.py:1550-1551`'s early return for a legacy (profile-omitted) routing means the legacy behaviour must stay reachable **only** from the explicitly supported legacy path and must not become the new entrypoint's fallback. |

### ER-008 — Baseline health and release safety — **REVISED**

| old claim | old location | new disposition |
|---|---|---|
| the Decision Policy/Gate bug "**blocks nothing** and should not be bundled into it" | prior §12 | **WITHDRAWN.** True of OS-53's *code* packages; false of **product delivery**. D2 ties delivery to a working decision-first path, and the mismatch makes a policy-valid record **unpublishable**. Now **BUG-A, a P0 safety prerequisite**. |
| the mismatch itself (40 closed members; `explicit_user_authority` absent) | prior §1, §15 | **REVALIDATED with a corrected derivation**: the closed set is the union of 13 required (`decision_gate.py:142-156`) + 6 mechanics (`:157-164`) + 21 contract-evidence (`:167-188`) fields; `explicit_user_authority` is in none. The prior "40 members" figure was obtained by probe and is **not re-measured** here — the structural statement replaces it. |
| OS-51 gates merges and nothing else | prior §12 | **REUSED**, and sharpened: analysis/design may proceed on a red baseline; **merge/release may never claim waived safety or CI completion**. Not reproduced or re-run. |
| OS-46/OS-47 "cannot be scoped from this repository" (U1) | prior §15 U1, N-001 | **REUSED and REVALIDATED** (zero tracked hits at HEAD) — but **no longer a reason not to classify**: ORIGINAL_REQUEST §5 supplies the item lists, so `DEPENDENCY_MATRIX.md` §4/§5 classify each against source, labelling UNVERIFIED where source does not answer. |
| OS-46 W1–W5, OS-47 47-1..47-9 | — | **NEW classification in iteration 1, materially CORRECTED in iteration 2** (review findings F-001, F-003) — `DEPENDENCY_MATRIX.md` §4, §5. **THREE items are CONFIRMED OUTSTANDING / RELEASE-BLOCKING**, each reclassified from direct implementation evidence: **47-5** (`standalone_identity.py:233-235` validates pid/pgid/sid as `int` only, no positivity check; the requirement lives downstream in `identity_complete`, `:302-312`); **47-4** — *iteration 1's RESOLVED / SAFE DEFERRED is WITHDRAWN* — a probe of the production function returns `ready` for a valid ready quorum with `deadline_expired=True` (`standalone_lifecycle.py:1069-1077`), and the caller `await_ready` returns READY without re-checking the clock and writes the deadline journal row on the non-ready branch alone (`standalone_runtime.py:3435-3451`) — `evidence/10-47-4-deadline-probe.py`; **47-2** — *iteration 1's RESOLVED-for-the-wrong-artifact is WITHDRAWN* — the real migration NDJSON is `standalone/profile_migrations.ndjson` (`launcher.py:1704-1710`) and its reader discards the valid prefix and cannot distinguish a torn tail from mid-file corruption (`:1713-1741`), the defect its sibling reader had fixed in round-10 item 3 — `evidence/13-47-2-migration-ndjson-probe.py`. **47-8 → RELEASE-BLOCKING UNVERIFIED** — *SAFE DEFERRED WITHDRAWN* — surface, producer and live call path established, readiness acceptance impossible and the `may_stop` grant unreachable, but refusal classification over a truncated preview untraced (`evidence/15-47-8-preview-surface-trace.md`). **SAFE DEFERRED now applies to 47-1 and 47-9 only**, both RESOLVED with direct call-path evidence. |

---

## 2. Reused / revised / withdrawn / unverified conclusions — the short list

**REUSED unchanged (not re-measured; historical evidence at the same baseline):** the 53-row
inventory and its class totals; 9 class-1 rows ⇒ **5 distinct mechanisms** M1–M5; the three import
closures (55 / 14 / 54 modules); 14 `ORCA_*` fixed-key reads of 9 names with the tool's residual blind
spots enumerated; byte-identical `tools/` mirror; `standalone_env` as an anti-dependency; the §4
reuse/adapt matrix verdicts; `ports.py` digest locks need no change; R10 ≠ entrypoint E2E; effort is
never independence evidence; the four unadopted candidates; host scope.

**REVALIDATED by direct re-read at HEAD this run:** Gate A's capability precondition and the whole
admission rule; the two-stage timing derivation; the two production call sites of
`validate_effective_identity` and the absence of a standalone one; `DRIVER_KINDS`; the three prompt
defects; the final-review audit capture gating; `SKILL_NAMES` / `SKILL_DIRS`; the symlink refusal; the
six-job CI matrix; the Orca mandate and `ORCA_ORCHESTRATION_UNAVAILABLE`; `standalone` count 0/0/0;
zero tracked `OS-46`/`OS-47` hits; the ledger writer/reader/gate contract.

**REVISED:** ER-001 release cut; ER-002 sufficiency, path count and OS-14 baseline reading; ER-002
§6.3(6) SOUND → PARTIALLY SOUND **and then NARROWED to the (b) external-document inputs (iteration 2,
F-002)**; ER-003 WP-13 scope; ER-004 provenance conclusion and the repository-state loss; ER-005
WP-11 → five layers; ER-006 P1 → P2 and the symlink consequence; ER-007 D4 → design finding + schema
gap; ER-008 BUG-A severity **and the OS-47 reclassification of 47-2, 47-4 and 47-8 (iteration 2,
F-001/F-003)**; **R1/BUG-E root cause and affected surface (iteration 2, F-004)**.

**WITHDRAWN:** "a complete, compliant independent product" for Internal A; "OS-53 can ship before
OS-52"; "P1 recommended"; "P2 is blocked by the symlink rule"; "the Decision Gate bug blocks nothing";
§16 D2/D3/D4 as open user decisions (all four D's are decided). **Added in iteration 2:** "risk,
phases and role-instruction text are not pinned" (F-002 — they are stored, digested, archived,
verified and reconstructed); "47-4 RESOLVED / SAFE DEFERRED" (F-001 — a probe returns `ready` past the
deadline); "47-2 RESOLVED for the authority-upgrade NDJSON" (F-003 — wrong artifact; the real
migration log lacks the protection); "47-8 SAFE DEFERRED" (F-003); "no validate-before-publish path"
and "publication is unvalidated by construction" (F-004 — the production caller prevalidates); and
"the prior disclosure's stated cause is unsupported" (F-004 — the harness does stamp `verifies`).

**UNVERIFIED (carried, not resolved):** U1 (OS-46/47 absent from tracked source) · U2 (installed CLIs'
model/effort acceptance) · U3 (authority-upgrade mechanism generalises to a routing digest) ·
U4-residual (what a standalone `input.md` should contain; whether the redaction contract transfers) ·
U5 (whether `message.model` reflects the **applied** model) · U6 (Codex as Coordinator host) · U7 (the
six-job matrix at this baseline) · U8 (validator checks with a third Skill) — **plus new**: U9
(whether `identity_complete` fences every consumer of a non-positive pid), U10 (47-6 bounded reap on
every post-EOF path), U11 (47-3 interrupt refusal on a settled dispatch), U12 (47-7 flag-check-before-
spawn ordering). **CLOSED in iteration 2:** U13 (the artifact is
`standalone/profile_migrations.ndjson`, and its reader lacks the protection), U14 (the `screen_preview`
surface, producer and live call path are established) and U15 (a non-manual B2 publisher exists —
`_judge_settlement:7951`, which prevalidates). **NEW in iteration 2:** U16 (whether a structured record
cut by the preview's 2000-unit truncation is non-classifiable on the refusal path) and U17 (whether a
documented escalation exists for an already-poisoned ledger). **가설** H1 (a cross-command Internal A can be
built and honestly described before OS-52) and H2 (`ports.py` digest locks survive) are **REUSED**,
with H1 **restated** so it claims an internal milestone, never a product release.

---

## 3. Changed work packages and acceptance criteria

| change | WP | AC |
|---|---|---|
| release cut → three gates | WP-11 re-gated to Product RC | **AC-12 (new)** |
| verification covers all materialized selections | **WP-13 scope revised** | **AC-11 extended**, **AC-13 (new)** |
| configuration resolution + default-profile schema key | **WP-14 (new)**, WP-9 revised | **AC-14 (new)** |
| verified model+effort execution | **WP-15 (new)** | **AC-13 (new)** |
| standalone FAR audit producer | **WP-16 (new)** | **AC-15 (new)** |
| release-blocking safety subset incl. BUG-A as P0 | **WP-17 (new)**, WP-0 unchanged | **AC-16 (new)** |
| P2 build generator | **WP-6 revised** | **AC-7 extended** |
| routing/policy binding across 14 paths, six layers, OS-14 reuse | **WP-5 revised** | **AC-4 extended** |
| layered E2E A–E + RC coverage | **WP-11 revised** | **AC-12 (new)** |

Retained unchanged: **WP-0, WP-1, WP-2, WP-3, WP-4, WP-4a, WP-4b, WP-7, WP-8, WP-10, WP-12**.
No WP id was renumbered; every new package takes the next free id.

---

## 4. Citation corrections (same baseline, same facts, moved or mis-cited lines)

| what | prior citation | this run's citation |
|---|---|---|
| symlink refusal in the release builder | `release_manifest.release_files:152-154` | **`scripts/release_manifest.py:158-159`** (`release_files` begins at `:150`) |
| `drill_down` hard-coding | `orca_runtime_harness.py:1821` | **`:1822`** |
| categorical-rule declaration | `agent_profile.py:1200-1207` | **`:1200-1204`** |
| Gate A capability precondition | `agent_profile.py:1553-1564` | **`:1553-1564`** — confirmed exact |
| the closed ledger field set | "40 members" (probe) | **structural**: `decision_gate.py:142-156` + `:157-164` + `:167-188` |
| the ledger writer's stamping | implied "the harness stamps `verifies`" (prior-run Coordinator disclosure, not the prior ANALYSIS) | **`run_logging.py:2324-2325` stamps `sequence` and `ledger_schema_version` only** |
| the prior §5.2 table | "the thirteen call paths" heading over 14 rows | **14 paths**, stated consistently |
| 47-2's artifact | `launcher.py:928-968`, the authority-upgrade log | **`launcher.py:1704-1710` / `:1713-1741`** — `standalone/profile_migrations.ndjson`, a different artifact (iteration 2, F-003) |
| the authority-upgrade reader | `read_authority_upgrades` | **`read_authority_upgrade_records` (`:921-968`)** — `read_authority_upgrades` is a different function at `:1041` (iteration 2) |
| 47-4's decisive code | `standalone_lifecycle.py:52-67`, `:211-222` (vocabulary) | **`:1069-1077`** plus **`standalone_runtime.py:3435-3451`** (iteration 2, F-001) |
| the ledger publication path | `run_logging.py:2299-2338` (the writer alone) | **`orca_runtime_harness.py:7800-7865`, `:7921-7951`** — the prevalidating production caller (iteration 2, F-004) |

---

## 5. A1–A8 coverage (prior ORIGINAL_REQUEST §5)

| req | subject | status | where |
|---|---|---|---|
| **A1** | Orca Dependency Inventory | **unchanged** — reused in full, not re-measured | `ANALYSIS.md` §3; prior `evidence/32-dependency-inventory-v3.md` |
| **A2** | shared engine and policy reuse; no second policy engine | **revalidated** — the reuse/adapt verdicts hold at HEAD; P2 changes *packaging*, not engine reuse | `ANALYSIS.md` §4, §9 |
| **A3** | Prompt / Policy / Artifact contract | **revised** — §6.3(6) SOUND → PARTIALLY SOUND and, in iteration 2, **narrowed to the (b) external-document inputs** with (a) shown BOUND by probe; §6.3(7) sharpened by the repository-state finding; defects (1)–(5) revalidated unchanged | `ANALYSIS.md` §6; `evidence/11-` |
| **A4** | Standalone Multi-Agent Routing | **revised** — 14 paths, six layers, resolver-alone insufficiency, OS-14 mechanism reuse | `ANALYSIS.md` §5 |
| **A5** | OS-52 catalog and model verification | **revised** — verification widened to all materialized selections; boundary restated with no duplicate resolver | `ANALYSIS.md` §7, §11 |
| **A6** | independent operation and recovery | **revised** — MUST-1..6 carried; OS-46 W1–W5 and OS-47 47-1..47-9 classified, and in iteration 2 **47-2, 47-4 reclassified CONFIRMED OUTSTANDING and 47-8 RELEASE-BLOCKING UNVERIFIED** from direct probes | `ANALYSIS.md` §8; `DEPENDENCY_MATRIX.md` §4, §5; `evidence/10-`, `13-`, `15-` |
| **A7** | independent Skill install and packaging | **revised** — P2 chosen; the symlink consequence corrected | `ANALYSIS.md` §9 |
| **A8** | development order and ticket boundary | **revised** — three release gates; four new WPs; BUG-A promoted to P0; OS-14/Orca-upgrade still not prerequisites | `ANALYSIS.md` §12, §13; `DEPENDENCY_MATRIX.md` §2 |
| — | **unresolved across both runs** | U1–U8 carried; U9–U12 added in iteration 1; **U13–U15 closed and U16–U17 added in iteration 2**; D1–D4 are **decided**, not unresolved | `ANALYSIS.md` §15, §16 |

**No A1–A8 requirement is dropped, and no unaffected investigation was redone for coverage alone.**

---

## 6. Retained MUST / U / H items

| item | disposition |
|---|---|
| **MUST-1** pinned LangGraph a hard install/launch prerequisite | **REUSED**, reaffirmed as a verified prerequisite for supported execution **and recovery** |
| **MUST-2** one artifact contract in the prompt | **REUSED** (BUG-C(ii)) |
| **MUST-3** structured findings reach the correction Worker | **REUSED** (BUG-C(iii)) |
| **MUST-4** `drill_down` follows the launch's project root | **REUSED** (BUG-C(i)), citation corrected to `:1822` |
| **MUST-5** the Final Reviewer receives the FAR contract | **REUSED**; FAR instructions and both admission checks stay enforced |
| **MUST-6** the standalone door enforces the categorical rule at **both** stages | **REUSED unchanged** — the load-bearing retained conclusion; **BUG-B** |
| **U1**–**U8** | **REUSED**; U1 revalidated, U4 partly superseded by the ER-004 sharpening, U2/U5 still require approved experiments |
| **H1** | **REUSED, restated**: a cross-command role-aware standalone product can be built, pass layer B and be honestly described before OS-52 — as **Internal A**, never as a product release |
| **H2** | **REUSED** — `ports.py` digest locks survive; read, not re-run against a modified tree |
| DR-9 `post_ready_delivery`, the twelve-case matrix, the fully-green Orca-free terminal status | **REUSED as not established**; retained until appropriate evidence exists |
| turn-boundary / audit protection | **REUSED** — never weakened to avoid an Orca call; the new Skill composes around M3/M4 rather than removing them |
