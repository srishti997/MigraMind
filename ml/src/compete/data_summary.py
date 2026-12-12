"""Aggregate-only reporting; review outputs for small-cell disclosure."""
import numbers
import numpy as np
import pandas as pd


def summarize(frame, *, identifier, target, baseline, categories=None):
    if not isinstance(frame, pd.DataFrame) or not frame.columns.is_unique or identifier not in frame or target not in frame:
        raise ValueError("invalid reporting schema")
    n = len(frame)
    ids = frame[identifier]
    t = frame[target]
    is_code = t.map(lambda x: isinstance(x, numbers.Real) and not isinstance(x, (bool, np.bool_)) if pd.notna(x) else False)
    responder = is_code & t.eq(1)
    nonresponder = is_code & t.eq(2)
    unexpected = t.notna() & ~(responder | nonresponder)
    if categories is None:
        categories = {}
    if any(name not in frame for name in categories):
        raise ValueError("category column missing")
    return {"rows": n, "columns": len(frame.columns),
            "dtypes": {str(c): str(frame[c].dtype) for c in frame.columns},
            "missing_counts": {str(c): int(frame[c].isna().sum()) for c in frame.columns},
            "missing_percent": {str(c): (100.0 * int(frame[c].isna().sum()) / n if n else None) for c in frame.columns},
            "duplicate_identifier_rows": int(ids.dropna().duplicated().sum()),
            "missing_identifiers": int(ids.isna().sum()),
            "target": {"responder": int(responder.sum()), "non_responder": int(nonresponder.sum()),
                       "missing": int(t.isna().sum()), "unexpected": int(unexpected.sum())},
            "unexpected_categories": {name: int((frame[name].notna() & ~frame[name].isin(values)).sum()) for name, values in categories.items()},
            "baseline_availability": {name: name in frame.columns for name in baseline}}


def overlap(left, right, *, identifier):
    if not left.columns.is_unique or not right.columns.is_unique or identifier not in left or identifier not in right:
        raise ValueError("invalid identifier schema")
    a, b = set(left[identifier].dropna()), set(right[identifier].dropna())
    return {"left_unique": len(a), "right_unique": len(b), "overlap": len(a & b),
            "left_only": len(a-b), "right_only": len(b-a)}