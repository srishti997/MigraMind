"""Bounded in-memory workbook parsing; no filesystem, extraction or authorization."""
from __future__ import annotations

import io
import pandas as pd


def read_workbook(source: bytes, *, format: str, sheet: str, required: tuple[str, ...], max_bytes: int = 5_000_000) -> pd.DataFrame:
    if not isinstance(source, bytes) or not source or not isinstance(max_bytes, int) or max_bytes < 1 or len(source) > max_bytes:
        raise ValueError("invalid or oversized workbook")
    if format not in ("xls", "xlsx") or not isinstance(sheet, str) or not sheet:
        raise ValueError("unsupported format or worksheet")
    if not required or len(set(required)) != len(required):
        raise ValueError("invalid required schema")
    try:
        raw = pd.read_excel(io.BytesIO(source), engine={"xls": "xlrd", "xlsx": "openpyxl"}[format], sheet_name=sheet, header=None)
    except Exception:
        raise ValueError("workbook or worksheet could not be read") from None
    if raw.empty or len(raw) < 2:
        raise ValueError("empty workbook or worksheet")
    headers = list(raw.iloc[0])
    if any(not isinstance(h, str) or not h.strip() for h in headers) or len(set(headers)) != len(headers):
        raise ValueError("missing or duplicate column names")
    if not set(required).issubset(headers):
        raise ValueError("required schema missing")
    result = raw.iloc[1:].copy()
    result.columns = headers
    result = result.reset_index(drop=True)
    if result.dropna(how="all").empty:
        raise ValueError("empty worksheet")
    return result