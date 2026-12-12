import importlib.util
import io
import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1] / "src" / "compete"


def load(name):
    spec = importlib.util.spec_from_file_location("synthetic_" + name, BASE / (name + ".py"))
    obj = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = obj
    spec.loader.exec_module(obj)
    return obj


loader, summary, prep = (load(name) for name in ("data_loader", "data_summary", "preprocessing"))


def workbook(rows):
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Example"
    for row in rows:
        sheet.append(row)
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def test_xlsx_ingestion_and_missing():
    source = workbook([["subjid", "age round", "rrydl"], [1, None, 1], [2, 4, 2]])
    frame = loader.read_workbook(source, format="xlsx", sheet="Example", required=("subjid", "age round", "rrydl"))
    assert len(frame) == 2 and pd.isna(frame.loc[0, "age round"])


def test_legacy_mocked_engine(monkeypatch):
    def fake_read(source, **kwargs):
        assert kwargs["engine"] == "xlrd" and kwargs["header"] is None
        return pd.DataFrame([["subjid", "rrydl"], [1, 2]])
    monkeypatch.setattr(loader.pd, "read_excel", fake_read)
    assert len(loader.read_workbook(b"fixture", format="xls", sheet="Example", required=("subjid", "rrydl"))) == 1


@pytest.mark.parametrize("rows", [[["a", "a"], [1, 2]], [["a"]], [["a"], [None]]])
def test_bad_worksheets(rows):
    with pytest.raises(ValueError):
        loader.read_workbook(workbook(rows), format="xlsx", sheet="Example", required=("a",))


def test_ingestion_refusals():
    data = workbook([["a"], [1]])
    for kw in (dict(format="csv", sheet="Example", required=("a",)),
               dict(format="xlsx", sheet="Missing", required=("a",)),
               dict(format="xlsx", sheet="Example", required=("other",)),
               dict(format="xlsx", sheet="Example", required=("a",), max_bytes=2)):
        with pytest.raises(ValueError):
            loader.read_workbook(data, **kw)


def test_summary_never_contains_values():
    f = pd.DataFrame({"subjid": ["private-a", "private-a", None], "rrydl": [1, True, None], "sex": ["x", "other-value", None]})
    r = summary.summarize(f, identifier="subjid", target="rrydl", baseline=["sex", "age round"], categories={"sex": {"x"}})
    assert r["target"] == {"responder": 1, "non_responder": 0, "missing": 1, "unexpected": 1}
    assert r["duplicate_identifier_rows"] == 1 and r["missing_identifiers"] == 1
    assert r["unexpected_categories"]["sex"] == 1
    assert "private-a" not in str(r) and "other-value" not in str(r)
    assert summary.overlap(f, pd.DataFrame({"subjid": ["private-a"]}), identifier="subjid")["overlap"] == 1


def test_fictional_end_to_end_train_only():
    data = workbook([["subjid", "age round", "sex", "rrydl"], [1, 2, "a", 1], [2, 4, "b", 2], [3, 100, "new", 1]])
    f = loader.read_workbook(data, format="xlsx", sheet="Example", required=("subjid", "age round", "sex", "rrydl"))
    spec = prep.SchemaSpec(("subjid", "age round", "sex", "rrydl"), "subjid", ("age round",), ("sex",))
    assert prep.validate_schema(f, spec)["duplicate_identifiers"] == 0
    assert summary.summarize(f, identifier="subjid", target="rrydl", baseline=["sex"])["rows"] == 3
    transformer, x, held, y, yheld = prep.prepare_partitions(f.iloc[:2], f.iloc[2:], ["age round", "sex"], seed=42)
    num = transformer.named_transformers_["numerical"]
    cat = transformer.named_transformers_["categorical"].named_steps["encode"]
    assert num.named_steps["impute"].statistics_[0] == 3
    assert num.named_steps["scale"].mean_[0] == 3
    assert "new" not in cat.categories_[0] and held.shape[1] == x.shape[1]
    assert len(transformer.get_feature_names_out()) == held.shape[1]
    assert list(y) == [1, 0] and list(yheld) == [1]


@pytest.mark.parametrize("feature,value", [("age round", np.nan), ("sex", np.nan), ("age round", np.inf)])
def test_bad_training_features_refused(feature, value):
    f = pd.DataFrame({"subjid": [1, 2], "rrydl": [1, 2], feature: [value, value]})
    with pytest.raises(ValueError):
        prep.prepare_partitions(f.iloc[:1], f.iloc[1:], [feature], seed=42)


def test_heldout_overlap_and_leakage_refused():
    f = pd.DataFrame({"subjid": [1, 1], "rrydl": [1, 2], "age round": [1, 2], "ae": [0, 1]})
    with pytest.raises(ValueError):
        prep.prepare_partitions(f.iloc[:1], f.iloc[1:], ["age round"], seed=1)
    f.loc[1, "subjid"] = 2
    for features in ([], ["subjid"], ["rrydl"], ["ae"], ["age round", "age round"]):
        with pytest.raises(ValueError):
            prep.prepare_partitions(f.iloc[:1], f.iloc[1:], features, seed=1)

def test_legacy_xls_actual_xlrd_fictional():
    import xlwt

    book = xlwt.Workbook()
    sheet = book.add_sheet("Example")
    for col, value in enumerate(("sample", "number")):
        sheet.write(0, col, value)
    sheet.write(1, 0, "fictional")
    sheet.write(1, 1, 7)
    sheet.write(2, 0, "example")
    buffer = io.BytesIO()
    book.save(buffer)
    frame = loader.read_workbook(
        buffer.getvalue(), format="xls", sheet="Example", required=("sample", "number")
    )
    assert frame.shape == (2, 2)
    assert frame.loc[0, "sample"] == "fictional"
    assert frame.loc[0, "number"] == 7
    assert pd.isna(frame.loc[1, "number"])