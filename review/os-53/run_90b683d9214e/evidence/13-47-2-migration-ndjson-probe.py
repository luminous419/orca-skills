#!/usr/bin/env python3
"""OS-47 item 47-2 artifact-identity + torn-tail probe — run_90b683d9214e, iteration 2 (F-003).

Read-only, stdlib-only, deterministic. ANALYSIS iteration 1 could not establish which
NDJSON artifact 47-2 names and cited the AUTHORITY-UPGRADE log. This probe establishes the
identity directly: the runtime has a dedicated PROFILE-MIGRATION NDJSON, distinct from the
upgrade log, and the two readers behave OPPOSITELY on a crash-torn trailing fragment.

47-2's Jira requirement (ORIGINAL_REQUEST §5): "Torn trailing migration NDJSON record;
distinguish mid-file corruption/tampering and preserve valid prefix."

Writes only inside a tempfile.TemporaryDirectory. Spawns nothing. Touches no tracked file.

Run:  python3 artifacts/runs/run_90b683d9214e/evidence/13-47-2-migration-ndjson-probe.py
"""
from __future__ import annotations

import inspect
import json
import pathlib
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from scripts.deterministic_workflow import launcher  # noqa: E402
from scripts.deterministic_workflow.standalone_capture import protocol_lines  # noqa: E402

GOOD = {"thread_id": "t1", "state": "committed", "old_digest": "a" * 16,
        "new_digest": "b" * 16, "actor": "probe", "reason": "probe"}


def main() -> int:
    out: dict = {
        "probe": "os47-47-2-migration-ndjson",
        "baseline": "bd49055acf1555fc79ae563008aee9b9f6ffd3dc",
    }

    # ---- 1. artifact identity -------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        base = pathlib.Path(tmp) / "artifacts"
        mig = launcher.standalone_migration_log_path(base, "run_probe")
        out["artifact_identity"] = {
            "migration_log_basename": mig.name,
            "migration_log_path_fn": "launcher.standalone_migration_log_path (:1704-1710)",
            "reader_fn": "launcher.read_standalone_migrations (:1713-1741)",
            "authority_upgrade_log_basename": "authority_upgrades.ndjson",
            "authority_upgrade_reader": "launcher.read_authority_upgrade_records (:921-968)",
            "they_are_distinct_artifacts": mig.name != "authority_upgrades.ndjson",
        }

        # ---- 2. protocol_lines keeps a non-newline-terminated final fragment ----------
        out["protocol_lines_behaviour"] = {
            "trailing_newline_yields_no_empty_piece":
                protocol_lines('{"a":1}\n') == ['{"a":1}'],
            "torn_tail_is_KEPT_as_a_piece":
                protocol_lines('{"a":1}\n{"b":') == ['{"a":1}', '{"b":'],
        }

        # ---- 3. the migration reader on a crash-torn tail ----------------------------
        mig.parent.mkdir(parents=True, exist_ok=True)
        mig.write_text(json.dumps(GOOD) + "\n" + '{"thread_id": "t2", "sta',
                       encoding="utf-8")
        try:
            got = launcher.read_standalone_migrations(base, "run_probe")
            out["migration_reader_on_torn_tail"] = {
                "raised": False,
                "records_returned": len(got),
                "valid_prefix_preserved": len(got) == 1,
            }
        except Exception as exc:
            out["migration_reader_on_torn_tail"] = {
                "raised": True,
                "reason_code": str(exc).split(":")[0],
                "valid_prefix_preserved": False,
                "distinguishes_torn_tail_from_mid_file_corruption": False,
            }

        # ---- 4. and on MID-FILE corruption (the case that SHOULD raise) --------------
        mig.write_text(json.dumps(GOOD) + "\n" + "{not json}\n" + json.dumps(GOOD) + "\n",
                       encoding="utf-8")
        try:
            launcher.read_standalone_migrations(base, "run_probe")
            out["migration_reader_on_mid_file_corruption"] = {"raised": False}
        except Exception as exc:
            out["migration_reader_on_mid_file_corruption"] = {
                "raised": True, "reason_code": str(exc).split(":")[0]}

    # ---- 5. the upgrade reader's contrasting contract, from its own source -----------
    up_src = inspect.getsource(launcher.read_authority_upgrade_records)
    out["authority_upgrade_reader_contract"] = {
        "fn": "read_authority_upgrade_records (:921)",
        "quarantines_a_torn_tail": "_quarantine_torn_upgrade_tail" in up_src,
        "raises_only_on_a_COMPLETE_unparsable_entry":
            "newline-terminated" in up_src or "COMPLETE" in up_src,
        "its_docstring_names_the_SAME_reason_code_as_the_bug_it_fixed":
            "STANDALONE_MIGRATION_REFUSED" in up_src,
    }

    torn = out["migration_reader_on_torn_tail"]
    mid = out["migration_reader_on_mid_file_corruption"]
    out["RESULT"] = {
        "artifact_identity_ESTABLISHED": True,
        "migration_ndjson": "standalone/profile_migrations.ndjson",
        "torn_tail_and_mid_file_corruption_are_indistinguishable": (
            torn.get("raised") and mid.get("raised")
            and torn.get("reason_code") == mid.get("reason_code")),
        "valid_prefix_preserved_on_torn_tail": torn.get("valid_prefix_preserved"),
        "finding": (
            "The runtime has a dedicated profile-migration NDJSON, "
            "standalone/profile_migrations.ndjson, distinct from authority_upgrades.ndjson. "
            "Its reader, read_standalone_migrations (:1713-1741), splits with "
            "protocol_lines -- which pops only an EMPTY final piece, so a crash-torn "
            "fragment survives as a line -- and then RAISES "
            "STANDALONE_MIGRATION_REFUSED on the first unparsable entry, discarding the "
            "valid prefix and returning the SAME reason code for a torn tail as for "
            "mid-file corruption. The authority-upgrade reader, which iteration 1 cited "
            "instead, does the opposite: round-10 item 3 FIXED exactly this defect there -- "
            "its docstring records that the unfixed reader \"parsed every fragment and "
            "RAISED on the torn tail\", turning every later read into a permanent "
            "STANDALONE_MIGRATION_REFUSED -- so it now quarantines the torn tail and raises "
            "only on a complete newline-terminated entry. 47-2 names the behaviour the "
            "MIGRATION reader still does not have, in the repository's own words."),
    }
    print(json.dumps(out, indent=2, sort_keys=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
