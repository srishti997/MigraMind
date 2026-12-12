"""Aggregate-only helpers for the independently approved COMPETE validation.

This module does not open files, extract archives, or grant access to data.
Callers must separately establish ethics, source integrity and storage safety.
"""
from __future__ import annotations

import pandas as pd


def frame_summary(frame: pd.DataFrame, identifier: str) -> dict:
    """Return column metadata and counts; never include participant values."""
    if not frame.columns.is_unique:
        raise ValueError("duplicate column names")
    if identifier not in frame:
        raise ValueError("participant identifier missing")
    ids = frame[identifier].dropna()
    return {
        "rows": int(len(frame)),
        "columns": int(len(frame.columns)),
        "column_names": [str(name) for name in frame.columns],
        "dtypes": {str(name): str(dtype) for name, dtype in frame.dtypes.items()},
        "missing": {str(name): int(n) for name, n in frame.isna().sum().items()},
        "duplicate_identifier_rows": int(ids.duplicated().sum()),
        "missing_identifiers": int(frame[identifier].isna().sum()),
    }


def identifier_overlap(left: pd.DataFrame, right: pd.DataFrame, identifier: str) -> dict:
    """Report unique non-missing identifier counts and overlap, never IDs."""
    if identifier not in left or identifier not in right:
        raise ValueError("participant identifier missing")
    left_ids = set(left[identifier].dropna())
    right_ids = set(right[identifier].dropna())
    return {
        "left_unique": len(left_ids),
        "right_unique": len(right_ids),
        "overlap_unique": len(left_ids & right_ids),
        "left_only_unique": len(left_ids - right_ids),
        "right_only_unique": len(right_ids - left_ids),
    }


def target_summary(frame: pd.DataFrame, target: str = "rrydl") -> dict:
    """Count coded outcomes; unexpected values are counted, not displayed."""
    if target not in frame:
        raise ValueError("target column missing")
    values = frame[target]
    missing = values.isna()
    numeric = pd.to_numeric(values, errors="coerce")
    responder = numeric.eq(1) & ~missing
    nonresponder = numeric.eq(2) & ~missing
    unexpected = ~(missing | responder | nonresponder)
    return {
        "responder": int(responder.sum()),
        "non_responder": int(nonresponder.sum()),
        "unknown_missing": int(missing.sum()),
        "unexpected": int(unexpected.sum()),
    }


def column_comparison(actual: pd.DataFrame, documented: set[str]) -> dict:
    """Compare only independently reviewed dictionary variable names."""
    if not actual.columns.is_unique:
        raise ValueError("duplicate column names")
    actual_names = {str(name) for name in actual.columns}
    return {
        "in_data_not_dictionary": sorted(actual_names - documented),
        "in_dictionary_not_data": sorted(documented - actual_names),
    }