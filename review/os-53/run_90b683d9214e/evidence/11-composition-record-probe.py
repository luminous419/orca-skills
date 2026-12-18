#!/usr/bin/env python3
"""Prompt-composition binding probe — run_90b683d9214e, F-002 (written in iteration 2,
made REPRODUCIBLE in iteration 3 per review finding F-005).

Read-only, stdlib-only, and now genuinely DETERMINISTIC: every emitted value is a function
of this file and of the repository at HEAD, so two runs are byte-identical. Establishes
WHICH prompt/policy inputs the content-addressed composition record actually binds, and
which are re-read or recomputed OUTSIDE it, so ER-002's immutable-policy claim can be
narrowed to the second group.

Three categories, per F-002's Required Action:
  (a) stored scalar/mapping inputs  -- in the record, in its digest, in its archive
  (b) external document/code content -- only a PATH is bound; the bytes are re-read
  (c) resolved projections           -- recomputed from (a)+(b) at every render

ITERATION-3 FIX (F-005). The iteration-2 version passed a `tempfile.TemporaryDirectory`
path as the record's `project_root`. `prompt_composition_record` stores that path
(`launcher.py:1574-1575`), `prompt_composition_payload` serialises the whole record and
`prompt_composition_digest` hashes that serialisation -- so the RANDOM temp path landed
inside the digest and `a_digest` differed on every run (committed `365f158e95f938fd`; the
reviewer's three reruns `7bf638742dd23cf2`, `fdb0bb4d18ddd74d`, `582cb51f0dd5d747`). The
record under test now uses the FIXED neutral absolute string `PROBE_PROJECT_ROOT` below --
a probe input, never a real path, and deliberately one that need not exist, since
`Path(...).resolve()` on an absolute path returns it unchanged. The temporary directory is
still used, but only as the ARCHIVE BASE, which the record never contains. No substantive
assertion changed: the same equality, inequality, round-trip and tamper-refusal checks run
over the same production functions.

Writes only inside a tempfile.TemporaryDirectory. Spawns nothing. Touches no tracked file.

Run:  python3 artifacts/runs/run_90b683d9214e/evidence/11-composition-record-probe.py
"""
from __future__ import annotations

import ast
import inspect
import json
import pathlib
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from scripts.deterministic_workflow import launcher  # noqa: E402

ROLE_TEXT = "BOUND-ROLE-INSTRUCTION-TEXT"

#: F-005. The record under test needs an ABSOLUTE project root, and the record STORES it,
#: so the value must be fixed or the digest is not reproducible. This is a probe INPUT, not
#: a real path, and it deliberately does not exist on any host: `prompt_composition_record`
#: only calls `Path(...).resolve()`, which returns an absolute path unchanged and touches
#: no filesystem. Changing this string changes `a_digest` by design.
PROBE_PROJECT_ROOT = "/probe/composition-record-root"


def main() -> int:
    out: dict = {
        "probe": "prompt-composition-binding",
        "baseline": "bd49055acf1555fc79ae563008aee9b9f6ffd3dc",
        "target": "scripts/deterministic_workflow/launcher.py:1552-1703",
    }

    # ---- (a) what the record STORES ---------------------------------------------------
    # The TemporaryDirectory is the ARCHIVE BASE only. The record's project_root is the
    # FIXED PROBE_PROJECT_ROOT (F-005), because the record stores that value and the digest
    # is taken over the whole record.
    with tempfile.TemporaryDirectory() as tmp:
        rec = launcher.prompt_composition_record(
            "the objective", requested_phases=("analysis",), risk="high",
            project_root=PROBE_PROJECT_ROOT, role_instructions={"WORKER": ROLE_TEXT})
        out["a_stored_fields"] = sorted(rec)
        out["a_role_instructions_in_record"] = rec.get("role_instructions")
        out["a_risk_in_record"] = rec.get("risk")
        out["a_requested_phases_in_record"] = rec.get("requested_phases")
        out["a_project_root_in_record"] = rec.get("project_root")
        out["a_project_root_is_absolute"] = pathlib.PurePosixPath(
            str(rec.get("project_root"))).is_absolute()
        out["a_project_root_is_the_fixed_probe_input"] = (
            str(rec.get("project_root")) == PROBE_PROJECT_ROOT)

        # the digest is over the CANONICAL SERIALISATION OF THE WHOLE RECORD
        payload = launcher.prompt_composition_payload(rec)
        digest = launcher.prompt_composition_digest(rec)
        out["a_role_text_is_inside_the_digested_payload"] = ROLE_TEXT in payload
        out["a_risk_is_inside_the_digested_payload"] = '"risk": "high"' in payload
        out["a_phases_are_inside_the_digested_payload"] = '"analysis"' in payload
        out["a_digest"] = digest

        # mutating ANY of those changes the digest -> a relaunch/recovery mismatch
        mutated = dict(rec, role_instructions={"WORKER": ROLE_TEXT + "!"})
        out["a_digest_changes_when_role_text_changes"] = (
            launcher.prompt_composition_digest(mutated) != digest)
        out["a_digest_changes_when_risk_changes"] = (
            launcher.prompt_composition_digest(dict(rec, risk="medium")) != digest)
        out["a_digest_changes_when_phases_change"] = (
            launcher.prompt_composition_digest(
                dict(rec, requested_phases=["analysis", "plan"])) != digest)

        # archived by digest, then READ BACK AND VERIFIED against the bound digest
        base = pathlib.Path(tmp) / "artifacts"   # filesystem only; never in the record
        launcher.persist_standalone_prompt_composition(base, "run_probe", rec)
        loaded = launcher.load_standalone_prompt_composition(base, "run_probe", digest=digest)
        out["a_archive_round_trip_preserves_role_text"] = (
            (loaded or {}).get("role_instructions") == {"WORKER": ROLE_TEXT})

        # a TAMPERED archive is refused BY NAME against the bound digest
        archive = launcher.prompt_composition_archive_path(base, "run_probe", digest)
        archive.write_text(launcher.prompt_composition_payload(mutated) + "\n",
                           encoding="utf-8")
        try:
            launcher.load_standalone_prompt_composition(base, "run_probe", digest=digest)
            out["a_tampered_archive_refused"] = False
            out["a_tampered_archive_reason"] = ""
        except Exception as exc:  # LauncherError
            out["a_tampered_archive_refused"] = True
            out["a_tampered_archive_reason"] = str(exc).split(":")[0]

    # ---- (b) what is RE-READ from an external path, not content-bound -----------------
    composer_src = inspect.getsource(launcher.build_standalone_prompt_composer)
    out["b_composer_resolves_quality_profile_from_the_root_at_call_time"] = (
        "resolve_quality_profile(root)" in composer_src)
    out["b_composer_reads_a_profile_digest_from_the_record"] = (
        "quality_profile_digest" in composer_src or "profile_digest" in composer_src)
    out["b_record_fields_naming_policy_CONTENT"] = sorted(
        f for f in out["a_stored_fields"]
        if "quality" in f or "policy" in f or "contract" in f or "skill" in f)
    out["b_note"] = (
        "launcher.py:2221-2223 resolves the quality-profile DOCUMENT under the stored "
        "absolute root on every composer build, including the recovery rebuild at "
        ":1688-1703. The record binds the ROOT PATH (a stored scalar, category a); it "
        "carries no digest, copy or archive of the document's BYTES. An INVALID profile "
        "is refused pre-dispatch (INVALID_QUALITY_PROFILE, :2224-2229) -- a real "
        "protection -- but a VALID profile whose content changed under an unchanged root "
        "is re-read and applied with no refusal by name.")

    # the decision policy / Task-Review contracts come from SKILL.md at runtime
    harness_src = (REPO / "scripts" / "orca_runtime_harness.py").read_text()
    tree = ast.parse(harness_src)
    module_level_skill_loads = [
        f"{n.lineno}: {ast.unparse(n)}" for n in tree.body
        if isinstance(n, ast.Assign) and "SKILL_MD" in ast.unparse(n).upper()]
    out["b_skill_md_loaded_at_harness_import"] = module_level_skill_loads
    out["b_resolve_policy_called_per_render"] = (
        "resolve_policy()" in harness_src)

    # ---- (c) what is RECOMPUTED at every render --------------------------------------
    out["c_recomputed_per_render"] = [
        "dispatch_context(...) -> the five contract blocks "
        "(task boundary, reviewer context, quality gate, risk, agent routing)",
        "decision_contract.contract_projection(resolve_policy())",
        "render_worker_contract(...)",
    ]
    out["c_note"] = (
        "composer_from_composition (:1688-1703) rebuilds the renderer from the stored (a) "
        "values, and the renderer then recomputes every (c) block from (a) + the (b) "
        "documents as they are on disk AT THAT MOMENT. No (c) projection is stored or "
        "digested, so a recovered run reproduces them only insofar as (b) is unchanged.")

    out["determinism"] = {
        "reproducible": True,
        "every_emitted_value_is_a_function_of": [
            "this script (PROBE_PROJECT_ROOT, ROLE_TEXT, the fixed objective/phases/risk)",
            "the repository at HEAD bd49055 (the production functions and the sources read)",
        ],
        "no_volatile_input_reaches_the_record": (
            "the TemporaryDirectory is the archive base only; the record's project_root is "
            "the fixed PROBE_PROJECT_ROOT, so prompt_composition_payload and therefore "
            "a_digest are stable across runs (F-005)"),
        "expected_a_digest": "cad7b43a2ef92244",
        "a_digest_matches_expected": digest == "cad7b43a2ef92244",
        "repeated_run_check": "evidence/16-composition-probe-repeat-check.out.txt",
    }

    out["RESULT"] = {
        "a_BOUND": ["objective", "requested_phases", "risk", "project_root (absolute)",
                    "role_instructions (complete mapping, text included)"],
        "b_NOT_CONTENT_BOUND": ["the quality-profile document at the stored root",
                                "SKILL.md / the decision policy and Task-Review contracts "
                                "resolved at runtime"],
        "c_RECOMPUTED": ["every dispatch_context block and contract projection"],
        "correction": (
            "ANALYSIS iteration 1 grouped (a) with (b) and stated that risk, phases and "
            "role-instruction TEXT are not pinned. This probe shows they are stored, "
            "digested, archived, verified against the bound digest and reconstructed, and "
            "that a tampered archive is refused by name. The ER-002 gap is therefore "
            "exactly (b) and everything in (c) derived from it -- not (a)."),
    }
    print(json.dumps(out, indent=2, sort_keys=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
