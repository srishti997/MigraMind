"""In-memory COMPETE research primitives. Schema and timing remain provisional."""
from __future__ import annotations

import numbers
from dataclasses import dataclass

import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype, is_bool_dtype
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

IDENTIFIER = "subjid"
TARGET = "rrydl"
TREATMENT = "group"
NUMERICAL = ("age round", "comy", "migpl1_v1", "migpl3_v1", "msqr_v1", "msqp_v1", "msqe_v1")
CATEGORICAL = ("sex", "migzz_v1", "mi", "ang", "smoke", "hyp", "dia", "jwtt")
ORDINAL = ("bmi cat", "ech29_v1")
# No claim that these columns or encodings have been verified in the released files.
PROVISIONAL_BASELINE = NUMERICAL + CATEGORICAL + ORDINAL
POST_BASELINE_EXAMPLES = ("pl1_v5", "pl3_v5", "ae", "sae", "avdm", "rdlt", "fasfl", "pprotfl")


@dataclass(frozen=True)
class SchemaSpec:
    required: tuple[str, ...]
    identifier: str
    numerical: tuple[str, ...] = ()
    categorical: tuple[str, ...] = ()
    allowed: dict | None = None


def validate_schema(frame: pd.DataFrame, spec: SchemaSpec) -> dict:
    """Aggregate findings only; invalid or missing values are never printed."""
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("expected DataFrame")
    duplicate_columns = int(frame.columns.duplicated().sum())
    missing_columns = sorted(set(spec.required + (spec.identifier,)) - set(frame.columns))
    report = {"empty": frame.empty, "duplicate_columns": duplicate_columns,
              "missing_columns": missing_columns, "missing_identifiers": None,
              "duplicate_identifiers": None, "missing_counts": {},
              "invalid_type_counts": {}, "invalid_numerical_counts": {},
              "unexpected_category_counts": {}}
    if duplicate_columns or missing_columns:
        return report
    ids = frame[spec.identifier]
    report["missing_identifiers"] = int(ids.isna().sum())
    report["duplicate_identifiers"] = int(ids.dropna().duplicated().sum())
    for name in spec.required:
        s = frame[name]
        report["missing_counts"][name] = int(s.isna().sum())
        if name in spec.numerical:
            converted = pd.to_numeric(s, errors="coerce")
            numeric_type = s.map(lambda v: pd.isna(v) or (isinstance(v, numbers.Real) and not isinstance(v, (bool, np.bool_))))
            report["invalid_type_counts"][name] = int((~numeric_type).sum())
            report["invalid_numerical_counts"][name] = int((s.notna() & (converted.isna() | ~np.isfinite(converted))).sum())
        if name in spec.categorical:
            type_ok = s.map(lambda v: pd.isna(v) or isinstance(v, (str, numbers.Real)) and not isinstance(v, (bool, np.bool_)))
            report["invalid_type_counts"][name] = int((~type_ok).sum())
            if spec.allowed and name in spec.allowed:
                report["unexpected_category_counts"][name] = int((s.notna() & ~s.isin(spec.allowed[name])).sum())
    return report


def identifier_consistency(left: pd.DataFrame, right: pd.DataFrame, identifier: str = IDENTIFIER) -> dict:
    if not left.columns.is_unique or not right.columns.is_unique or identifier not in left or identifier not in right:
        raise ValueError("invalid identifier columns")
    a, b = left[identifier], right[identifier]
    a_set, b_set = set(a.dropna()), set(b.dropna())
    return {"left_missing": int(a.isna().sum()), "right_missing": int(b.isna().sum()),
            "left_duplicates": int(a.dropna().duplicated().sum()), "right_duplicates": int(b.dropna().duplicated().sum()),
            "left_unique": len(a_set), "right_unique": len(b_set), "overlap": len(a_set & b_set),
            "left_only": len(a_set - b_set), "right_only": len(b_set - a_set)}


def map_target(target: pd.Series) -> tuple[pd.Series, dict]:
    if not isinstance(target, pd.Series):
        raise TypeError("target must be a Series")
    missing = target.isna()
    valid_type = target.map(lambda v: pd.isna(v) or (isinstance(v, numbers.Real) and not isinstance(v, (bool, np.bool_))))
    invalid = ~missing & (~valid_type | ~target.isin([1, 2]))
    if invalid.any():
        raise ValueError(f"unexpected target values: {int(invalid.sum())}")
    mapped = target.map({1: 1, 2: 0}).astype("Int64")
    return mapped, {"responder": int((mapped == 1).sum()), "non_responder": int((mapped == 0).sum()),
                    "unknown": int(mapped.isna().sum())}


def select_features(frame: pd.DataFrame, features: list[str], *, conditional_treatment: bool = False) -> pd.DataFrame:
    if not frame.columns.is_unique or frame.empty or not features or len(features) != len(set(features)):
        raise ValueError("empty data, duplicate columns or invalid feature selection")
    allowed = set(PROVISIONAL_BASELINE) | ({TREATMENT} if conditional_treatment else set())
    if not set(features) <= allowed or not set(features) <= set(frame.columns):
        raise ValueError("feature is unavailable or outside provisional allowlist")
    return frame.loc[:, features].copy()


def make_preprocessor(features: list[str], *, conditional_treatment: bool = False, scale: bool = True) -> ColumnTransformer:
    allowed = set(PROVISIONAL_BASELINE) | ({TREATMENT} if conditional_treatment else set())
    if not features or len(features) != len(set(features)) or not set(features) <= allowed:
        raise ValueError("invalid feature selection")
    numerical = [f for f in features if f in NUMERICAL + ORDINAL]
    categorical = [f for f in features if f in CATEGORICAL or f == TREATMENT]
    transforms = []
    if numerical:
        steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
        if scale:
            steps.append(("scale", StandardScaler()))
        transforms.append(("numerical", Pipeline(steps), numerical))
    if categorical:
        # Coded categories are converted consistently by the caller to strings;
        # SimpleImputer uses np.nan for missing values.
        transforms.append(("categorical", Pipeline([
            ("impute", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
            ("encode", OneHotEncoder(handle_unknown="ignore"))]), categorical))
    return ColumnTransformer(transforms, remainder="drop")


def check_partitions(train: pd.DataFrame, test: pd.DataFrame, *, identifier: str = IDENTIFIER,
                     target: str = TARGET, seed: int) -> dict:
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**32 - 1:
        raise ValueError("seed must be an integer in the random-state range")
    if train.empty or test.empty:
        raise ValueError("empty partition")
    for frame in (train, test):
        if not frame.columns.is_unique or identifier not in frame or target not in frame:
            raise ValueError("invalid partition schema")
        if frame[identifier].isna().any() or frame[identifier].duplicated().any():
            raise ValueError("missing or duplicate participant identifier")
        mapped, _ = map_target(frame[target])
        if mapped.isna().any():
            raise ValueError("missing target requires explicit exclusion before splitting")
    if set(train[identifier]) & set(test[identifier]):
        raise ValueError("participant overlap")
    return {"train_rows": len(train), "test_rows": len(test), "seed": seed}


def predictors_and_target(frame: pd.DataFrame, features: list[str], *, conditional_treatment: bool = False) -> tuple[pd.DataFrame, pd.Series]:
    if TARGET not in frame:
        raise ValueError("target missing")
    target, _ = map_target(frame[TARGET])
    if target.isna().any():
        raise ValueError("missing targets must be explicitly excluded")
    return select_features(frame, features, conditional_treatment=conditional_treatment), target

def prepare_partitions(train: pd.DataFrame, test: pd.DataFrame, features: list[str], *, seed: int,
                       conditional_treatment: bool = False, scale: bool = True):
    """Fit on train only. Returns transformer, transformed arrays and aligned labels."""
    check_partitions(train, test, seed=seed)
    x_train, y_train = predictors_and_target(train, features, conditional_treatment=conditional_treatment)
    x_test, y_test = predictors_and_target(test, features, conditional_treatment=conditional_treatment)
    numeric = [f for f in features if f in NUMERICAL + ORDINAL]
    categorical = [f for f in features if f in CATEGORICAL or f == TREATMENT]
    for x in (x_train, x_test):
        for name in numeric:
            values = x[name]
            if not values.map(lambda v: pd.isna(v) or (isinstance(v, numbers.Real) and not isinstance(v, (bool, np.bool_)) and np.isfinite(v))).all():
                raise ValueError("invalid numerical input")
        for name in categorical:
            values = x[name]
            if not values.map(lambda v: pd.isna(v) or isinstance(v, (str, numbers.Real)) and not isinstance(v, (bool, np.bool_))).all():
                raise ValueError("invalid categorical input")
            x[name] = values.map(lambda v: np.nan if pd.isna(v) else str(v))
    # An all-missing training feature contains no learnable information.
    if x_train.isna().all().any():
        raise ValueError("entirely missing training feature")
    transformer = make_preprocessor(features, conditional_treatment=conditional_treatment, scale=scale)
    train_result = transformer.fit_transform(x_train)
    test_result = transformer.transform(x_test)
    return transformer, train_result, test_result, y_train, y_test