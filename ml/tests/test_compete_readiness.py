import importlib.util
import io
from pathlib import Path
import zipfile

import openpyxl
import pytest


def load(name):
    path = Path(__file__).resolve().parents[1] / "src" / "compete" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


extract = load("fictional_extract")
disclosure = load("disclosure")
preflight = load("workbook_preflight")


def zipped(items):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name, value in items:
            z.writestr(name, value)
    return buffer.getvalue()


def test_extract_synthetic_with_bounds():
    data = zipped([("one.txt", b"one"), ("two.txt", b"two")])
    assert extract.extract_fictional(data, max_files=2, max_member_bytes=3, max_total_bytes=6) == {"one.txt": b"one", "two.txt": b"two"}
    with pytest.raises(ValueError):
        extract.extract_fictional(data, max_files=2, max_member_bytes=3, max_total_bytes=5)


@pytest.mark.parametrize("name", ["../x", "C:/x", "/x", "CON.txt", "a:stream"])
def test_extract_rejects_unsafe_names(name):
    with pytest.raises(ValueError):
        extract.extract_fictional(zipped([(name, b"fiction")]), max_files=2, max_member_bytes=10, max_total_bytes=10)


def test_extract_refuses_collision_and_corruption():
    for source in [zipped([("a", b"1"), ("A", b"2")]), b"not a zip"]:
        with pytest.raises(ValueError):
            extract.extract_fictional(source, max_files=2, max_member_bytes=10, max_total_bytes=20)


def test_small_cell_suppression():
    assert disclosure.suppress_counts({"a": 3, "b": 8}) == {"a": None, "b": None}
    assert disclosure.suppress_counts({"a": 0, "b": 8}) == {"a": 0, "b": 8}
    with pytest.raises(ValueError):
        disclosure.suppress_counts({"a": -1})


def test_xlsx_expansion_bound():
    b = io.BytesIO()
    book = openpyxl.Workbook()
    book.active.append(["fiction"])
    book.save(b)
    data = b.getvalue()
    assert preflight.preflight_xlsx(data, max_input=100000, max_members=100, max_expanded=100000, max_member=100000)["members"] > 0
    with pytest.raises(ValueError):
        preflight.preflight_xlsx(data, max_input=100000, max_members=100, max_expanded=1, max_member=100000)