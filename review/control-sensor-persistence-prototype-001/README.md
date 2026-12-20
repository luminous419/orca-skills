# NOT FOR MERGE — Control Channel sensor persistence prototype, review-only evidence

This directory exists so the isolated prototype can be reviewed on GitHub instead of by
passing a ZIP around by hand. **It is evidence, not a change.** Nothing here is product code,
nothing here is installed, nothing here runs in CI, and this branch must never be merged.

| | |
|---|---|
| REQUEST_ID | `CONTROL-SENSOR-PERSISTENCE-FIX-001` |
| Type | `EXECUTE_ONCE / ISOLATED_PROTOTYPE_CORRECTION_AND_REVIEW_ONLY_PR` |
| Source review | https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6428711663 |
| Predecessor | `CONTROL-SENSOR-PERSISTENCE-EVIDENCE-001` — https://github.com/luminous419/orca-skills/pull/41#issuecomment-7881442597 |
| Original candidate report | https://github.com/luminous419/orca-skills/pull/41#issuecomment-7870373310 (review [6424744262](https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6424744262)) |
| Design rounds | reports 7869877685, 7869995876, 7870152366 |
| Baseline main | `7be8828cc697d5dc702cd30488dd3df2489f24a4` (this branch's base) |
| Original archive SHA-256 | `d844c0f3f1254028534432d9e595e362cd82f9e09452370370ba8a9d60aaf078` |

## Layout

    original/src, original/tests   the exact reviewed snapshot, byte-for-byte
    candidate/src, candidate/tests the corrected candidate (002)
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

## Reproducing, offline, with no network and no credentials

    cd review/control-sensor-persistence-prototype-001
    # the corrected candidate: everything passes
    PYTHONPATH="$PWD/candidate/src:$PWD/candidate/tests" \
      python3 -m unittest discover -s candidate/tests -p 'test_*.py'
    # the same counterexamples against the ORIGINAL bytes: they fail, which is the evidence
    PYTHONPATH="$PWD/original/src:$PWD/candidate/tests" \
      python3 -m unittest test_findings_p01_p10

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
* `test_effect_boundary.py` — unchanged.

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
* These are the author's own runs. A review-only PR is evidence, **not** merge authorization,
  not an independent PASS and not a FAR.

## Sanitisation

Only local absolute paths were rewritten in the logs (`<candidate>`, `<original>`, `<home>`);
no test output was otherwise altered. No credential, token, session transcript, live ledger
or sensor state, cache or unrelated file is included.
