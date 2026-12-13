"""Blocked CLI and fictional-only in-memory validation prototype.

No path is opened by this module's CLI. Windows parser process containment and
the real-data authorization gate are not implemented.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import data_loader
import data_summary
import disclosure
import fictional_extract
import preprocessing

EXECUTION_BLOCKED = True



def verify_archive_sha256(source: bytes, expected: str) -> str:
    """Compare bytes with an independently supplied digest, without opening a path."""
    if not isinstance(source, bytes) or not source or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError("invalid archive or expected digest")
    digest = hashlib.sha256(source).hexdigest()
    if not hmac.compare_digest(digest, expected.lower()):
        raise ValueError("archive digest mismatch")
    return digest


def verify_dictionary_columns(dictionary, *, variable_column: str, required: tuple[str, ...]) -> None:
    """Check an already parsed fictional dictionary; actual layout is unverified."""
    if (not dictionary.columns.is_unique or variable_column not in dictionary.columns
            or not required or len(set(required)) != len(required)):
        raise ValueError("invalid dictionary schema")
    values = dictionary[variable_column]
    if values.isna().any() or not values.map(lambda value: isinstance(value, str) and bool(value.strip())).all():
        raise ValueError("invalid dictionary variable names")
    names = values.map(str.strip)
    if names.duplicated().any() or not set(required).issubset(set(names)):
        raise ValueError("dictionary variables missing or duplicated")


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