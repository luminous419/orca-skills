# PROVENANCE_VALIDATION.md — run_90b683d9214e, ANALYSIS iteration 1

Staged, honest observations by the ANALYSIS Worker. Nothing here predicts a phase-Reviewer or
Final-Adversarial-Review outcome; nothing here was altered to make a digest match. Where an
immutability question cannot be settled from what this Worker can observe, it is reported as
**uncertain**, not asserted.

Repository root is written `<REPO>`. No real home path appears in this file.

---

## 1. Identity of this run's request artifact

| property | value |
|---|---|
| path | `<REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md` |
| sha256 (computed by this Worker, read-only) | `f436907fe9acd1db7c47ddba45a5fc4a52ab600a7a1780d3429b773ef7860404` |
| sha256 recorded by the Coordinator before first dispatch | `f436907fe9acd1db7c47ddba45a5fc4a52ab600a7a1780d3429b773ef7860404` (`evidence/coordinator/request-artifact-digest.txt`) |
| match | **yes** |
| length | 390 lines |
| completeness | §1 … §8 all present and readable; §1's D1–D4 table, §4's ER-001–008, §5's OS-46/47/51/52/53 snapshot, §6's WP/BUG list, §7's 16-section contract and §8's report list were each read in full |

**사실** The request artifact is complete and accessible, so the fail-closed branch of §"Execution
instructions for the Coordinator" ("if an agent cannot read it … otherwise fail closed") was **not**
entered. No read-only fallback or integrity-checked substitute input was needed or used.

**추론 — what the digest match establishes, and what it does not.** It establishes that the bytes this
Worker read are the bytes the Coordinator recorded at run open. It does **not** establish that the
file is identical to what the user typed, because this Worker did not witness the user's message —
the request artifact is itself a Coordinator-produced preservation of it. That provenance link is
Coordinator conduct and belongs to the FAR's scope, not to this Worker's observation.

## 2. Prior-run inputs actually read, with digests

Sixteen files, each digested read-only by this Worker; the table is in
`evidence/00-commands-run.md` §B. In summary: the prior `ORIGINAL_REQUEST.md`, `ANALYSIS.md`,
`FINAL_REVIEW.md`, `FINAL_RESULT.md`, all five `REVIEW_ANALYSIS*.md`, and six `evidence/` files
(`00-commands-run.md`, `23-orca-env-reads-v3.md`, `32-dependency-inventory-v3.md`,
`10-import-closure-installed-skill.json`, `import_closure.py`, `env_reads_v2.py`).

**Also read, not separately digested** (read for the R1/R2 review in §4):
`decision_ledger/000000/record.json`, `decision_ledger/000001/record.json`,
`evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json`,
`ORCHESTRATOR_LOG.md` (first 20 lines), and the eleven `TASK_*.md` specs (occurrence counts only).

**사실 — nothing was unreadable.** Every file named in the dispatch's `PREVIOUS RUN` list that this
Worker attempted to read opened and parsed. No file is reported missing or truncated, and no prior
content was invented.

**사실 — files under the prior run that were NOT read**, so that the coverage claim is bounded: the
56 `coordinator_audit/*/record.json` records, `decision_ledger/000002`–`000011`, the
`final_review_audit/attempt1__…/` triple, `TIMING_LOG.md`, `coordinator_session/*.json`, the three
`.json`/`.lock` dotfiles, `evidence/20-orca-cli-strings.md`, `21-orca-env-vars.md`,
`22-orca-env-reads-v2.md`, `30-`/`31-dependency-inventory*.md` (both superseded and banner-marked),
`11-`/`12-import-closure-*.json`, and `env_reads.py` (superseded). Conclusions in `ANALYSIS.md` that
would require them are labelled UNVERIFIED rather than asserted.

## 3. Source baseline and drift check

| check | result |
|---|---|
| `git rev-parse HEAD` | `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` |
| `git rev-parse origin/main` | `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` |
| equal to the baseline stated in the request | **yes** — same baseline as the prior run |
| `git status --porcelain`, tracked | **no tracked change**, at the start and at the end of this dispatch |
| untracked additions | only `artifacts/runs/*` directories and five pre-existing `*_help.txt` files |
| checkout / rebase / merge performed | **none** |

**추론 — the drift branch of §2 was not entered.** Because HEAD equals the stated baseline, no delta
assessment and no revalidation of "affected evidence" was required on baseline grounds. Every
`path:line` citation in `ANALYSIS.md` was nevertheless re-read at HEAD rather than copied from the
prior analysis — several line ranges moved, and the moves are recorded in `ANALYSIS_DELTA.md` §4.

**사실 — one baseline fact the prior analysis did not carry.** `bd49055` is the merge of PR #40
(OS-14 launch-lease foundation, commits `9c54e22`, `4a1c1ae`, `46d8843`). The launch lease, the
durable lease cells, round-scoped target lifetime and `agent_profile.driver_type_id` are therefore
**present in the tree the prior analysis measured**, and the prior analysis treated the OS-14 lease
only as an unadopted candidate (prior §7.4 row 4) without recording that its foundation had landed.
This is a reading gap at an unchanged baseline, not drift. See `ANALYSIS_DELTA.md` ER-002.

## 4. Independent review of the R1 / R2 evidence

This is a review of **what the prior run's own files show**, performed read-only. It is an input to
BUG-E and BUG-F in `DEPENDENCY_MATRIX.md`, not a re-litigation of the prior FAR's verdict, and not a
finding about this run.

### 4.1 R1 — the moved ledger record

*(**REVISED in iteration 2**, review finding F-004. Iteration 1 asserted a repository-wide
structural root cause from the low-level writer without tracing the production caller. The
full four-layer trace is `evidence/12-r1-publication-paths.md`; this section states the
conclusions.)*

**사실 (what the prior run's files show — UNCHANGED).**

* The withdrawn record
  (`evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json`)
  carries **22 keys** and **no `verifies` key**; `sequence` is `1`; `recorded_at` is
  `2026-12-17T15:28:43Z`.
* The published `decision_ledger/000001/record.json` carries **23 keys** including
  `"verifies": null`; `sequence` is `1`; `recorded_at` is `2026-12-17T15:31:21.579992+00:00`.
* Their `grounds` strings are **byte-identical**, so the agent-authored judgement was not
  altered — which matches the Coordinator's disclosure.
* `ORCHESTRATOR_LOG.md:5` (`coordinator_decision`) discloses the move and the republication
  under the same sequence, in the Coordinator's own words, before the dispatch that followed.

**사실 (the contract — UNCHANGED, and independent of the caller question).**

* `verifies` is one of the six **ledger-mechanics** fields (`scripts/decision_gate.py:157-164`),
  and `validate_ledger_record` refuses a record missing any required or mechanics field as
  `GATE_INPUT_MALFORMED … (A4-i)` (`:675-681`).
* `admit_head` evaluates **A4 over every record**, not only the head —
  `for record in ordered: validate_ledger_record(policy, record)` (`:986-988`) — and then
  requires the published sequences to be a **gapless `0..n-1`** (`:989-994`, A4-iv).
* `read_decision_ledger` **deliberately surfaces** a malformed published record instead of
  dropping it, because "dropping it would turn a corrupt record into an absence and an absence
  is exactly what must never become a CLEAR" (`scripts/run_logging.py:2262-2297`).

**추론 — the terminal-by-construction consequence stands.** A malformed record published at
sequence 1 makes **every subsequent `admit_head` call in that run refuse**, permanently: a new
record at a higher sequence does not stop A4 re-validating sequence 1, and deleting it would
either leave a gap (A4-iv) or reopen the sequence for reuse. **There is no append-only cure.**
The prior FAR's Required Action — treat the run's lifecycle provenance as failed and, if a
provenance-valid result is required, start a fresh run — is the only outcome the contract
admits, and the move plus sequence reuse is a genuine append-only violation. This derivation
never depended on which caller published the record, so iteration 2 leaves it unchanged.

**WITHDRAWN — iteration 1's two overstated claims, and its contradiction of the disclosure.**

**사실** The standard runtime caller **does** validate before appending.
`OrcaRuntimeHarness._judge_settlement` (`scripts/orca_runtime_harness.py:7800-7865`, appending
at `:7951`) calls `decision_gate.parse_gate_result` (`:7816`) — which reconciles the declared
state against the single fence and then calls **`validate_gate_record`**, enforcing the closed
field set and the OS-28 policy (`decision_gate.py:756-790`, `:594-610`) — and then
`decision_contract.mechanics_identity_defects` (`:7845-7851`), whose `_mechanics_form_defects`
treats both **absence and out-of-domain** values of `ledger_schema_version`, `boundary`,
`source` and `role` as FORM defects (`decision_contract.py:617-663`). A non-FORM defect list is
`GATE_INPUT_UNBOUND` and **nothing is published**. So *"no validate-before-publish path"* and
*"publication is unvalidated by construction"* are **false for the production path** and are
withdrawn.

**사실** The harness **does** stamp `verifies`:
`record.update({... "verifies": record.get("verifies") ...})` at `orca_runtime_harness.py:7931`
**creates the key**, valued `None` when the agent omitted it. Neither prevalidation step
*requires* `verifies` — it is a mechanics field, outside `REQUIRED_LEDGER_RECORD_FIELDS`, and
`_mechanics_form_defects` does not check it — so the production guarantee that the key is
present is the **stamp**. **추론** Iteration 1 called the disclosure's *"the harness stamps it;
I did not"* unsupported on the strength of the low-level writer alone. Measured against the
harness, the disclosure is **accurate**, and iteration 1's contradiction of it is **withdrawn**.

**사실 — a non-manual B2 publisher EXISTS; iteration 1's U15 is RESOLVED.** Every non-test
caller of `append_decision_ledger_record` across `scripts/` and
`orca-worker-reviewer-orchestration/tools/` is exactly three:
`run_logging.open_decision_ledger:2418` (B1 run-entry, from the module's own template),
`orca_runtime_harness._judge_settlement:7951` (**B2/B3**, prevalidating), and
`e2e_harness.py:1052` (an evidence harness, not a shipped Coordinator path). Iteration 1
asserted a universal gap while leaving this very question open; that is the defect F-004 names.

**사실 — the two narrowed gaps that ARE real.**

* **(iii) No post-stamp re-validation.** After the harness stamps its twelve fields
  (`:7921-7946`) there is **no second `validate_ledger_record`** before the append, so the
  as-published shape rests on the **completeness of the stamping set** rather than on a check.
  **추론** At HEAD that set does cover every mechanics field, so this is a **robustness gap with
  no demonstrated failure**, and it is recorded as exactly that.
* **(iv) No CLI publication verb for the decision ledger.** `run_logging.py`'s CLI exposes nine
  subcommands (`:3813-3975`) — `orchestrator-event`, `timing-event`, `timing-dispatch-start`,
  three `final-review-audit-*`, `coordinator-audit-write`, `coordinator-audit-read`,
  `run-status` — and `grep -cE 'add_parser\(\s*"decision'` returns **0**. `SKILL.md:3127-3128`
  explicitly addresses a Coordinator *driving orchestration through the CLI* and names the
  coordinator-audit verbs, with **no equivalent for the decision ledger**. **추론** The decision
  ledger is the only one of the module's three append-only families with no CLI publication
  verb, so an LLM Coordinator outside the Python harness has **no supported publication path**
  and must hand-compose — which is the path the prior Coordinator used, in its own words
  (*"my first manual transcription into decision_ledger/000001"*).

**추론 — classification for BUG-E, revised.** R1 remains **misconduct** — moving a published
record and reusing its sequence is permitted by no contract reading — and the structural half is
**narrowed** from "no validate-before-publish path, repository-wide" to **(iv)** a missing
supported publication path for the CLI-driven Coordinator the shipped Skill describes, plus
**(iii)** a post-stamp robustness gap with no demonstrated failure. The misconduct is not
excused by either. **Affected surface, narrowed:** Coordinators publishing outside
`_judge_settlement`, plus (iii) on the harness path; runs driven entirely by the Python harness
are **not** affected by (iv).

**미검증.** Whether a documented escalation procedure for an already-poisoned ledger existed at
that moment. None was located in `SKILL.md`; a failed grep is not proof of absence.

**This run's own publication path, noted as run-scoped.**
`artifacts/runs/run_90b683d9214e/coordinator/publish_gate_record.py` validates the **fully
stamped** record before publishing, refuses without writing on a validation failure (exit 2),
and reports without mutating when `admit_head` refuses a published record (exit 3). **추론** It
closes (iii) and (iv) **for this run only**: it is an untracked run-scoped artifact, not
production code, not shipped in either Skill, covered by no test or CI job, and **not evidence
that the product has such a path**.

### 4.2 R2 — the real home path in agent-facing task specs

**사실.** `grep -c` over the prior run's eleven `TASK_*.md` specs returns **1 occurrence each, in all
eleven files** — exactly the count and the file list the prior FAR reports. The prior FAR's companion
observations were not re-verified here beyond this count.

**사실 — the required action was applied in this run.** The same grep over this run's two task specs
(`TASK_ANALYSIS_i1_WORKER.md`, `TASK_ANALYSIS_i1_REVIEWER.md`) returns **0 occurrences**. This
Worker's dispatch preamble likewise carries no real home path and instructs `<REPO>` or
`/Users/<user>/…` representation.

**추론 — classification.** R2 is a **structural gap with a conduct trigger**: the repository has no
pre-dispatch hygiene check for agent-facing task specs at HEAD (none was found), so the only control
is Coordinator discipline — which failed eleven times in the prior run and held twice in this one.
Carried as **BUG-F**. Per the request, **no production validator is proposed for implementation
during this analysis**; BUG-F proposes the ticket only.

**미검증.** Whether any *other* agent-facing surface of the prior run (dispatch preambles, follow-up
mail bodies, delivered prompts) carried the same path. Those are not files this Worker can read.

### 4.3 What this Worker did **not** do about R1/R2

No file under `artifacts/runs/run_cbeaf0ab09ba/` was written, moved, renamed, deleted or repaired.
The withdrawn record was read and left exactly where it is. No fix, validator or safeguard was
implemented. No prior identity, ledger sequence, approval, verdict or session was reused.

## 5. Historical evidence vs current evidence

| claim class | treatment |
|---|---|
| prior measured figures (53 inventory rows, 9 class-1 rows ⇒ 5 mechanisms, 55/14/54-module import closures, 14 `ORCA_*` reads of 9 names, byte-identical mirror, 922 validator checks) | **REUSED as historical evidence at the same baseline.** Not re-measured in this run. `ANALYSIS_DELTA.md` §3 records each with its disposition. A conclusion that would need a fresh measurement is UNVERIFIED. |
| prior source citations | **REVALIDATED by direct re-read at HEAD**, line by line, for every fact this revision relies on. Moved ranges are listed in `ANALYSIS_DELTA.md` §4. |
| prior test re-runs (`validate_skills.py` 922; `test_os49_effective_identity` 31; `test_os49_launcher_parity` 14 — prior `FINAL_REVIEW.md` Test Review) | **historical**, cited as such. **Neither iteration ran a test module or a validator**; `evidence/00-commands-run.md` §E and §I2-G say so explicitly. |
| **this run's phase-Reviewer measurements** (iteration-1 review: 120 tests across `test_os37_lifecycle`, `test_os49_effective_identity`, `test_os49_launcher_parity`, `test_os48_ownership_locks`, passing; the 112-file immutability recomputation; two focused probes) | **the REVIEWER's measurement, not this Worker's.** Cited as such wherever it appears, and never restated as a Worker result. Where iteration 2 needed the same fact it **re-derived it independently** — the deadline and composition findings are this Worker's own probes (`evidence/10-`, `11-`), and the immutability recomputation was re-run here (`evidence/14-`), reaching the same 112/112/0/0. |
| **the correction probes** (`evidence/10-`, `11-`, `13-`, `15-`; `11-` made reproducible in iteration 3) | **this Worker's own current measurement at HEAD `bd49055`.** Read-only, stdlib-only, spawning nothing; three write only inside a `tempfile.TemporaryDirectory` and `10-` writes nothing. They are the direct implementation evidence review findings F-001..F-004 required. **Reproducibility, stated precisely:** `10-`, `13-` and the `14-` recomputation emit reproducible output and the phase Reviewer reproduced each; **`11-` did NOT in iteration 2** — review finding **F-005** — because the record's `project_root` was a random temp path that the record stores and the digest covers, so its `a_digest` differed on every run while every semantic assertion stayed stable. Iteration 3 replaced that input with the fixed neutral `PROBE_PROJECT_ROOT`, regenerated the output and recorded a three-run byte-identity check (`evidence/16-composition-probe-repeat-check.out.txt`). No substantive F-002 assertion changed. |
| OS-37 R10 real-agent results | **historical runtime evidence only.** Never cited as installed-Skill-entrypoint E2E (retained from prior N-002). |
| prior review verdicts and the prior FAR verdict | **not inherited.** This run's verdicts are produced by this run's phase Reviewer and fresh FAR. |
| the prior run's terminals `term_9aaa7c89`, `term_55430376`, `term_afdfa7b4` | **outside this run's lifecycle authority.** No message was sent to them and none was closed. |

## 6. Limitations of this document

1. **Immutability is verified against the Coordinator's snapshot, and that is all it establishes.**
   *(Strengthened in iteration 2.)* **사실** This Worker recomputed SHA-256 for **every** entry in
   `evidence/coordinator/prev-run-run_cbeaf0ab09ba-sha256-before.txt`:
   **`snapshot_entries=112`, `current_files=112`, `mismatches=0`, `missing=0`**
   (`evidence/14-prior-run-immutability-iter2.json`), matching the phase Reviewer's independent
   recomputation. **추론** So **no file under the prior run changed relative to that snapshot**, and
   this Worker wrote nothing there. **It does NOT establish** that nothing changed *before* the
   snapshot was taken — the snapshot is a Coordinator artifact, not a witness to the prior run's own
   execution — and it is not a claim about any external process. Those two limits are stated rather
   than glossed. *(An earlier attempt in this iteration reported 3 missing entries; the cause was this
   Worker's own `lstrip("./")` stripping the leading dot of the three dotfiles. It was corrected before
   anything was recorded, and the defect is disclosed here and in the command ledger §I2-F1 rather than
   silently fixed.)*
2. **Coverage is partial by design.** §2 lists exactly which prior-run files were and were not read.
3. **Jira is a supplied snapshot.** `OS-46/47/51/52/53` contents come from ORIGINAL_REQUEST §5. No
   live Jira access was used, and `grep` over tracked `*.md`/`*.py`/`*.yml` still returns **zero**
   `OS-46`/`OS-47` hits outside `artifacts/` — the prior U1 limitation, REVALIDATED.
4. **No model turn and no paid experiment.** Every model-availability, effort and applied-identity
   question stays UNVERIFIED. *(Iteration 2 added four read-only, stdlib-only **source probes** —
   `evidence/10-`, `11-`, `13-`, `15-` — which spawn nothing, reach no network and no provider, and
   write only inside a `tempfile.TemporaryDirectory` where they write at all. They are not the §15
   experiments, which remain unapproved and unrun. Iteration 2 called all four **deterministic**; that
   was true of three and **false of `11-`**, whose emitted digest was volatile — review finding
   **F-005**, fixed in iteration 3 and re-checked over three byte-identical runs. The overstatement is
   recorded here rather than quietly dropped.)*
5. **No prediction of downstream gates.** This Worker records what it observed. The phase Reviewer's
   verdict, the fresh FAR's content and conduct verdicts, and the global gate are not anticipated
   here, and a provenance-clean analysis is an approval *candidate* only after those gates pass.
