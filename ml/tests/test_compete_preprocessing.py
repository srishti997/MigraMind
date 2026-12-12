import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

path = Path(__file__).resolve().parents[1] / "src" / "compete" / "preprocessing.py"
spec = importlib.util.spec_from_file_location("compete_preprocessing", path)
module = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def schema():
    return module.SchemaSpec(("id", "number", "category"), "id", ("number",), ("category",), {"category": {"a", "b"}})


def test_valid_schema():
    r = module.validate_schema(pd.DataFrame({"id": [1, 2], "number": [3., 4.], "category": ["a", "b"]}), schema())
    assert not r["empty"] and r["duplicate_identifiers"] == 0
    assert r["unexpected_category_counts"]["category"] == 0


def test_missing_and_duplicate_columns():
    assert module.validate_schema(pd.DataFrame({"id": [1]}), schema())["missing_columns"] == ["category", "number"]
    assert module.validate_schema(pd.DataFrame([[1, 2]], columns=["id", "id"]), schema())["duplicate_columns"] == 1


def test_identifier_missing_duplicate_and_invalid_values():
    r = module.validate_schema(pd.DataFrame({"id": [1, 1, None], "number": [1, np.inf, "bad"], "category": ["a", "other", None]}), schema())
    assert r["missing_identifiers"] == 1 and r["duplicate_identifiers"] == 1
    assert r["invalid_numerical_counts"]["number"] == 2
    assert r["invalid_type_counts"]["number"] == 1
    assert r["unexpected_category_counts"]["category"] == 1


def test_empty_and_unexpected_type():
    assert module.validate_schema(pd.DataFrame(columns=["id", "number", "category"]), schema())["empty"]
    with pytest.raises(TypeError):
        module.validate_schema([], schema())


def test_identifier_consistency():
    a = pd.DataFrame({"subjid": [1, 2, 2, None]})
    b = pd.DataFrame({"subjid": [2, 3]})
    r = module.identifier_consistency(a, b)
    assert r["left_duplicates"] == 1 and r["overlap"] == 1 and r["left_only"] == 1
    assert "subjid" not in str(r)


def test_target_mapping_and_missing():
    mapped, counts = module.map_target(pd.Series([1, 2, None]))
    assert mapped.tolist()[:2] == [1, 0] and pd.isna(mapped.iloc[2])
    assert counts == {"responder": 1, "non_responder": 1, "unknown": 1}


@pytest.mark.parametrize("bad", [0, 3, "1", True])
def test_target_rejects_unexpected(bad):
    with pytest.raises(ValueError):
        module.map_target(pd.Series([1, bad], dtype=object))


def test_feature_allowlist():
    df = pd.DataFrame({"age round": [2], "group": [1], "subjid": [1], "ae": [0], "rrydl": [1]})
    assert list(module.select_features(df, ["age round"]).columns) == ["age round"]
    assert list(module.select_features(df, ["group"], conditional_treatment=True)) == ["group"]
    for name in ["group", "subjid", "ae", "rrydl", "fasfl", "pl1_v5"]:
        with pytest.raises(ValueError):
            module.select_features(df, [name])
    with pytest.raises(ValueError):
        module.make_preprocessor(["ae"])


def test_train_only_preprocessing_unknown_categories():
    train = pd.DataFrame({"age round": [2., 4., np.nan], "sex": ["a", "b", None]}).fillna({"sex": np.nan})
    test = pd.DataFrame({"age round": [100., np.nan], "sex": ["new", "a"]})
    pre = module.make_preprocessor(["age round", "sex"])
    pre.fit(train)
    assert pre.named_transformers_["numerical"].named_steps["impute"].statistics_[0] == 3
    assert pre.transform(test).shape[0] == 2
    assert "new" not in pre.named_transformers_["categorical"].named_steps["encode"].categories_[0]


def test_partition_safeguards():
    train = pd.DataFrame({"subjid": [1, 2], "rrydl": [1, 2]})
    test = pd.DataFrame({"subjid": [3], "rrydl": [1]})
    assert module.check_partitions(train, test, seed=17)["seed"] == 17
    with pytest.raises(ValueError):
        module.check_partitions(train, train, seed=17)
    with pytest.raises(ValueError):
        module.check_partitions(train, test, seed=None)
    with pytest.raises(ValueError):
        module.check_partitions(train, test.assign(rrydl=None), seed=17)
    with pytest.raises(ValueError):
        module.check_partitions(train.iloc[:0], test, seed=17)


def test_separate_predictors_and_target():
    df = pd.DataFrame({"age round": [1, 2], "subjid": [5, 6], "rrydl": [1, 2]})
    x, y = module.predictors_and_target(df, ["age round"])
    assert list(x.columns) == ["age round"] and list(y) == [1, 0]
    with pytest.raises(ValueError):
        module.predictors_and_target(df.assign(rrydl=[1, None]), ["age round"])