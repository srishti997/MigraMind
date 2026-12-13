import sys
from pathlib import Path
import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows Job Objects required")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "compete"))
if sys.platform == "win32":
    import windows_worker as worker


def test_real_windows_worker_success():
    assert worker.run_fictional_worker("ok") == (0, b"fictional-ok\r\n")


def test_real_windows_timeout_and_later_worker():
    with pytest.raises(worker.WorkerError, match="timeout"):
        worker.run_fictional_worker("timeout", timeout=0.5)
    assert worker.run_fictional_worker("ok")[0] == 0


def test_real_windows_memory_limit():
    code, output = worker.run_fictional_worker("memory")
    assert code == 73 and b"memory-limited" in output


def test_real_windows_child_limit():
    code, output = worker.run_fictional_worker("child")
    assert code == 74 and b"child-blocked" in output


def test_real_windows_output_limit_and_unexpected_exit():
    with pytest.raises(worker.WorkerError, match="output exceeds"):
        worker.run_fictional_worker("output", output_limit=128)
    assert worker.run_fictional_worker("exit")[0] == 42


def test_mocked_assignment_failure_does_not_resume(monkeypatch):
    called=[]
    monkeypatch.setattr(worker, "Assign", lambda *args: 0)
    monkeypatch.setattr(worker, "Resume", lambda *args: called.append(True))
    with pytest.raises(worker.WorkerError, match="AssignProcessToJobObject"):
        worker.run_fictional_worker("ok")
    assert called == []


def test_mocked_job_setup_failure_prevents_process_creation(monkeypatch):
    called=[]
    monkeypatch.setattr(worker, "SetJob", lambda *args: 0)
    monkeypatch.setattr(worker, "CreateProcess", lambda *args: called.append(True))
    with pytest.raises(worker.WorkerError, match="SetInformationJobObject"):
        worker.run_fictional_worker("ok")
    assert called == []


def test_rejects_unrecognized_worker():
    with pytest.raises(ValueError):
        worker.run_fictional_worker("arbitrary-code")


def test_real_windows_repeated_timeout_does_not_leak_handles():
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.GetProcessHandleCount.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel.GetProcessHandleCount.restype = wintypes.BOOL
    def count():
        value = wintypes.DWORD()
        assert kernel.GetProcessHandleCount(kernel.GetCurrentProcess(), ctypes.byref(value))
        return value.value
    before = count()
    for _ in range(3):
        with pytest.raises(worker.WorkerError, match="timeout"):
            worker.run_fictional_worker("timeout", timeout=0.2)
    assert count() <= before + 1


@pytest.mark.parametrize("payload", [b"", b"fictional", b"a\x00b\x00", bytes(range(256))*1024])
def test_real_windows_bounded_binary_input(payload):
    import hashlib
    code, output = worker.run_fictional_worker("digest", input_data=payload)
    assert code == 0
    assert output.strip().decode("ascii") == f"{len(payload)}:{hashlib.sha256(payload).hexdigest()}"


def test_oversized_input_is_rejected_before_launch(monkeypatch):
    called=[]
    monkeypatch.setattr(worker, "CreateProcess", lambda *args: called.append(True))
    with pytest.raises(ValueError, match="oversized"):
        worker.run_fictional_worker("digest", input_data=b"1234", input_limit=3)
    assert not called


def test_real_worker_termination_during_input():
    with pytest.raises(worker.WorkerError, match="input transfer"):
        worker.run_fictional_worker("earlyexit", input_data=b"x"*1048576)


def test_real_worker_refuses_input_and_times_out():
    import time
    start = time.monotonic()
    with pytest.raises(worker.WorkerError, match="timeout"):
        worker.run_fictional_worker("noinput", timeout=0.3, input_data=b"x"*1048576)
    assert time.monotonic()-start < 5


def test_repeated_input_transfers_do_not_leak_handles():
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    kernel.GetProcessHandleCount.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD))
    def count():
        n=wintypes.DWORD(); assert kernel.GetProcessHandleCount(kernel.GetCurrentProcess(),ctypes.byref(n)); return n.value
    before=count()
    for _ in range(4):
        assert worker.run_fictional_worker("digest", input_data=b"x"*100000)[0] == 0
    assert count() <= before+1


def test_real_dependencies_are_contained_and_origins_checked():
    import json
    code, output=worker.run_fictional_worker("dependencies", timeout=20, memory_bytes=256*1024*1024)
    assert code == 0
    report=json.loads(output)
    assert report["origins_verified"] is True and report["operations_ok"] is True
    assert set(report["versions"]) == {"numpy", "pandas", "xlrd", "openpyxl"}
    assert 0 < report["peak_working_set_bytes"] < 256*1024*1024
    assert 0 < report["peak_commit_bytes"] < 256*1024*1024


def test_real_dependencies_ignore_pythonpath_and_cwd(monkeypatch):
    import json, tempfile
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temporary:
        tmp_path = Path(temporary)
        for name in ("numpy", "pandas", "xlrd", "openpyxl", "sitecustomize"):
            (tmp_path / (name + ".py")).write_text("raise RuntimeError('shadow loaded')", encoding="utf-8")
        with monkeypatch.context() as m:
            m.chdir(tmp_path)
            m.setenv("PYTHONPATH", str(tmp_path))
            m.setenv("PYTHONHOME", str(tmp_path))
            code, output=worker.run_fictional_worker("dependencies", timeout=20, memory_bytes=256*1024*1024)
            assert code == 0 and json.loads(output)["origins_verified"]


def test_invalid_environment_refused_before_launch(monkeypatch):
    called=[]
    monkeypatch.setattr(worker.sys, "prefix", "invalid-fixture-environment")
    monkeypatch.setattr(worker, "CreateProcess", lambda *args: called.append(True))
    with pytest.raises(worker.WorkerError, match="environment"):
        worker.run_fictional_worker("dependencies")
    assert not called


def test_real_dependency_timeout():
    with pytest.raises(worker.WorkerError, match="timeout"):
        worker.run_fictional_worker("dependencies", timeout=0.1, memory_bytes=256*1024*1024)


def test_real_dependency_memory_limit():
    code, output=worker.run_fictional_worker("dependencies_memory", timeout=20, memory_bytes=96*1024*1024)
    assert code != 0
    assert b"dependency probe failed" in output or not output


def test_real_dependency_output_limit():
    with pytest.raises(worker.WorkerError, match="output exceeds"):
        worker.run_fictional_worker("dependencies", timeout=20, memory_bytes=256*1024*1024, output_limit=10)


def test_mocked_writer_start_failure_closes_input(monkeypatch):
    import ctypes
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    kernel.GetProcessHandleCount.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD))
    def count():
        value=wintypes.DWORD()
        assert kernel.GetProcessHandleCount(kernel.GetCurrentProcess(),ctypes.byref(value))
        return value.value
    before=count()
    def fail_start(self):
        raise RuntimeError('fictional thread start failure')
    monkeypatch.setattr(worker.threading.Thread,'start',fail_start)
    for _ in range(3):
        with pytest.raises(RuntimeError,match='fictional thread start failure'):
            worker.run_fictional_worker('digest',input_data=b'fixture')
    assert count()<=before+1
