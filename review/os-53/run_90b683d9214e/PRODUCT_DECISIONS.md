# PRODUCT_DECISIONS.md — run_90b683d9214e (OS-53 focused ANALYSIS revision)

**Authority source:** `<REPO>/artifacts/runs/run_90b683d9214e/ORIGINAL_REQUEST.md` §1, read in full
(sha256 `f436907f…7860404`, equal to the Coordinator's pre-recorded digest). Baseline
`main` @ `bd49055`.

**Status of this file.** D1–D4 below are **user-approved product authority**, not proposals and not
open items. Everything under "Remaining technical choices" is a **proposal** of this ANALYSIS.
This document is **not** the Decision Ledger and does not substitute for it: the official
`decision_ledger/` records and the phase/FAR artifacts remain the authoritative run record.

---

## 1. Approved decisions (user authority — apply, do not reopen)

### D1 — Independent Skill identity and default runtime

**Decided (ORIGINAL_REQUEST §1).** Skill name `worker-reviewer-orchestration`; **direct Standalone is
the default** and no `runtime=standalone` is required. The existing Orca Skill remains a **separate
compatibility path**. No removal, no repository rename, no silent runtime switching, no historical
run migration.

**Applied in this analysis as:** §2.5, §9 and WP-8/WP-9 treat a new runtime-neutral `SKILL.md` whose
default execution path is standalone as a requirement, not an option. The prior §16 D1 (which had
already resolved the name from the explicit requirement) is **REUSED** and is no longer listed as a
decision anywhere.

**Constraint this imposes that the analysis must honour:** `grep -c standalone` over
`orca-worker-reviewer-orchestration/SKILL.md`, `README.md` and `INSTALL.md` is **0 / 0 / 0** at HEAD
(evidence D16). The product's entire documented surface today is Orca-mandating
(`SKILL.md:45-58`, fail-closed `ORCA_ORCHESTRATION_UNAVAILABLE` at `:70-78`). D1 is therefore a
**new document plus a new entrypoint surface**, not a flag.

### D2 — Product delivery requires OS-52

**Decided (ORIGINAL_REQUEST §1).** OS-53 product delivery/release **requires** the OS-52 Model Catalog
and verified model/effort integration. A cross-command-only MVP is an **internal milestone**, not a
product release and not OS-53 completion. Unsupported or unverifiable selections **fail closed**.
Formal 1.0 / license decisions stay in OS-15.

**Applied in this analysis as:** the three-way release cut of §11 and §13 — **Internal A**,
**Internal B**, **Product RC**. This **supersedes** the prior ANALYSIS's single release cut
("WP-0..WP-11 is a complete, compliant independent product", prior §12), which described what is now
Internal A as if it were the product. See `ANALYSIS_DELTA.md` ER-001.

### D3 — Build-time generation of a self-contained distribution (P2)

**Decided (ORIGINAL_REQUEST §1).** Build-time generation of a self-contained Skill distribution from
canonical shared source, using **real files**, with reproducible content, package validation and
existing installation compatibility. **Do not default to a third committed mirror.** Existing mirrors
need not be removed now. Independent Python-package conversion is **not approved**.

**Applied in this analysis as:** §9.3 now evaluates **P2 only** as the chosen mechanism. The prior
ANALYSIS recommended **P1** ("the only option that changes no stated project policy", prior §9.3) and
offered P1/P2/P3 as a user decision (prior §16 D3). Both are **WITHDRAWN**. The prior ground for
rejecting P2 — `release_manifest.release_files` raising on symlinks — is **factually correct but
not applicable**: the refusal is `if path.is_symlink(): raise PackageError` at
`scripts/release_manifest.py:158-159`, which forbids a **symlink**, not a generated **real file**.
D3 selects exactly the real-file variant that refusal does not touch. See `ANALYSIS_DELTA.md` ER-006.

### D4 — Configuration-driven Default Profile

**Decided (ORIGINAL_REQUEST §1).** Configuration-driven Default Profile; **no hard-coded model pair
in the deterministic engine**. Explicit, partial, omitted-role, named-profile, phase and
final-reviewer selections must resolve **deterministically**. Exact default models, schema version and
config paths are **not yet approved**.

**Applied in this analysis as:** §6.4 assesses the current precedence against the required one and
reports a **schema gap** (there is no `default_profile` key in the closed document schema at HEAD).
The prior §16 D4 ("how is the DEFAULT cross-command pair chosen?", with options (a)/(b)/(c)) is
**WITHDRAWN as a decision** and **REVISED into a design finding**. See `ANALYSIS_DELTA.md` ER-007.

### Target user interface (requirement, not verified model availability)

```
/worker-reviewer-orchestration <request>
/worker-reviewer-orchestration worker=Sonnet <request>
/worker-reviewer-orchestration worker=Fable reviewer=gpt-6-astra-High <request>
```

**사실** None of `Fable`, `Opus`, `Sonnet`, `Haiku`, `gpt-6-astra-Low..Ultra` appears anywhere in this
repository at HEAD; `agent_profile.py` defines a model-token *shape* only, never a catalog. These are
**user-facing requirements**, not verified model ids, efforts or account capability. No model was
probed, launched or named in this run.

**사실 — a shape consequence D4 and the interface jointly force.** In the existing Skill,
`worker=`/`reviewer=` take agent **commands** (`SKILL.md:116-124`). In the target interface they take
**model** tokens. So one user token must be mapped to a `(command, model)` pair **before** the
categorical independence rule can be evaluated at all — which makes the catalog an **input to a safety
gate**, not a convenience. (REUSED from prior §7.3a; still exact at HEAD.)

---

## 2. Approved constraints carried from §2–§3 of the request

| # | Constraint | Where it binds this analysis |
|---|---|---|
| C-1 | Previous run is immutable research input; never resumed, repaired, mutated, moved, relabelled; its identities, ledger sequences, approvals and verdicts are never reused | nothing was written under `run_cbeaf0ab09ba/`; §8.4 reviews its R1/R2 evidence read-only |
| C-2 | Source, original request artifact and prior run are read-only; no tracked change, commit, PR, Jira write, install, global config change, nested run or phase advancement | `## Validation` |
| C-3 | No extra paid model turn or experiment; experiments are **specified**, with purpose, CLI/provider, bounded calls/cost, permissions, pass/fail and stop conditions, and require separate approval | §15 |
| C-4 | Historical evidence is **not** a new-run measurement or approval | every reused figure carries its disposition and its source run |
| C-5 | Facts require `path:line` at the stated baseline; facts, inference, hypothesis, design proposal and unverified claims stay distinct | the five tags, used literally, throughout `ANALYSIS.md` |
| C-6 | Jira §5 is a supplied snapshot, not live access; ticket status alone proves neither defect presence nor closure | `DEPENDENCY_MATRIX.md` §4–§5 verify against source and label the rest UNVERIFIED |
| C-7 | Retained: pinned LangGraph as a verified install/launch prerequisite; one artifact contract with structured correction findings and correct drill-down; FAR instructions; both admission checks; OS-37 R10 ≠ green installed-Skill E2E; DR-9 and other conformance limitations retained; turn-boundary/audit protection never weakened to avoid an Orca call | §8.3 MUST-1..6 dispositions |
| C-8 | Stop at ANALYSIS; PLAN/DESIGN requires separate user approval | §14 "May PLAN or DESIGN be entered?" is a **recommendation only** |

---

## 3. Remaining TECHNICAL choices — proposals of this ANALYSIS, not approvals

These are **not** user decisions and are **not** listed in `ANALYSIS.md §16`. They are design
proposals a later PLAN/DESIGN would accept, reject or replace. Each names the approved decision it
serves and what would falsify it.

| # | Proposal | Serves | Falsified by |
|---|---|---|---|
| T-1 | The role-aware seam is an injected `resolve(intent) -> StandaloneProfile` at `StandaloneRuntime.session_for`, defaulting to "return the single profile" so existing runs stay byte-identical | D1 | any policy module turning out to read a profile axis; `test_os37_driver_isolation.py` is the existing proof it does not |
| T-2 | Execution/recovery binding adds **one** `routing_digest` over the canonical `{role_key: profile_digest}` map to the launch-authority record, additively, with the one-`profile_digest` shape kept as the compatibility case | D1, D2 | the authority-upgrade mechanism (`launcher.py:921-1187`) turning out not to generalise — still UNVERIFIED (U3) |
| T-3 | OS-52 owns catalog/schema/resolution and the provider launch+verification contract; OS-53 owns Standalone integration, actual-target binding, lifecycle and evidence/recovery integration; **one** shared resolver, no duplicate verification policy | D2, D4 | a resolution rule that cannot be expressed without OS-53 re-deciding a catalog fact |
| T-4 | The default profile is expressed by a **new document-level key** in the closed agent-profile schema (D4's "exact schema version and config paths are not yet approved" is what leaves the spelling open), resolved project-local → user-global, whole-definition, with explicit refusal on missing/invalid | D4 | a host or compatibility constraint that forbids extending `DOCUMENT_KEYS` |
| T-5 | The standalone FAR audit/provenance producer is a **new release-blocking component**, reusing the existing record schema (`write_final_review_audit_record`, which already carries the model-provenance fields) and supplying a non-Orca input source rather than `capture=False` | D2 | a decision that Orca receipts may stand in for standalone evidence — which ER-004 forbids |
| T-6 | P2's generation is validated by a **source → package digest map** plus per-Skill manifest and import closure, with stale/missing/unexpected detection failing the build rather than being silent | D3 | a reproducibility requirement the current archive-metadata normalisation cannot meet |
| T-7 | BUG-A (closed-key mismatch) is sequenced as a **P0 prerequisite** of product delivery, ahead of every OS-53 work package that must record a decision | D2 | evidence that no policy-valid `NEEDS_INPUT` record can actually be produced in practice — not established either way |

---

## 4. What this file explicitly does not decide

* It does not choose the default **model** tokens, the schema **version** number, or the config
  **paths** — D4 reserves all three.
* It does not approve any experiment. §15 specifies them; approval is separate.
* It does not create, edit, close or rename any Jira ticket, roadmap entry or branch.
* It does not record a verdict. The phase Reviewer's and the fresh FAR's verdicts are theirs.
