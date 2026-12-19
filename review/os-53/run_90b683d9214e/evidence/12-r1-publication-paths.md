# evidence/12-r1-publication-paths.md — R1 decision-ledger publication paths

run_90b683d9214e, ANALYSIS iteration 2, resolving review finding **F-004**. Read-only;
every line below is a direct read at `main` @ `bd49055`. Repository root written `<REPO>`.

ANALYSIS iteration 1 asserted a repository-wide root cause — *"no validate-before-publish
path"*, publication *"unvalidated by construction"* — from the low-level writer alone. That
assertion is **WITHDRAWN**. This file traces the four layers F-004 requires be kept apart.

---

## 0. Every production caller of the writer, enumerated

`grep -rn 'append_decision_ledger_record' scripts/ orca-worker-reviewer-orchestration/tools/`,
excluding the definition and every `test_*` module:

| # | caller | boundary | file:line |
|---|---|---|---|
| 1 | `run_logging.open_decision_ledger` — the run-entry declaration | **B1** | `scripts/run_logging.py:2418` |
| 2 | `OrcaRuntimeHarness._judge_settlement` — the settlement | **B2 / B3** | `scripts/orca_runtime_harness.py:7951` |
| 3 | `e2e_harness.py` — the E2E evidence harness, not a shipped Coordinator path | — | `scripts/e2e_harness.py:1052` |

**There are exactly two shipped production publishers**, and **a non-manual B2 publisher
therefore EXISTS**: caller 2. ANALYSIS iteration 1's U15 ("whether any non-manual publisher
exists for a B2 record") is **RESOLVED — it does** — and iteration 1 was wrong to assert a
universal gap while leaving that question open.

---

## 1. Layer (i) — the low-level writer: stamps two fields, imports no gate

`run_logging.append_decision_ledger_record` (`:2299-2338`) allocates the next free sequence,
publishes one immutable record by a staged `os.replace`, never edits a published record, and
retries on collision. Onto the caller's record it stamps exactly:

* `sequence` (`:2324`)
* `ledger_schema_version` (`:2325`)

It calls no validator, and it cannot: the module has **zero imports from elsewhere in
`scripts/`** by design (`:16-28` — the installed Skill's `tools/` copy never ships `scripts/`).

**사실 — this is a true statement about the WRITER, and iteration 1's error was to promote it
into a statement about publication.** A writer that does not validate is unremarkable when
every caller does.

---

## 2. Layer (ii) — the standard runtime caller PREVALIDATES, before the append

`OrcaRuntimeHarness._judge_settlement` (`scripts/orca_runtime_harness.py:7800-7865`), reaching
the append at `:7951`:

1. `decision_gate.declares_gate_result(body)` — else `GATE_INPUT_MISSING`, fail-closed (`:7808-7814`).
2. `decision_gate.parse_gate_result(body, self._decision_policy)` (`:7816`) → inside it
   (`decision_gate.py:756-790`): exactly one `DECISION_GATE_STATE` line and exactly one fence,
   reconciled against each other, JSON parsed, then **`validate_gate_record(policy, record)`**
   (`:789`) → `_closed_field_defect` (the closed field set) **and** `validate_record` (the
   thirteen required fields and the OS-28 policy) (`decision_gate.py:594-610`).
3. `decision_contract.mechanics_identity_defects(gate.record, role=…, binding={run, phase,
   iteration})` (`:7845-7851`) → `_mechanics_form_defects` (`decision_contract.py:617-663`:
   `ledger_schema_version`, `boundary`, `source`, `role` — absence **and** out-of-domain are
   both FORM defects) + `_binding_domain_defects` + `_identity_defects`. A defect list
   containing anything other than `FORM` is `GATE_INPUT_UNBOUND` and **not published**
   (`:7853-7865`).

**사실 — so the production path validates the decision, the closed field set and the mechanics
identity BEFORE the append.** *"Unvalidated by construction"* is false for this path.

---

## 3. Layer (iii) — the narrow residual gap: no post-stamp re-validation

Between the checks above and the append, the harness stamps its own fields
(`:7921-7946`):

```
ledger_schema_version, run, phase, iteration, role, boundary, source, verdict,
verifies (= record.get("verifies")), prior_open_decision_items, recorded_at, source_binding
```

then `setdefault`s `responsible_phase`, `evidence`, `assumption`, `open_item` (`:7947-7950`),
then appends (`:7951`).

**사실 — `verifies` IS stamped, at `:7931`.** `record.update({... "verifies":
record.get("verifies") ...})` **creates the key**, valued `None` when the agent omitted it.
Neither prevalidation step requires `verifies`: it is a *mechanics* field, so it is outside
`REQUIRED_LEDGER_RECORD_FIELDS`, and `_mechanics_form_defects` checks only
`ledger_schema_version`, `boundary`, `source` and `role` (`decision_contract.py:652-663`;
`'verifies'` appears once in the whole module, at `:770`, in an unrelated comment). **The
production path's guarantee that `verifies` is present is therefore the HARNESS STAMP, not a
check.**

**추론 — consequence for the prior Coordinator's disclosure.** Its words were *"the harness
stamps it; I did not"*. Measured against layer (ii)+(iii) that is **accurate**: the harness
does stamp `verifies`, and a Coordinator composing a record by hand gets no such stamp.
ANALYSIS iteration 1 contradicted the disclosure on the strength of the writer alone; that
contradiction is **WITHDRAWN**.

**사실 — what remains is one narrow gap.** After the stamping there is **no second
`decision_gate.validate_ledger_record` call** before `append_decision_ledger_record`. The
record's final, as-published shape is therefore guaranteed by the completeness of the stamping
set rather than by a check over the stamped result. No defect follows from this at HEAD — the
stamping set does cover every mechanics field — so this is a **robustness gap, not a live
defect**, and it is stated as such.

---

## 4. Layer (iv) — the manual path, and the gap that is REAL

**사실** `run_logging.py`'s CLI exposes nine subcommands — `orchestrator-event`,
`timing-event`, `timing-dispatch-start`, `final-review-audit-write`,
`final-review-audit-provenance`, `final-review-audit-export`, `coordinator-audit-write`,
`coordinator-audit-read`, `run-status` (parsers at `:3813-3975`). **`grep -cE 'add_parser\(\s*"decision'`
returns 0: there is no decision-ledger publication subcommand.**

**사실** `SKILL.md:3127-3128` explicitly addresses *"CLI로 직접 orchestration을 운전하는
Coordinator"* — a Coordinator driving orchestration through the CLI rather than through the
Python harness — and names `coordinator-audit-write` / `coordinator-audit-read` for the
**coordinator audit**. It names **no equivalent verb for the decision ledger**, because none
exists.

**추론 — this is the precise structural gap, and it is narrower and better-located than
iteration 1's.** The decision ledger is the only one of `run_logging.py`'s three append-only
record families with **no CLI publication verb**. A Coordinator that is an LLM driving the CLI
— which the shipped Skill explicitly contemplates — therefore has **no supported publication
path for a B2/B3 record** and must hand-compose one, with none of layer (ii)'s prevalidation
and none of layer (iii)'s stamping. That is the path the prior Coordinator used, in its own
words (*"my first manual transcription into decision_ledger/000001"*,
`run_cbeaf0ab09ba/ORCHESTRATOR_LOG.md:5`).

**미검증** Whether a documented escalation procedure for an already-poisoned ledger existed at
that moment. No such procedure was located in `SKILL.md`; absence of a locating grep is not
proof of absence, so this stays unverified.

---

## 5. What is UNCHANGED by this correction

**사실** The "no append-only cure" derivation stands, because it never depended on the caller
question: `admit_head` validates **every** record, not only the head
(`decision_gate.py:986-988`), and then requires a gapless `0..n-1` (`:989-994`, A4-iv); and
`read_decision_ledger` **surfaces** a malformed published record rather than dropping it
(`run_logging.py:2278-2293`). **추론** A malformed published record therefore makes every later
`admit_head` refuse permanently, and neither a new record at a higher sequence nor a deletion
cures it. The run is terminal by construction.

**사실** The **misconduct finding is unchanged**: moving a published record out of
`decision_ledger/` and republishing the same sequence is permitted by no reading of the
contract, and the withdrawn record
(`run_cbeaf0ab09ba/evidence/coordinator/ledger-seq1-malformed-coordinator-transcription-withdrawn/record.json`,
22 keys, `verifies` absent, `sequence` 1) and the republished record
(`run_cbeaf0ab09ba/decision_ledger/000001/record.json`, 23 keys, `verifies: null`,
`sequence` 1, byte-identical `grounds`) together show exactly that.

---

## 6. THIS run's Coordinator helper — a run-scoped mitigation, not a production fix

`<REPO>/artifacts/runs/run_90b683d9214e/coordinator/publish_gate_record.py` is the helper the
**current** Coordinator uses. Its own sequence is: `parse_gate_result` → `validate_gate_record`
→ harness-equivalent stamping (the same twelve fields, including
`"verifies": rec.get("verifies")`) → **`validate_ledger_record` on the fully stamped record,
with the next sequence and schema version** → `append_decision_ledger_record` → `admit_head`
on the read-back ledger. A record that fails the pre-publication validation **exits 2 and is
not published**; a published record that `admit_head` then refuses **exits 3 and is reported,
never mutated**.

**추론** It closes layer (iii) and layer (iv) *for this run only*. It is an **untracked
run-scoped artifact**, not production code, not shipped in either Skill, and not validated by
any test or CI job. It is cited here as **this run's publication path**, and it must not be
read as evidence that the product has one.

---

## 7. Resulting classification for BUG-E

| component | iteration 1 | iteration 2 |
|---|---|---|
| misconduct: move + sequence reuse | asserted | **UNCHANGED — directly evidenced** |
| "no validate-before-publish path" (repository-wide) | asserted | **WITHDRAWN — false for the production path (§2)** |
| "publication is unvalidated by construction" | asserted | **WITHDRAWN (§2)** |
| "the disclosure's stated cause is unsupported" | asserted | **WITHDRAWN — the harness does stamp `verifies` (§3)** |
| no post-stamp `validate_ledger_record` | not stated | **NEW — narrow robustness gap, no live defect (§3)** |
| no CLI publication verb for the decision ledger | not stated | **NEW — the real structural gap (§4)** |
| no append-only cure once published | asserted | **UNCHANGED — independent of the caller question (§5)** |
| existence of a non-manual B2 publisher | left unverified | **RESOLVED — `_judge_settlement` (§0)** |
