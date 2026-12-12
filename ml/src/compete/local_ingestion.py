"""Blocked CLI and fictional-only in-memory validation prototype.

No path is opened by this module's CLI. Windows parser process containment and
the real-data authorization gate are not implemented.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import data_loader
import data_summary
import disclosure
import fictional_extract
import preprocessing

EXECUTION_BLOCKED = True


def inspect_fictional_archive(source: bytes, *, sheet_adsl: str, sheet_adacrm: str) -> dict:
    """Synthetic fixtures only. Not a resource-contained real-data workflow."""
    digest = hashlib.sha256(source).hexdigest()
    files = fictional_extract.extract_fictional(source, max_files=2, max_member_bytes=5_000_000, max_total_bytes=10_000_000)
    if set(files) != {"adsl.xls", "adacrm.xls"}:
        raise ValueError("unexpected archive inventory")
    adsl = data_loader.read_workbook(files["adsl.xls"], format="xls", sheet=sheet_adsl, required=("subjid",))
    adacrm = data_loader.read_workbook(files["adacrm.xls"], format="xls", sheet=sheet_adacrm, required=("subjid", "rrydl"))
    consistency = preprocessing.identifier_consistency(adsl, adacrm)
    if any(consistency[k] for k in ("left_missing", "right_missing", "left_duplicates", "right_duplicates", "left_only", "right_only")):
        raise ValueError("identifier consistency failed")
    _, target = preprocessing.map_target(adacrm["rrydl"])
    counts = {"adsl_rows": len(adsl), "adacrm_rows": len(adacrm), **target}
    # Suppress the complete table to avoid subtraction from a displayed total.
    return {"sha256": digest, "counts": disclosure.suppress_counts(counts)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="COMPETE ingestion is blocked pending review.")
    parser.add_argument("--data-zip", help="Future explicit archive path; never opened by this version.")
    parser.add_argument("--dictionary", help="Future explicit dictionary path; never opened by this version.")
    parser.parse_args(argv)
    print("BLOCKED: real-data ingestion and Windows parser resource containment are not implemented.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())