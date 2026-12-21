# NOT FOR MERGE — Control Channel sensor persistence prototype, review-only evidence

This directory exists so the isolated prototype can be reviewed on GitHub instead of by
passing a ZIP around by hand. **It is evidence, not a change.** Nothing here is product code,
nothing here is installed, nothing here runs in CI, and this branch must never be merged.

| | |
|---|---|
| REQUEST_ID | `CONTROL-SENSOR-PERSISTENCE-IR-FIX-004` (round 3: `-INTEGRATED-FIX-003`, round 2: `-FIX-002`, round 1: `-FIX-001`) |
| Type | `EXECUTE_ONCE / ISOLATED_PROTOTYPE_CORRECTION_AND_REVIEW_ONLY_PR` |
| Source review (round 4) | https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6430900284 |
| Source review (round 3) | https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6430575599 |
| Source review (round 2) | https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6428822253 |
| Source review (round 1) | https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6428711663 |
| Predecessor | `CONTROL-SENSOR-PERSISTENCE-EVIDENCE-001` — https://github.com/luminous419/orca-skills/pull/41#issuecomment-7881442597 |
| Original candidate report | https://github.com/luminous419/orca-skills/pull/41#issuecomment-7870373310 (review [6424744262](https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6424744262)) |
| Design rounds | reports 7869877685, 7869995876, 7870152366, 7884896114, 7887086664, 7887708648 |
| Authority for rounds 3-4 | a direct terminal delegation from the user (ORCA-BOUNDED-AUTOAPPROVAL-V1, MEDIUM) plus the design PASS carried by review 6430575599 — not the review's authorship |
| Baseline main | `7be8828cc697d5dc702cd30488dd3df2489f24a4` (this branch's base) |
| Original archive SHA-256 | `d844c0f3f1254028534432d9e595e362cd82f9e09452370370ba8a9d60aaf078` |

## Layout

    original/src, original/tests   the exact reviewed snapshot, byte-for-byte
    candidate/src, candidate/tests the corrected candidate (005)
    evidence/                      raw test logs, sanitised of local paths only
    MANIFEST.sha256                SHA-256 of every file in this directory

`original/` is identical to the archive the independent reviewer received: all ten files
still hash to the values in the original report, so the "before" side of every counterexample
below can be re-run against the same bytes that were reviewed.

## What the independent review found, and what changed

The reviewer's disposition was **FAIL / production blocked** on ten reproduced
counterexamples. Each is now a test that fails against `original/src` and passes against
`candidate/src`.

| # | Finding | Correction (candidate) | Counterexample tests |
|---|---|---|---|
| P-01 | type checked superficially and dropped at `admit`; a VERIFY_ONLY request could merge an unrelated PR; `Authorization` was publicly constructible | capability table `channel.py:78`; immutable authorization block `channel.py:328`; enforced at intent/marker/dispatch `channel.py:441`, `executor.py:51`; mint guard `authority.py:59`; mandatory trust anchor `authority.py:65,80` | `test_findings_p01_p10.py:85` |
| P-02 | `set_request_state(..., "completed")` was an assignment; effects still issued afterwards | finite machine `channel.py:59`, terminal immutable + completion gate `channel.py:407`, liveness check on every effect path | `:114` |
| P-03 | the same `source_review_id` admitted a second `REQUEST_ID` | `review_index`, one-to-one in both directions `channel.py:368` (`IdentityReused` `channel.py:133`) | `:154` |
| P-04 | `record_probe` confirmed on incomplete/mismatched evidence | completeness, marker, operation, target and provenance all required `channel.py:550` | `:167` |
| P-05 | a conflict became confirmed and ACTIVE after one later positive result | `conflict_seen` is sticky `channel.py:465`; only `reconcile_conflict` `channel.py:621` clears it | `:206` |
| P-06 | a halt that failed at the prior-generation dir sync left the document ACTIVE, and a new lease could admit | durable recovery gate `store.py:294`, fail-closed `read()` `store.py:366`, explicit `reconcile_pending` `store.py:313` | `:254` |
| P-07 | deleting both state files reset the fence to 1 and re-admitted an old request | identity watermark `store.py:345`, `StateLost` `store.py:82`, missing-previous rule `store.py:250`, `reinitialize_after_loss` above the watermark `channel.py:235` | `:306` |
| P-08 | an elapsed lease still admitted because `_txn` compared only the fence | live lease + token required `channel.py:192,200`; renewal after expiry refused `channel.py:317` | `:340` |
| P-09 | `stop_proof` returned proven with a queued callback; `cancel()` implied monitor-only; the quiet count came from the caller | queued work blocks `ports.py:202`; cancel and monitor-only separated `ports.py:182,187`; window derived `ports.py:193` | `:398` |
| P-10 | a confirmed effect was dispatched again under a different effect id | canonical effect identity `channel.py:169`, dedupe at intent and at dispatch `channel.py:478`, `executor.py:72` | `:426` |

## Round 2: the six residual findings (R-01 … R-06)

The second independent review of the round-1 candidate (`6e5b90c`) returned **FAIL /
CORRECTION_REQUIRED** on six residual findings. The round-1 candidate stays in this branch's
git history; `candidate/` now holds the corrected one, and every residual finding is a test
that fails against `6e5b90c` and passes here.

| # | residual finding | correction | counterexamples |
|---|---|---|---|
| R-01 | admission could reach the ledger from a bare scope dictionary, and the approved SHA was stored but never enforced at an effect boundary | admission now needs a **minted `Grant`** vouched for by the registered approval verifier, whose binding must match channel, request, review, type, operations, targets and SHA (`channel.py` `mint_grant`, `_check_grant`); the SHA is enforced at intent, marker and dispatch, and a state-bound operation must pin a `head_sha` (`_assert_in_scope`, `SHA_BOUND_OPERATIONS`) | `test_findings_r01_r06.py` `R01ApprovalBindingTests` (6, incl. 1 positive control) |
| R-02 | a probe confirmed on evidence that omitted `kind` or target keys, with provenance checked only for truthiness | an artifact must state its operation, every target key and every precondition; provenance is a structured record; the probe must name the committed attempt; reconciliation needs `probe_ref`, `artifacts_considered`, `observed_at` (`record_probe`, `reconcile_conflict`) | `R02ProbeEvidenceTests` (6, incl. 1 positive control) |
| R-03 | `commit` cleared the recovery gate on a pre-replace failure even when the failed write was a halt | a commit now declares whether it is a **safety transition**; an unfulfilled one keeps the gate armed even before the first replace (`store.py` `commit`, `channel.halt`) | `R03HaltDurabilityTests` (2, incl. 1 positive control) |
| R-04 | `reinitialize_after_loss` rebuilt requests with `source_review_id = -1` and an empty reverse index | the reconciled history must be **records** carrying the real source review id, a terminal state and evidence; contradictions are refused; both directions of the identity index are rebuilt (`reinitialize_after_loss`) | `R04LossIdentityTests` (6) |
| R-05 | `_txn` accepted an omitted `owner_token`, so a live fence alone was authority | authority-expanding and dispatch-capable transitions require the owner's lease token (`require_owner_auth`); a process that never claimed holds none. The narrow exception is deliberate and documented: halt and the reconciliation records need a live lease and the right fence but no token, so a restarted owner can still fail closed and resolve its own uncertainty | `R05OwnerAuthenticationTests` (4, incl. 1 positive control) |
| R-06 | the canonical key folded in the whole `expected_state`, so decorating it bought a second dispatch, and the gate did not bind the committed attempt | the key is now **semantic only** — operation, target, marker, state, preconditions — and dispatch requires the effect to be the canonical owner, marked for *this* attempt, and in the uncertain state the marker wrote (`canonical_effect_key`, `executor._gate`) | `R06DispatchIdentityTests` (4, incl. 1 positive control) |

### What each tree actually does — measured

`candidate/tests/residual_probe.py`, run against both trees
(`evidence/residual_probe_{prior_candidate,candidate003}.log`):

| sequence | prior candidate `6e5b90c` | this candidate |
|---|---|---|
| admission from a bare scope dictionary | **ADMITTED**, request in the ledger | refused `NoApproval: NOT_A_GRANT` |
| merge pinned to a SHA the approval never covered | **DISPATCHED**, 1 fake merge call | refused `StaleApprovalSha: PRECONDITION_SHA_MISMATCH` |
| probe evidence with no operation and a string for provenance | **confirmed** | stays `issued_or_uncertain` |
| halt that fails before the first replace | gate **cleared**, channel still `active` | `RecoveryRequired`, gate armed |
| recovery from a bare list of request ids | **ACCEPTED**, `source_review_id=-1`, empty index | refused `RECONCILIATION_HISTORY_NOT_RECORDS` |
| admission by a process holding no token | **ADMITTED** | refused `NotOwner: OWNER_TOKEN_ABSENT` |
| same effect with decorated metadata | **DISPATCHED twice**, 2 artifacts | refused `DUPLICATE_CANONICAL_EFFECT`, 1 artifact |

### Round 2 results

| run | result |
|---|---|
| prior candidate `6e5b90c`, its own 84 tests (`evidence/prior_candidate_own_suite.log`) | `Ran 84` `OK` |
| the 28 residual counterexamples **against `6e5b90c`** (`evidence/prefix_findings_r_prior_candidate.log`) | `Ran 28` `FAILED (failures=8, errors=14)` ← 22 of 28 |
| this candidate, full suite, three consecutive runs (`evidence/c003_full_run_{1,2,3}.log`) | `Ran 112` `OK` each |
| per module | r01_r06 28, p01_p10 26, storage 19, ownership 16, authority 12, effect boundary 11 — all OK |

112 = 84 (round 1) + 28 new. Six of the 28 pass against `6e5b90c` too, and are reported as
such rather than counted as finds: five are the declared **positive controls** (a correctly
pinned merge, foreign noise still confirming, an ordinary pre-replace failure not gating, the
real owner still working and still able to halt, a genuinely different effect still allowed),
and `test_an_already_marked_uncertain_effect_is_not_dispatchable_again` was already prevented
there by the halt invariant. Of the 22 failures, 14 surface as errors because the refusal
class they assert does not exist in the older tree — the `residual_probe` table above is what
shows the behaviour itself.

**Round 2 test updates.** `test_authority_dedupe.py` is unchanged. `harness.py` gained the
grant fixture, which mints through the real chain (trust anchor → `authorize` → `grant_for`),
and a `_STRICT_TREE` switch so the same counterexamples can run against the older tree; on
this tree it always takes the strict path. Direct `chan.admit(..., scope=...)` call sites in
four test modules became that fixture (R-01), `pr_merge` effects now pin `head_sha` (R-01),
and two state-loss reconciliations became identity records (R-04). No test was deleted and no
assertion was relaxed.

## Round 3: the integrated correction (R-01/G-1, R-02/G-2, R-03, R-04, R-05/G-3, R-06)

The third independent review returned **DESIGN PASS for isolated prototype implementation
only** with consolidated, binding acceptance conditions, and **FAIL for the implementation as
it stood**. Three design-only reports had by then named seven gaps that round 2 left open.
This round closes them in the isolated prototype. It is still not product code, still not
installed, still NOT FOR MERGE, and it is not an implementation PASS of any kind.

**R-01 / G-1 — capability derives from the record, and from nothing else.** `authority.py`
now defines ONE canonical authorization projection (`CANONICAL_FIELDS`). The anchor record is
the only source of every authoritative field; a request may restate them and is refused if it
differs, but it can never supply or widen one. The three implicit defaults are gone
(`or TYPE_OPERATIONS[...]`, `or [{"pr": channel.pr}]`, `expected_main_sha or scope["sha"]`),
MISSING is a different refusal from an explicitly EMPTY capability, and `approval_digest` is
recomputed by the CHANNEL from the record the verifier returns rather than taken from the
caller — so a legitimately minted approval can no longer be presented beside a binding that
names a different target. The binding is re-verified again at admission, so mutating it after
minting is refused too. `approval_baseline_sha` and `target_head_sha` are separate fields with
separate refusals. The approval verifier is sealed after its single registration. Targets are
matched by EXACT normalized equality per operation, never by partial matching. Expiry,
revocation, a one-use nonce with replay detection, a risk class, and the distinction between a
standing scope delegation and the per-request grant minted from it are all modelled.

**R-02 / G-2 — observed evidence, not an echo.** `FakeExternal.probe` no longer takes an
attempt id at all: the attempt travels outward only, stamped into the artifact at creation, so
a listing returns it as observed content. The submit adapter is now explicitly UNTRUSTED and a
separate `TrustedObserver` attests to what it listed; the ledger verifies the attestation and
requires a terminating cursor before it will treat a listing as complete. A caller-supplied
`attempt_id` in a result is recorded and refused as self-asserted. An adapter's own rejection
exception is no longer a terminal outcome: a definitive rejection needs a recognised contract
id, the exact attempt, and a cited complete observation showing nothing of that attempt
exists. Both conflict dispositions now require a cited, re-verified observation of this exact
attempt — including `treat_as_failed`, which the predecessor report had wrongly classed as
reduce-only.

**R-03 — the safety gate cannot be laundered.** `reconcile_pending` finally READS
`marker["safety_transition"]`, which `commit` had been persisting all along. For a safety
marker `accept_current_state` is refused outright; the only decisions are `verified_outcome`,
which must cite the marker's exact generation, fence, document digest and observed channel
state, and `accept_and_remain_halted`, which durably commits the halted state as a new
generation BEFORE the gate is cleared. Recovery also requires an authenticated caller. The
boundary matrix is tested at each durable boundary x {ordinary, safety}; the pending CLEAR has
its own ordering contract and its own test. The case where the gate's own write never reaches
the device leaves nothing on disk, and this round asserts exactly that and claims no
automatic detection for it.

**R-04 — recovery identity, both directions and completeness.** The watermark now records
`request_count` and a `history_digest` over every request AND effect, unresolved ones
included, so a reconciliation that omits, substitutes, or quietly drops an unresolved effect
is refused instead of believed. Recovery validates request→review as well as review→request,
so one request id under two reviews can no longer be collapsed silently while the reverse
index keeps both. A store rebuilt from an operator's assertion comes back HALTED and
`activation_barred`, each reconstructed request stamped `operator_asserted_unverified`: it
grants no capability at all and erases no uncertainty.

**R-05 / G-3 — authentication for everything that restores authority.** `renew` requires the
owner token (it prolongs authority), and so do the probe record, not-issued proof, definitive
rejection, both conflict outcomes and the recovery reconciliation. **Only `halt` is
reduce-only**: it is fence-checked and deliberately needs neither a live lease nor the token,
so an owner that has lost its lease can still fail closed. `frozen` is terminal — there is no
transition out of it — and a takeover of a halted, frozen or recovered channel installs a
fence and grants nothing. A clock rollback within one boot, and a lease renewed before this
boot, both fail closed rather than extending anything.

**R-06 — one-use dispatch as a conditional durable transition.** The executor's read-then-act
gate is gone. `Channel.consume_dispatch` checks owner identity, token, fence, live lease,
channel state, request liveness, approved operation/target/baseline/head, canonical effect
identity, the exact marked attempt, the absence of a standing conflict, and that the marker
has not already been consumed — and writes the consumption stamp — all inside ONE locked
durable transaction. The only acceptable channel state is the uncertainty THIS attempt
introduced: a generic halt, or somebody else's unresolved effect, is refused by name. A crash
between the stamp and the call leaves the effect uncertain and not redispatchable. What this
buys is at most one ADMITTED dispatch per attempt locally. External DELIVERY is a different
claim and is not made; the window between the last check and a real call is narrowed and not
closed, and nothing here claims distributed exactly-once.

**The CI blocker.** `README.md:116` carried a single trailing space, which tripped the repo's
own source-whitespace gate (`test_run_logging.RetainedReportWhitespaceExemptionTests`) and
failed all six lanes on `5f48a7e`. It is fixed in this round. The other failure in that run —
`test_os48_pr36_locks.PR36F3MarkerDescriptorTests.test_l5_…`, in two py3.12 jobs — is a
pre-existing product test outside this directory; it was neither touched nor rerun.

## Round 4: the independent-review remediation (IR-001 .. IR-006)

The independent static review of round 3 returned **FAIL / ESCALATED_HOLD** and named six
findings. Each was a place where a gate existed but could still be satisfied by something the
caller controlled. This round closes them in the isolated prototype. Still not product code,
still not installed, still NOT FOR MERGE, still not an implementation PASS.

**IR-001 — the authoritative record, resolved independently.** Round 3 recomputed
`approval_digest` from the binding the caller held, so editing the binding **and** its
integrity field was self-consistent and therefore accepted. The channel now holds an injected
trusted record source (`register_record_source`, the approver's own anchor via
`TrustAnchor.as_record_source`), resolves the authoritative record for the request id from it,
and requires the presented binding to equal it field by field
(`BINDING_NOT_THE_AUTHORITATIVE_RECORD:<field>`, `APPROVAL_DIGEST_NOT_THE_RECORD`,
`NO_TRUSTED_RECORD_SOURCE`, `NO_AUTHORITATIVE_RECORD`). Preconditions the approval declared are
now **enforced** at the effect boundary rather than merely carried
(`PRECONDITION_NOT_AS_APPROVED`).

**IR-002 — evidence independent of the adapter's report.** Round 3's trusted observer called
the adapter's own `probe` and attested to whatever came back, so a dishonest adapter's contents
were laundered into a trusted-looking attestation. `FakeExternal` now separates its
**authoritative record** (`authoritative_listing`, written by `submit`) from its **untrusted
reporting surface** (`probe`, which a test can make lie with `lie_next`), and `TrustedObserver`
reads the authoritative record. An adapter that fabricates, under-reports or misstates
completeness can no longer influence what is attested — proven in both directions.

**IR-003 — no accessible path clears a safety gate prematurely.** `clear_gate()` was reachable
with no argument at all. A safety marker now requires the receipt that `validate_recovery`
mints, and `verified_outcome` no longer trusts the operator's citation: it is checked against
the **document actually on disk** — generation, fence, digest and channel state
(`RECOVERY_*_NOT_ON_DISK`, `RECOVERY_DOCUMENT_IS_NOT_THE_MARKED_ONE`,
`SAFETY_GATE_NEEDS_VERIFIED_RECOVERY`). The unobservable case — a marker write that never
reached the device — remains an explicitly stated physical limitation and implies no safe
automatic resume.

**IR-004 — an ambiguous clock is not authority.** Round 3 refused only a large rollback,
because the result still looked expired. A rollback of one second just past the last renewal
produced a negative elapsed time and therefore looked **live**. Any observation at or before
the recorded renewal is now ambiguous and fails closed.

**IR-005 — an explicit STOP is independent of attempt uncertainty.** `halt` now latches
(`halt_latched`), and the state recomputation never clears a latch. Round 3 recomputed the
channel state from effect outcomes alone, so the sequence *explicit halt → negative
observation → confirming observation* went `halted → halted_unknown_effect → active`: an
operator's STOP erased by an effect resolving. It now stays `halted` throughout, across a
reopen, and a successor that takes the lease inherits the stop and gains nothing.

**IR-006 — a terminal failure is not permission for the next attempt.** Round 3 let any effect
whose outcome was `not_issued_proven` or `definitively_rejected` be re-intended under the
**original** grant. A fresh attempt now needs its own attempt-specific authorization, resolved
from the trusted record source and naming this request, this canonical effect identity and the
attempt ordinal, with an unused, unexpired, unrevoked nonce (`REISSUE_NOT_AUTHORISED`,
`NO_AUTHORITATIVE_REISSUE_RECORD`, `REISSUE_EFFECT_MISMATCH`, `REISSUE_ORDINAL_MISMATCH`,
`REISSUE_EXPIRED`, `REISSUE_REVOKED`, `REISSUE_REPLAYED`). The previous attempt and its
evidence are preserved in `attempt_history`, never overwritten.

## Reproducing, offline, with no network and no credentials

    cd review/control-sensor-persistence-prototype-001
    # the corrected candidate: everything passes (230 tests)
    PYTHONPATH="$PWD/candidate/src:$PWD/candidate/tests" \
      python3 -m unittest discover -s candidate/tests -p 'test_*.py'
    # the same counterexamples against the ORIGINAL bytes: they fail, which is the evidence
    PYTHONPATH="$PWD/original/src:$PWD/candidate/tests" \
      python3 -m unittest test_findings_p01_p10
    # and the residual ones against the round-1 candidate, from this branch's git history:
    #   git show 6e5b90c:review/control-sensor-persistence-prototype-001/candidate/src/...

Recorded environment: CPython 3.11.8 (Clang 14.0.6), macOS 26.5.2, arm64. `F_FULLFSYNC` is
present (constant 51) and the call succeeds, so the default full-flush path was exercised
natively here — see `evidence/platform_fullfsync.log`. The reviewer's Linux reproduction had
to substitute `fsync`, because the constant does not exist there; that substitution is a
portability measure and is **not** evidence about macOS durability.

## Results

| run | result |
|---|---|
| original snapshot, its own 58 tests (`evidence/original_snapshot_own_suite.log`) | `Ran 58` `OK` |
| the ten counterexamples vs ORIGINAL (`evidence/prefix_findings_original_snapshot.log`) | `Ran 26` `FAILED (failures=24)` |
| candidate, full suite x3 (`evidence/candidate_full_run_{1,2,3}.log`) | `Ran 84` `OK` each |
| candidate, per module | findings 26, storage 19, ownership 16, authority 12, effect boundary 11 — all OK |
| fake-effect counts, both trees (`evidence/effect_counts_{original,candidate}.log`) | see below |
| **round 3** candidate, full suite x3 (`evidence/c004_full_run_{1,2,3}.log`) | `Ran 193` `OK` each |
| **round 3** counterexamples vs the round-2 candidate (`evidence/prefix_integrated_003_prior_candidate.log`) | `Ran 47` `FAILED (failures=22, errors=15)` |
| **round 3** unsafe-sequence probe, both trees (`evidence/integrated_003_probe_{prior,candidate}.log`) | see below |
| **round 3** platform facts (`evidence/c004_platform.log`) | CPython 3.11.8, macOS 26.5.2 arm64, `F_FULLFSYNC` 51 returns 0 |
| **round 4** candidate, full suite x3 (`evidence/c005_full_run_{1,2,3}.log`) | `Ran 230` `OK` each |
| **round 4** counterexamples vs the round-3 candidate (`evidence/prefix_ir_004_prior_candidate.log`) | `Ran 37` `FAILED (failures=15, errors=12)` |
| **round 4** six-finding probe, both trees (`evidence/ir_004_probe_{prior,candidate}.log`) | see below |
| **round 4** platform facts (`evidence/c005_platform.log`) | CPython 3.11.8, macOS 26.5.2 arm64, `F_FULLFSYNC` 51 returns 0 |

### Fake-effect counts, measured rather than asserted

`candidate/tests/effect_counts_probe.py` runs the four unsafe sequences against each tree and
counts what the in-memory fake actually received:

| sequence | original | candidate |
|---|---|---|
| P-01 merge under a VERIFY_ONLY request | completed, **1** merge call | refused `OutOfScope`, **0** calls |
| P-02 effect after the request completed | completion accepted, **1** call | refused `InvalidTransition` at completion |
| P-08 effect on an expired lease | completed, **1** call | refused `LeaseExpired`, **0** calls |
| P-10 same logical effect under a new id | completed, **2** calls / **2** artifacts | refused, **1** call / **1** artifact |

84 = the 58 original tests (none deleted) + 26 new counterexamples. Two of the 26 pass
against the original as well and are reported as such rather than claimed as finds:
`test_supplement_two_file_descriptions_really_contend_for_the_lock` is a declared supplement,
and `test_an_uncertain_effect_cannot_be_reissued_under_a_new_name` was already prevented by
the original's halt invariant — the genuine P-10 counterexample is the confirmed-effect case.

## Existing tests that were changed, and why

No test was deleted and no assertion was relaxed. Each change below was forced by a finding,
and in every case the original assertion is retained after the new gate:

* `tests/harness.py` — the fixture scope now states its operations and targets, because the
  corrected channel binds capability into the ledger (P-01). The type is the fixture-only
  `PROTOTYPE_FIXTURE`; no protocol type gained any capability.
* `test_authority_dedupe.py` — authorization now goes through an explicit trust anchor
  (P-01), and "completed" is reached through the state machine (P-02).
* `test_storage.py` — six tests now assert the recovery gate first and then their original
  claim after an explicit reconciliation (P-06); the state-loss test asserts `StateLost` and
  the watermark-respecting restart instead of a fence reset (P-07).
* `test_ownership_handoff.py` — the poller is given the clock because the quiet window is
  derived (P-09); the "queued callback is harmless" test now asserts the honest model, in
  which such a callback still admits and therefore invalidates the stop proof.
* `test_effect_boundary.py` — unchanged in rounds 1 and 2.

### Round 3

No test was deleted and no assertion was relaxed; the 112 tests of round 2 all still run and
all still pass. Four of them had expectations that the new gates make obsolete, and each is
replaced by a STRICTER claim rather than a weaker one:

* `test_effect_boundary.test_definitive_rejection_allows_a_fresh_effect` — previously accepted
  the ADAPTER's own exception text as a terminal outcome. It now asserts that the attempt
  stays uncertain and halted on the adapter's word alone, and that a fresh effect becomes
  legal only after an authenticated owner records the rejection with a recognised contract and
  a cited complete observation. Same point, more required of it.
* `test_findings_r01_r06.R01…test_the_approved_sha_is_enforced_at_the_effect_boundary` — the
  refusal is now `TARGET_HEAD_MISMATCH` rather than `PRECONDITION_SHA_MISMATCH`, because the
  approval baseline and the target head are no longer the same field.
* `test_findings_r01_r06.R04…test_recovery_rebuilds_both_directions_of_identity` — a recovered
  store is now non-activatable, so the refusal that fires first is the channel state. The test
  asserts what actually happens, plus the new `activation_barred` and provenance stamp, rather
  than the replay refusals it could no longer reach.
* `test_storage.test_both_absent_after_previous_initialisation_versus_deliberate_new_init` —
  now also asserts that a SUBSTITUTED history is refused by the watermark, and recovers with
  an explicitly empty history the watermark agrees with.

Fixture changes, all of which make the suites stricter: `harness.py` builds the canonical
anchor record (every authoritative field, separate baseline and head, expiry, nonce) and
registers the trusted observer; every suite that confirms an effect now observes through
`TrustedObserver` instead of the submit adapter; every restoring transition in the tests
presents the owner token.

### Round 4 test changes

The 193 tests of round 3 all still run and all still pass. Three had to be re-wired for the
new APIs, each strictly: `test_authority_dedupe` hands the approver's anchor to admission so
the record source is the approval itself; `test_effect_boundary`'s rejection test now obtains
an attempt-specific reissue authorization and additionally asserts that the previous attempt is
preserved in `attempt_history`; and the structural G-2 assertion now proves the trusted observer
does **not** query the untrusted adapter at all, which is stronger than the old "no attempt id
was sent". One fixture default changed: a safety gate is cleared with `accept_and_remain_halted`
by default, because `verified_outcome` is only available when the marked write is actually the
document on disk — a halt that failed before its first replace can never satisfy it.

    test_ir_004_findings.py             37  IR-001..IR-006 counterexamples + positive controls

### New test modules (round 3, 81 methods)

    test_integrated_003_authority.py    25  R-01/G-1, T-N1..T-N13, N1..N5, delegation/expiry/
                                            revocation/nonce/sealing, normalized targets
    test_integrated_003_evidence.py     18  R-02/G-2, N6..N9, dishonest adapter, corrected P6
    test_integrated_003_safety.py       17  R-03 gate, the crash boundary matrix, R-04 N11..N13
    test_integrated_003_dispatch.py     18  R-06 one-use dispatch, R-05/G-3, X1/X4/X6
    test_integrated_003_two_process.py   3  two REAL processes on a filesystem barrier

### Round 3 measurements, before and after

Measured by `tests/integrated_003_probe.py` against both trees, not asserted:

| unsafe sequence | round-2 candidate `5f48a7e` | round-3 candidate |
|---|---|---|
| admit a request whose targets the anchor never approved | **ADMITTED** with `allowed_targets=[{pr:41},{pr:42},{pr:999}]` | refused `SCOPE_NOT_THE_APPROVAL:allowed_targets` |
| confirm on a result whose attempt the prober supplied | **`confirmed`** | `issued_or_uncertain` |
| drive ONE marked attempt through dispatch twice | **2 fake calls** | second refused `DispatchRefused`, **1 fake call** |
| clear a gate armed by a FAILED HALT with `accept_current_state` | **CLEARED** (the flag was persisted but never read) | refused `SAFETY_GATE_NOT_LAUNDERABLE` |

Counterexample classification, so the evidence is not inflated: of the 37 round-3 counterexample
outcomes against the round-2 candidate, **22 are behavioural reproductions** (the gate simply
did not exist, or named a different reason) and **15 are API or shape differences** — missing
classes, changed signatures, and two whole modules that cannot import `TrustedObserver`
because the prior tree has no such component. Only the 22 are evidence of a defect.

### Round 4 measurements, before and after

Measured by `tests/ir_004_probe.py` against both trees, not asserted:

| finding | round-3 candidate `1710826` | round-4 candidate |
|---|---|---|
| IR-001 edit the binding **and** recompute its digest | **ADMITTED** with `allowed_targets=[{pr:999}]` | refused `BINDING_NOT_THE_AUTHORITATIVE_RECORD:allowed_targets` |
| IR-002 dishonest adapter fabricates a matching listing | **`confirmed`** | `issued_or_uncertain` |
| IR-003 lower-level `clear_gate()` on a failed-halt gate | **CLEARED**, gate gone | refused `SAFETY_GATE_NEEDS_VERIFIED_RECOVERY` |
| IR-004 one-second rollback past the last renewal | lease **live: True** | live: `False` |
| IR-005 explicit halt → negative observation → confirming one | `halted` → `halted_unknown_effect` → **`active`** | `halted` → `halted` → `halted` |
| IR-006 re-intend after a terminal failure on the old grant | **PERMITTED** a new attempt | refused `REISSUE_NOT_AUTHORISED` |

Classification of the 27 round-4 counterexample outcomes against the round-3 candidate:
**15 behavioural reproductions** (every one of the six findings is represented) and **12 API or
shape differences** — a new method, a new keyword argument, a new state field. Only the 15 are
evidence of a defect. One test that *looked* like a reproduction was not: the declared
precondition case was initially refused on the prior tree by the unrelated target-head gate, so
it was rewritten to pin the head and vary only the declared precondition, which isolates the
gate under test and genuinely reproduces.

## Limitations, unchanged or newly stated

* Crash, power loss and device flush are **modelled** by injected syscall failures. Nothing
  was induced, and real-device durability stays unproven.
* Lock contention is proven between two independent file descriptions, not two processes.
* Stage 4 — migration, activation, restart — is **not implemented**. The stop proof models
  its own boundary and cannot verify that a real Coordinator stopped.
* Total loss of the identity watermark together with the state is physically undetectable
  from the filesystem; a bare directory is therefore initialisable and must be treated as
  unverified provenance.
* Cross-system exactly-once is still not claimed.
* The dispatch gate narrows the window between the local check and the external call. It
  does **not** close it, and nothing here claims otherwise; an effect that may have been
  issued stays uncertain and halts the channel.
* These are the author's own runs. A review-only PR is evidence, **not** merge authorization,
  not an independent PASS and not a FAR.

## Sanitisation

Only local absolute paths were rewritten in the logs (`<candidate>`, `<original>`, `<home>`);
no test output was otherwise altered. No credential, token, session transcript, live ledger
or sensor state, cache or unrelated file is included.
