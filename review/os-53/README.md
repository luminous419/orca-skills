# OS-53 — external review package

Temporary directory holding **review copies** of two ANALYSIS-only orchestration runs for OS-53 ("Deliver an Orca-independent
`worker-reviewer-orchestration` Skill"). The source of truth is `artifacts/runs/<run>/` (untracked, immutable). This directory is
meant for external review and is expected to be deleted before the final merge to `main`. See `MANIFEST.md` for per-file sha256 of
original and copy.

Baseline for both runs: `main` @ `bd49055acf1555fc79ae563008aee9b9f6ffd3dc` (== origin/main). No tracked file was changed by either
run; no commit, push, PR or Jira action was taken by them.

## What to read, in order

1. `run_90b683d9214e/ORIGINAL_REQUEST.md` — the user's revision request (verbatim). §1 gives the four user-approved product decisions
   D1–D4; §4 the eight required independent-review findings ER-001..008; §5 the Jira snapshot (OS-46/47/51/52/53).
2. `run_90b683d9214e/ANALYSIS.md` — the revised 16-section analysis (final state after 3 phase-review iterations). Every material
   conclusion carries a tag (사실 / 추론 / 가설 / 설계 제안 / 미검증) and a disposition relative to the prior analysis
   (REUSED / REVALIDATED / REVISED / WITHDRAWN / UNVERIFIED), with `path:line` citations at the baseline.
3. `run_90b683d9214e/ANALYSIS_DELTA.md`, `PRODUCT_DECISIONS.md`, `DEPENDENCY_MATRIX.md`, `PROVENANCE_VALIDATION.md` — supporting
   deliverables (ER dispositions; D1–D4 authority; Jira requirements vs source, BUG-A..F, work packages, Internal A / Internal B /
   Product RC; input identity, baseline drift, R1/R2 evidence review).
4. `run_90b683d9214e/REVIEW_ANALYSIS.md`, `REVIEW_ANALYSIS_iteration2.md`, `REVIEW_ANALYSIS_iteration3.md` — independent phase
   reviews (FAIL, FAIL, PASS) by a different model/CLI than the Worker.
5. `run_90b683d9214e/FINAL_REVIEW.md` — the fresh Final Adversarial Review: **content verdict PASS, global verdict FAIL** on one
   Coordinator-conduct finding (R1, see below).
6. `run_90b683d9214e/FINAL_RESULT.md` — the Coordinator's final report (status ESCALATED, full lifecycle ledger, disclosures).
7. `run_90b683d9214e/evidence/` — reproducible stdlib probes and their outputs (OS-47 47-4 deadline/readiness; composition-record
   binding; 47-2 migration NDJSON reader; R1 publication-path trace; 47-8 preview surface trace; prior-run digest snapshots).
8. `run_cbeaf0ab09ba/` — the **prior** run (first full ANALYSIS; ESCALATED). Useful for comparison: its `ANALYSIS.md`,
   five phase reviews, `FINAL_REVIEW.md` (R1/R2 Coordinator-conduct findings) and `FINAL_RESULT.md`.

## Outcome in one paragraph

Both runs ended **ESCALATED / OUT_OF_SCOPE_FINAL_REVIEW_FINDING**, not COMPLETED. In the second run the analysis *content* passed both
the phase gate and the Final Adversarial Review; the global gate failed only because the Coordinator published decision-ledger records
through a run-scoped helper (`run_90b683d9214e/coordinator/publish_gate_record.py`) rather than the repository's official B2/B3
publication path, which a CLI-driven Coordinator cannot invoke — a structural gap the analysis itself identifies (BUG-E). In the first
run the content also had no FAR-level defect; it failed on two Coordinator-conduct findings (a published ledger record moved and
re-sequenced; real home paths in task specs).

## Key revised conclusions (second run)

- D2 moves the release cut: **Internal A** (compliant cross-command standalone routing, immutable binding, existing admission rules)
  → **Internal B** (OS-52 model catalog, configuration resolution, verified model + effort, same-command distinct-model admission)
  → **Product RC** (A + B + no-Orca installed-Skill E2E + safety + compatibility). "WP-0..11 is a complete product" is withdrawn.
- A role→profile resolver alone binds nothing; the OS-14 launch lease and `driver_type_id` already in the baseline are reused (WP-5).
  The composition record content-binds its stored fields; the remaining gap is external document content and recomputed projections.
- Model/effort **verification** applies to every materialized selection, cross-command included (WP-13 widened); Gate A's
  capability precondition stays first; pending pairs are admitted before first task delivery.
- OS-47: 47-4 (readiness returns `ready` after deadline expiry) and 47-2 (migration reader discards the valid prefix) are **confirmed
  outstanding and release-blocking** by direct probe; 47-8 release-blocking unverified; only 47-1/47-9 safely deferred.
- The Decision Policy/Gate closed-key mismatch (BUG-A) is a P0 prerequisite; OS-51 CI restoration is a merge prerequisite.
- No genuine new user decision remains (D1–D4 are applied); DG-1 is a design-surface proposal inside D2.

## Redaction notice

Eleven `TASK_*.md` files under `run_cbeaf0ab09ba/` are **presentation copies**: the real home-directory prefix was replaced with
`/Users/<user>/`; `MANIFEST.md` lists both digests (`redacted_copy`). Two files under `run_90b683d9214e/` (`FINAL_REVIEW.md` and the
`final_review_audit/**/report.md` snapshot) had their Markdown two-space hard line breaks replaced by backslash hard breaks so the
repository's source whitespace gate (`git diff --check`, which exempts only `artifacts/runs/**`) passes; rendering is unchanged
(`whitespace_normalized_copy`). All other files are byte-identical to their originals (`identical`). No credentials, dispatch
capability tokens or other secrets are present in either run.

## Questions a reviewer could usefully answer

1. Is the Internal A / Internal B / Product RC cut, and the OS-52 ↔ OS-53 ownership boundary, coherent and free of circular dependency?
2. Are the ER-002 binding layers and the ER-003 two-stage admission/verification model sound against the cited code?
3. Are the OS-47 classifications (release-blocking vs deferred) justified by the probes and traces in `evidence/`?
4. Is the R1 reading of the second FAR (helper ≠ official publication path → escalate) the right reading of the contract, and what is
   the minimal supported publisher that would close BUG-E?
5. Anything in §15 (unverified claims U9–U17, experiments E1–E4) that should be promoted to a blocker or demoted?
