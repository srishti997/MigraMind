import importlib.util
import io
from pathlib import Path
import zipfile

import pytest

path = Path(__file__).resolve().parents[1] / "src" / "compete" / "archive_safety.py"
spec = importlib.util.spec_from_file_location("archive_safety", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def archive(entries):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as out:
        for name, content in entries:
            info = zipfile.ZipInfo('placeholder')
            info.filename = name
            out.writestr(info, content)
    stream.seek(0)
    return zipfile.ZipFile(stream)


def test_fictional_archive():
    with archive([("example/a.txt", b"one"), ("example/b.txt", b"two")]) as z:
        assert module.validate_zip(z, max_files=2, max_bytes=6) == ["example/a.txt", "example/b.txt"]


@pytest.mark.parametrize("name", ["../file", "/absolute", "C:/file", "a\\file", "CON.txt", "a/file:stream", "a/../file"])
def test_unsafe_paths_refused(name):
    with archive([(name, b"x")]) as z, pytest.raises(ValueError):
        module.validate_zip(z, max_files=2, max_bytes=10)


def test_case_collisions_refused():
    with archive([("a.txt", b"x"), ("A.TXT", b"y")]) as z, pytest.raises(ValueError):
        module.validate_zip(z, max_files=2, max_bytes=10)


def test_limits_enforced():
    with archive([("one", b"xx"), ("two", b"yy")]) as z:
        with pytest.raises(ValueError):
            module.validate_zip(z, max_files=1, max_bytes=10)
        with pytest.raises(ValueError):
            module.validate_zip(z, max_files=2, max_bytes=3)