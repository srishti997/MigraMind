import io
import sys
import zipfile
from pathlib import Path

import pytest
import xlwt

HERE = Path(__file__).resolve().parents[1] / "src" / "compete"
sys.path.insert(0, str(HERE))
import local_ingestion


def workbook(name, header, rows):
    book = xlwt.Workbook()
    sheet = book.add_sheet(name)
    for i, value in enumerate(header):
        sheet.write(0, i, value)
    for row_idx, row in enumerate(rows, 1):
        for col_idx, value in enumerate(row):
            if value is not None:
                sheet.write(row_idx, col_idx, value)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def archive(extra=False, mismatch=False):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("adsl.xls", workbook("A", ["subjid"], [[i] for i in range(1, 7)]))
        ids = range(2, 8) if mismatch else range(1, 7)
        z.writestr("adacrm.xls", workbook("B", ["subjid", "rrydl"], [[i, 1 if i < 4 else 2] for i in ids]))
        if extra:
            z.writestr("extra", b"x")
    return out.getvalue()


def test_fictional_pipeline_and_disclosure():
    report = local_ingestion.inspect_fictional_archive(archive(), sheet_adsl="A", sheet_adacrm="B")
    assert len(report["sha256"]) == 64
    assert all(value is None for value in report["counts"].values())


def test_fictional_refusal():
    for data in (archive(extra=True), archive(mismatch=True)):
        with pytest.raises(ValueError):
            local_ingestion.inspect_fictional_archive(data, sheet_adsl="A", sheet_adacrm="B")


def test_cli_refuses_arbitrary_paths_without_opening(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError("must not open supplied paths")
    monkeypatch.setattr("builtins.open", forbidden)
    assert local_ingestion.EXECUTION_BLOCKED
    assert local_ingestion.main(["--data-zip", "any-file", "--dictionary", "any-other"]) == 2
    assert "BLOCKED" in capsys.readouterr().out

def test_digest_verification_and_refusal():
    import hashlib
    data = archive()
    digest = hashlib.sha256(data).hexdigest()
    assert local_ingestion.verify_archive_sha256(data, digest.upper()) == digest
    for invalid in ("0" * 64, "not-a-digest", ""):
        with pytest.raises(ValueError):
            local_ingestion.verify_archive_sha256(data, invalid)


def test_fictional_dictionary_compatibility_refusals():
    import pandas as pd
    check = local_ingestion.verify_dictionary_columns
    check(pd.DataFrame({"variable": ["subjid", "rrydl"]}), variable_column="variable", required=("subjid", "rrydl"))
    for values in (["subjid"], ["subjid", "subjid"], ["subjid", None]):
        with pytest.raises(ValueError):
            check(pd.DataFrame({"variable": values}), variable_column="variable", required=("subjid", "rrydl"))
