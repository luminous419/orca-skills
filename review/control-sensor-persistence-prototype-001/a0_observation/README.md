# A0 passive observation fixture — NOT FOR MERGE

This is disconnected, synthetic-only evidence for independent review. It has no
Executor, Authority, operational sensor, GitHub client, scheduler, dispatch,
ownership, grant or recovery integration. Existing IR-001–006 and broader
execution/handover findings remain open. Passing these tests is not an independent
code review, a FAR, production acceptance or merge authorization.

Request: `CONTROL-SENSOR-PERSISTENCE-PHASE3-A0-IMPLEMENT-007`, source review
[6433643188](https://github.com/luminous419/orca-skills/pull/41#pullrequestreview-6433643188).
Design: [7898123630](https://github.com/luminous419/orca-skills/pull/41#issuecomment-7898123630),
with the bounded A0 design disposition in the implementation review.
Baseline candidate: `fcc1f474fc702556e0bbc73ba9b4dabd7b30159a`.
Base main: `7be8828cc697d5dc702cd30488dd3df2489f24a4`.

The initial implementation request was BLOCKED before code execution because the
fixture storage prerequisite had not been directly confirmed in the Codex session.
The user subsequently confirmed caller-owned `TemporaryDirectory` storage with a
new dedicated child root, and delegated recommended implementation choices within
the isolated A0 scope. The prior disposition is retained in the session history;
this is the first actual implementation, not a duplicate execution. All other
session limits and independent review requirements remain in force.

## Boundary

Only this `a0_observation/` subtree is changed. The parent README and manifest,
`original/`, `candidate/`, and previous `evidence/` are unchanged. The parent
manifest continues to describe its original 81 files; it does not cover A0.
This package's own `MANIFEST.sha256` covers its files except itself.

The dependency graph is:

```text
synthetic test -> model -> standard-library parsing/digests
synthetic test -> ledger -> model + specified temporary fixture files/lock
synthetic test -> classification -> immutable observation values
```

Production modules never consume these outputs. There are no adapter callbacks,
dynamic loading/code execution, configuration or credential reads, network APIs,
subprocesses, process creation, operational default paths or automatic recovery.
Fault injection is a closed `Failpoint` enum, not a callback. Tests contain their
own mocking and controlled fixture corruption; those operations are not A0 APIs.

## Input and identity

`observe` accepts a plain dictionary with exactly these fields:

```text
repository, pr_number, kind, original_numeric_id, body, author,
source_state, source_commit, source_revision, parent_review_id, path, line,
observed_at, delivery_id, complete, body_length, queried_pr_head
```

The key is `(lowercase repository, PR number, kind, original numeric ID)`.
Kinds are `issue_comment`, `review`, and `review_comment`; the same numeric ID in
different kinds denotes different events. IDs must be actual positive integers
up to 2^63-1 (not bool, float or string). Repository syntax is ASCII owner/name.
Inline metadata is mandatory for inline comments and explicitly null otherwise.
Review/inline source commits are 40 hex characters; issue comments may use null.
`source_revision` may be null: reviews are not assumed to expose `updated_at`.

Body bytes are UTF-8, with no whitespace, newline or Unicode normalization. An
empty body is valid; an absent body is not. `complete` must be true and the stated
UTF-8 byte length must match. These assertions cannot authenticate completeness
against a real remote source; the input is synthetic. Dates are timezone-bearing
ISO timestamps normalized to UTC. Neither source state, author, date nor text
grants trust. Unknown fields/states, duplicate JSON keys and nonfinite JSON
constants are refused.

Canonical JSON uses sorted keys, compact separators, UTF-8, `ensure_ascii=False`
and `allow_nan=False`, for this closed schema only. Content digests use SHA-256
with `A0-CONTENT-v1` plus a zero byte as the domain. Delivery ID, observation time
and queried PR head do not enter content identity. Frame digests use the distinct
`A0-FRAME-v1` domain and exclude their own digest field. They are checksums, not
authentication or trusted provenance.

- Same key and identical content: `DUPLICATE`, no bytes appended.
- Same key and changed content: a separate immutable revision. Its predecessor
  identifies the previously observed revision, not a proven source chronology.
- A -> B -> A: the original A is returned with
  `VARIANT_REOBSERVED_ORDER_UNKNOWN`. It is not declared the latest remote state.
  Recording every delivery or reobservation time is deliberately unsupported.
- An optional `expected_digest` must match the internally computed digest.
- Classification is a pure view. Leading `REPORT_ONLY / ID` (with an optional
  Markdown heading prefix) takes precedence over quoted request identifiers.
  Only a single supported `REQUEST_ID:` declaration in a review yields
  `REQUEST_CANDIDATE_METADATA`. Other text is unclassified or conflicting.
- Multiple events claiming one request ID, or one event's revisions claiming
  different request IDs, retain conflict labels across the whole history.
  Claimed completed/PASS/APPROVED states never become permissions or transitions.

Limits: 64 KiB body, 128 KiB encoded frame, 8 MiB ledger, 10,000 revisions.
Canonical encoded size is checked before writing; no truncation is used to fit.

## API and file lifecycle

```text
create_new(temp_root, ledger_id) -> handle
open_existing(temp_root, expected_checkpoint) -> handle
inspect_existing(temp_root) -> Inspection
handle.checkpoint -> Checkpoint
handle.observe(event, *, failpoint=Failpoint.NONE, expected_digest=None)
    -> Observation(status, revision, checkpoint, diagnostics)
handle.snapshot() -> tuple of frozen Revision values
classify(snapshot) -> tuple of frozen CandidateLabel values
handle.close()
```

`temp_root` is an absolute, canonical string path below a caller-owned temporary
parent, with no symlink components, empty components, `.` or `..`. On macOS the
caller should resolve the temporary parent first because `/var` can be a symlink.
The child root must not already exist for `create_new`; existing roots can only
be opened or inspected. The caller supplies a synthetic 32-character lower-case
hex ledger ID. No production storage destination is selected by this API.

Only `ledger.jsonl` and `writer.lock` are created. Initialization exclusively
creates the child, lock and header, then syncs files, root and parent directory.
Failed initialization is preserved, not deleted or overwritten. JSONL begins with
a versioned header, followed by sequence-linked immutable frames. Complete schema,
canonical encoding, checksums, identity, sequence and revision relationships are
validated over the entire file before an operation. A valid prefix is insufficient.

A checkpoint is the caller-held `(ledger_id, last_seq, last_frame_digest)` from a
successful response. `open_existing` requires exact equality. Inspection is read
only and returns `UNACKNOWLEDGED` or a refusal with offset; it never manufactures a
checkpoint for resuming writes. A caller can lie about its checkpoint, so this is
not an authority store or adversarial trust boundary.

States are OPEN, FAULTED and CLOSED. A storage error latches FAULTED; that handle
cannot resume. Invalid inputs are rejected before append and do not require
destroying an otherwise healthy handle. Close only closes descriptors/releases
the lock, and never flushes buffered work or retries an append.

## Append and crash semantics

The complete frame is appended and file `fsync` succeeds before a new success
checkpoint is returned. Short writes finish the remaining bytes; a write or sync
error is not retried. A complete visible tail is not an acknowledgement.

| Boundary | Refusal or allowed next observation |
|---|---|
| Before any write, bytes unchanged | Old checkpoint can reopen; explicit resubmission required |
| Partial frame or missing final newline | `INCOMPLETE_TAIL`; preserve bytes, no truncate |
| Full frame before sync, or sync failed | Old checkpoint gives `UNCERTAIN_SUFFIX` |
| Sync succeeded but response not received | Old checkpoint still gives `UNCERTAIN_SUFFIX` |
| Response checkpoint retained | Exact validated checkpoint can reopen |
| File shorter/different than caller checkpoint | `CHECKPOINT_MISMATCH` |
| Missing root, lock or data | `STORAGE_LOST`; no auto-create |
| Replaced file/root, symlink, nonregular file or hardlink | Refusal; no external target mutation |
| Bad schema/digest/sequence/duplicate frame | `CORRUPT_STORAGE`, with evidence offset |
| Unknown format or unsupported lock/sync | Refusal, no weaker fallback |

Open handles compare root/lock/data identity before access and verify the ledger
against the retained checkpoint. A process-local registry, nonblocking operation
guard and advisory `flock` refuse concurrent writers. Creation/open use directory
descriptors, no-follow flags, exclusive file creation, and regular-file/link-count
checks. These measures assume a caller-owned fixture and cooperative local writers;
they do not eliminate adversarial OS-level path replacement races.

## Evidence and reproduction

Tested: CPython 3.11.8, macOS 26.5.2, arm64. The support claim is limited to this
single-process, local POSIX fixture model. Cross-process exclusion, NFS, real power
loss, storage cache behavior, production durability and distributed exactly-once
are not proven. A fully consistent forged ledger plus forged caller checkpoint
can pass structural checks; its data remains inert. Total history loss cannot be
recovered or authenticated by A0.

From the parent `review/control-sensor-persistence-prototype-001/` directory:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=a0_observation/src:a0_observation/tests \
  python3 -B -m unittest discover -s a0_observation/tests -p 'test_*.py' -v
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=candidate/src:candidate/tests \
  python3 -B -m unittest discover -s candidate/tests -p 'test_*.py' -v
```

`evidence/a0_tests.log` records 75 passing tests. The embedded mutation controls
actually disable append, dedupe and revision preservation independently: each
produces exactly one expected assertion failure and zero errors. The outer suite
passes only when it detects those failures. Corresponding unmutated controls must
pass. No runtime code is dynamically compiled for these controls.

| Contract | Tests |
|---|---|
| A01 input/limits; A02 identity; A05 namespaces; A08 digests | test_model, test_ledger |
| A03 revisions; A04 reobservation; A17 positive lifecycle | test_ledger |
| A06 report/request ambiguity; A07 untrusted claims | test_classification, test_model |
| A09 write/sync boundaries and initialization failure | test_faults |
| A10 checkpoint, loss, symlink/replacement containment | test_ledger |
| A11 handles, threads, independent lock descriptions | test_ledger, test_faults |
| A12 corruption/inspection; A13 consistent forgery | test_faults, test_ledger |
| A14 import/call audit and zero external attempts | test_isolation; every FixtureCase has forbidden-call spies |
| A15 prior evidence and reverse-consumer audit | test_isolation |
| A16 actual negative mutation controls and positives | test_isolation |

The positive I/O trace observes two allowed local fixture writes (header and
observation), and exactly zero forbidden external call attempts. Fixture tests
also refuse socket/process/environment-query calls. Static analysis checks the
four production modules, and scans 285 existing Python files for reverse
consumption. The old manifest remains 81/81 exact. These are the author's executed
tests and source checks, not independent verification of arbitrary Python or OS
behavior. The legacy 230-test regression is run separately and recorded in
`evidence/candidate_regression.log`; product CI is a separate result and does not
discover the A0 suite.

No independent Claude reviewer was run in this implementation. External independent
code review remains required. Do not treat these test results as that review.

## Rollback and unresolved work

There is no activation or operational rollback action: nothing consumes A0. Keep
all previous candidate/evidence history. Any later withdrawal from the review branch
must preserve evidence and use an explicitly authorized ordinary revert, not shared
history rewriting. A0 never repairs, truncates, resets, deletes or reissues a ledger.
TemporaryDirectory cleanup is performed only by the test caller for its own fixture.

Authority, execution, lease/ownership, recovery, handover, real sensor persistence,
freshness policy, Phase 3b/3c and Stage 4 remain excluded and unresolved.
