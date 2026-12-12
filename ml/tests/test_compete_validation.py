"""Tests use fictional, non-health values only."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

path = Path(__file__).resolve().parents[1] / "src" / "compete" / "validation.py"
spec = importlib.util.spec_from_file_location("compete_validation", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_summary_is_aggregate_and_counts_duplicate_nonmissing_ids():
    frame = pd.DataFrame({"id": ["example-a", "example-a", None], "value": [1, None, 3]})
    result = module.frame_summary(frame, "id")
    assert result["rows"] == 3
    assert result["duplicate_identifier_rows"] == 1
    assert result["missing_identifiers"] == 1
    assert result["missing"]["value"] == 1
    assert "example-a" not in str(result)


def test_overlap_excludes_missing_and_never_returns_identifiers():
    a = pd.DataFrame({"id": ["example-a", "example-a", None, "example-b"]})
    b = pd.DataFrame({"id": ["example-b", "example-c", None]})
    result = module.identifier_overlap(a, b, "id")
    assert result == {"left_unique": 2, "right_unique": 2, "overlap_unique": 1,
                      "left_only_unique": 1, "right_only_unique": 1}
    assert "example-" not in str(result)


def test_target_counts_missing_and_unexpected_without_exposing_values():
    values = pd.DataFrame({"rrydl": [1, 2, None, 7, "unexpected-example"]})
    assert module.target_summary(values) == {
        "responder": 1, "non_responder": 1, "unknown_missing": 1, "unexpected": 2
    }


def test_dictionary_comparison():
    result = module.column_comparison(pd.DataFrame(columns=["a", "b"]), {"b", "c"})
    assert result == {"in_data_not_dictionary": ["a"], "in_dictionary_not_data": ["c"]}


def test_missing_identifier_or_target_and_duplicate_columns_refuse():
    with pytest.raises(ValueError):
        module.frame_summary(pd.DataFrame({"x": [1]}), "id")
    with pytest.raises(ValueError):
        module.target_summary(pd.DataFrame({"x": [1]}))
    with pytest.raises(ValueError):
        module.frame_summary(pd.DataFrame([[1, 2]], columns=["id", "id"]), "id")