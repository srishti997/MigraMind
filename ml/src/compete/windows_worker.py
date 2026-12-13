"""Standalone Windows Job Object launcher for fixed fictional test workers only.

Resource containment is not a filesystem, network, or security sandbox. This
module does not parse workbooks and is not connected to COMPETE ingestion.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
import threading
from pathlib import Path
from ctypes import wintypes

if sys.platform != "win32":
    raise ImportError("Windows Job Objects are required")

k = ctypes.WinDLL("kernel32", use_last_error=True)
SIZE_T = ctypes.c_size_t
HANDLE = wintypes.HANDLE

class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount", "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

class BASIC_LIMIT(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", SIZE_T), ("MaximumWorkingSetSize", SIZE_T), ("ActiveProcessLimit", wintypes.DWORD), ("Affinity", SIZE_T), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

class EXTENDED_LIMIT(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", BASIC_LIMIT), ("IoInfo", IO_COUNTERS), ("ProcessMemoryLimit", SIZE_T), ("JobMemoryLimit", SIZE_T), ("PeakProcessMemoryUsed", SIZE_T), ("PeakJobMemoryUsed", SIZE_T)]

class SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p), ("bInheritHandle", wintypes.BOOL)]

class STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR), ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD), ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD), ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p), ("hStdInput", HANDLE), ("hStdOutput", HANDLE), ("hStdError", HANDLE)]

class STARTUPINFOEX(ctypes.Structure):
    _fields_ = [("StartupInfo", STARTUPINFO), ("lpAttributeList", ctypes.c_void_p)]

class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", HANDLE), ("hThread", HANDLE), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]

def api(name, restype, *args):
    fn = getattr(k, name); fn.restype = restype; fn.argtypes = args; return fn

CreateJob = api("CreateJobObjectW", HANDLE, ctypes.c_void_p, wintypes.LPCWSTR)
SetJob = api("SetInformationJobObject", wintypes.BOOL, HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
QueryJob = api("QueryInformationJobObject", wintypes.BOOL, HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p)
Assign = api("AssignProcessToJobObject", wintypes.BOOL, HANDLE, HANDLE)
CreateProcess = api("CreateProcessW", wintypes.BOOL, wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.POINTER(STARTUPINFO), ctypes.POINTER(PROCESS_INFORMATION))
Resume = api("ResumeThread", wintypes.DWORD, HANDLE)
Wait = api("WaitForSingleObject", wintypes.DWORD, HANDLE, wintypes.DWORD)
TerminateJob = api("TerminateJobObject", wintypes.BOOL, HANDLE, wintypes.UINT)
TerminateProcess = api("TerminateProcess", wintypes.BOOL, HANDLE, wintypes.UINT)
Close = api("CloseHandle", wintypes.BOOL, HANDLE)
ExitCode = api("GetExitCodeProcess", wintypes.BOOL, HANDLE, ctypes.POINTER(wintypes.DWORD))
CreatePipe = api("CreatePipe", wintypes.BOOL, ctypes.POINTER(HANDLE), ctypes.POINTER(HANDLE), ctypes.POINTER(SECURITY_ATTRIBUTES), wintypes.DWORD)
Peek = api("PeekNamedPipe", wintypes.BOOL, HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p)
Write = api("WriteFile", wintypes.BOOL, HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p)
Read = api("ReadFile", wintypes.BOOL, HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p)
InitAttrs = api("InitializeProcThreadAttributeList", wintypes.BOOL, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(SIZE_T))
UpdateAttrs = api("UpdateProcThreadAttribute", wintypes.BOOL, ctypes.c_void_p, wintypes.DWORD, SIZE_T, ctypes.c_void_p, SIZE_T, ctypes.c_void_p, ctypes.c_void_p)
DeleteAttrs = api("DeleteProcThreadAttributeList", None, ctypes.c_void_p)

WORKER = r"""import sys,time,subprocess,hashlib
mode=sys.argv[1]
if mode=='ok': print('fictional-ok',flush=True)
elif mode=='timeout': time.sleep(30)
elif mode=='memory':
 try: x=bytearray(512*1024*1024); print('allocation-unexpected',flush=True)
 except MemoryError: print('memory-limited',flush=True); sys.exit(73)
elif mode=='child':
 try: subprocess.Popen([sys.executable,'-c','pass']); print('child-unexpected',flush=True)
 except OSError: print('child-blocked',flush=True); sys.exit(74)
elif mode=='output': print('x'*65536,flush=True)
elif mode=='exit': sys.exit(42)
elif mode=='digest':
 data=sys.stdin.buffer.read()
 print(str(len(data))+':'+hashlib.sha256(data).hexdigest(),flush=True)
elif mode=='noinput': time.sleep(30)
elif mode=='earlyexit': sys.exit(41)
elif mode=='compete':
 try:
  import contextlib,json
  class Sink:
   def write(self,text): return len(text)
   def flush(self): pass
  with contextlib.redirect_stdout(Sink()),contextlib.redirect_stderr(Sink()):
   sys.path.insert(0,sys.argv[3])
   import fictional_compete_worker
   result=fictional_compete_worker.main()
  print(json.dumps(result),flush=True)
 except BaseException:
  print('{\"status\":\"refused\"}',flush=True); sys.exit(70)
elif mode in ('dependencies','dependencies_memory'):
 try:
  import os,importlib.util,json,io,ctypes
  from pathlib import Path
  started=time.perf_counter()
  root=Path(sys.argv[2]).resolve(strict=True)
  for name in ('numpy','pandas','xlrd','openpyxl','dateutil','six','et_xmlfile'):
   spec=importlib.util.find_spec(name)
   if not spec or not spec.origin or not Path(spec.origin).resolve().is_relative_to(root): raise RuntimeError()
  import numpy,pandas,xlrd,openpyxl,dateutil,six,et_xmlfile
  if mode=='dependencies_memory': bytearray(512*1024*1024)
  modules=(numpy,pandas,xlrd,openpyxl,dateutil,six,et_xmlfile)
  if any(not Path(m.__file__).resolve().is_relative_to(root) for m in modules): raise RuntimeError()
  workbook=openpyxl.Workbook(); workbook.active['A1']=3; out=io.BytesIO(); workbook.save(out)
  if numpy.array([1,2,3]).sum()!=6 or pandas.DataFrame({'x':[1,2,3]})['x'].sum()!=6 or len(out.getvalue())<100: raise RuntimeError()
  class PMC(ctypes.Structure):
   _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong),('peak_working',ctypes.c_size_t),('working',ctypes.c_size_t),('peak_paged',ctypes.c_size_t),('paged',ctypes.c_size_t),('peak_nonpaged',ctypes.c_size_t),('nonpaged',ctypes.c_size_t),('pagefile',ctypes.c_size_t),('peak_pagefile',ctypes.c_size_t)]
  proc=ctypes.WinDLL('kernel32').GetCurrentProcess; proc.restype=ctypes.c_void_p
  getmem=ctypes.WinDLL('psapi').GetProcessMemoryInfo; getmem.argtypes=(ctypes.c_void_p,ctypes.POINTER(PMC),ctypes.c_ulong); getmem.restype=ctypes.c_int
  pm=PMC(); pm.cb=ctypes.sizeof(pm)
  if not getmem(proc(),ctypes.byref(pm),pm.cb): raise RuntimeError()
  print(json.dumps({'versions':{m.__name__:m.__version__ for m in (numpy,pandas,xlrd,openpyxl)},'origins_verified':True,'operations_ok':True,'elapsed_seconds':round(time.perf_counter()-started,3),'peak_working_set_bytes':pm.peak_working,'peak_commit_bytes':pm.peak_pagefile}),flush=True)
 except BaseException:
  print('dependency probe failed',flush=True); sys.exit(70)
"""
MODES = frozenset({"ok", "timeout", "memory", "child", "output", "exit", "digest", "noinput", "earlyexit", "dependencies", "dependencies_memory", "compete"})
FLAGS = 0x00000008 | 0x00000100 | 0x00000200 | 0x00002000

class WorkerError(RuntimeError):
    pass

def _check(ok, label):
    if not ok: raise WorkerError(f"{label} failed (Windows error {ctypes.get_last_error()})")

def run_fictional_worker(mode: str, *, timeout: float = 5, memory_bytes: int = 96*1024*1024, output_limit: int = 4096, input_data: bytes = b"", input_limit: int = 1048576) -> tuple[int, bytes]:
    """Launch only a built-in fictional worker; no caller-provided code or paths."""
    if mode not in MODES or not 0.1 <= timeout <= 30 or not 64*1024*1024 <= memory_bytes <= 256*1024*1024 or not 1 <= output_limit <= 65536:
        raise ValueError("invalid worker configuration")
    if not isinstance(input_data, bytes) or isinstance(input_limit, bool) or not isinstance(input_limit, int) or not 0 <= input_limit <= 1048576 or len(input_data) > input_limit:
        raise ValueError("invalid or oversized input")
    dependency_root = None
    if mode in ("dependencies", "dependencies_memory", "compete"):
        expected_env = Path(__file__).resolve().parents[2] / ".venv"
        if (Path(sys.prefix).resolve() != expected_env.resolve() or Path(sys.base_prefix).resolve() == expected_env.resolve()
                or Path(sys._base_executable).resolve() != (Path(sys.base_prefix) / "python.exe").resolve()):
            raise WorkerError("unexpected virtual environment")
        dependency_root = expected_env / "Lib" / "site-packages"
        if not dependency_root.is_dir() or dependency_root.resolve().parent != (expected_env / "Lib").resolve():
            raise WorkerError("invalid dependency directory")
        for package in ("numpy", "pandas", "xlrd", "openpyxl", "dateutil", "six.py", "et_xmlfile"):
            if not (dependency_root / package).exists() or not (dependency_root / package).resolve().is_relative_to(dependency_root.resolve()):
                raise WorkerError("dependency missing or outside environment")
    job = read = write = input_read = input_write = None; info = PROCESS_INFORMATION(); attr = None; assigned = False; resumed = False
    writer = None; write_errors = []; write_complete = threading.Event()
    try:
        job = CreateJob(None, None); _check(job, "CreateJobObjectW")
        limits = EXTENDED_LIMIT(); limits.BasicLimitInformation.LimitFlags = FLAGS
        limits.BasicLimitInformation.ActiveProcessLimit = 1
        limits.ProcessMemoryLimit = limits.JobMemoryLimit = memory_bytes
        _check(SetJob(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)), "SetInformationJobObject")
        observed = EXTENDED_LIMIT()
        _check(QueryJob(job, 9, ctypes.byref(observed), ctypes.sizeof(observed), None), "QueryInformationJobObject")
        if (observed.BasicLimitInformation.LimitFlags & FLAGS != FLAGS or observed.BasicLimitInformation.ActiveProcessLimit != 1 or observed.ProcessMemoryLimit != memory_bytes or observed.JobMemoryLimit != memory_bytes or observed.BasicLimitInformation.LimitFlags & (0x800 | 0x1000)):
            raise WorkerError("job limits not enforced")
        read = HANDLE(); write = HANDLE(); sa = SECURITY_ATTRIBUTES(ctypes.sizeof(SECURITY_ATTRIBUTES), None, True)
        _check(CreatePipe(ctypes.byref(read), ctypes.byref(write), ctypes.byref(sa), 0), "CreatePipe")
        input_read = HANDLE(); input_write = HANDLE()
        _check(CreatePipe(ctypes.byref(input_read), ctypes.byref(input_write), ctypes.byref(sa), 0), "CreatePipe input")
        size=SIZE_T(); InitAttrs(None,1,0,ctypes.byref(size)); _check(size.value, "attribute size")
        attr_buffer=ctypes.create_string_buffer(size.value); attr_ptr=ctypes.cast(attr_buffer,ctypes.c_void_p)
        _check(InitAttrs(attr_ptr,1,0,ctypes.byref(size)), "InitializeProcThreadAttributeList"); attr=attr_ptr
        handles=(HANDLE*2)(write.value, input_read.value)
        _check(UpdateAttrs(attr,0,0x00020002,ctypes.cast(handles,ctypes.c_void_p),ctypes.sizeof(handles),None,None), "UpdateProcThreadAttribute")
        startup=STARTUPINFOEX(); startup.StartupInfo.cb=ctypes.sizeof(startup); startup.StartupInfo.dwFlags=0x100
        startup.StartupInfo.hStdOutput=write; startup.StartupInfo.hStdError=write; startup.StartupInfo.hStdInput=input_read
        startup.lpAttributeList=attr
        exe=os.path.abspath(sys._base_executable)
        program = WORKER
        args = [exe, '-I']
        if dependency_root is not None:
            args.append('-S')
            program = "import sys;sys.path.append(sys.argv[2])\n" + WORKER
        args += ['-c', program, mode]
        if dependency_root is not None: args.append(str(dependency_root.resolve()))
        if mode == 'compete': args.append(str(Path(__file__).resolve().parent))
        command=ctypes.create_unicode_buffer(subprocess.list2cmdline(args))
        env='SystemRoot='+os.environ.get('SystemRoot',r'C:\Windows')+'\0PYTHONNOUSERSITE=1\0OPENBLAS_NUM_THREADS=1\0\0'
        envbuf=ctypes.create_unicode_buffer(env)
        _check(CreateProcess(exe,command,None,None,True,0x4|0x400|0x80000|0x08000000,ctypes.cast(envbuf,ctypes.c_void_p),None,ctypes.byref(startup.StartupInfo),ctypes.byref(info)), "CreateProcessW")
        Close(write); write=None
        Close(input_read); input_read=None
        _check(Assign(job,info.hProcess), "AssignProcessToJobObject"); assigned=True
        if Resume(info.hThread)==0xffffffff: raise WorkerError("ResumeThread failed")
        resumed=True; deadline=time.monotonic()+timeout; output=bytearray()
        def send_input():
            try:
                offset = 0
                while offset < len(input_data):
                    chunk = input_data[offset:offset + 16384]
                    buf = ctypes.create_string_buffer(chunk)
                    count = wintypes.DWORD()
                    if not Write(input_write, buf, len(chunk), ctypes.byref(count), None) or not count.value:
                        write_errors.append(True)
                        break
                    offset += count.value
            finally:
                Close(input_write)
                write_complete.set()
        pending_writer = threading.Thread(target=send_input, daemon=True)
        pending_writer.start()
        writer = pending_writer
        while True:
            available=wintypes.DWORD()
            if Peek(read,None,0,None,ctypes.byref(available),None) and available.value:
                if len(output)+available.value > output_limit: raise WorkerError("worker output exceeds limit")
                buf=ctypes.create_string_buffer(available.value); count=wintypes.DWORD()
                _check(Read(read,buf,available.value,ctypes.byref(count),None), "ReadFile")
                output.extend(buf.raw[:count.value])
            state=Wait(info.hProcess,10)
            if write_errors:
                raise WorkerError("worker input transfer failed")
            if state==0:
                if not write_complete.wait(max(0, deadline-time.monotonic())):
                    raise WorkerError("worker timeout")
                if write_errors:
                    raise WorkerError("worker input transfer failed")
                # Drain the pipe on the next loop before returning.
                remaining=wintypes.DWORD()
                if Peek(read,None,0,None,ctypes.byref(remaining),None) and remaining.value: continue
                code=wintypes.DWORD(); _check(ExitCode(info.hProcess,ctypes.byref(code)), "GetExitCodeProcess")
                return code.value,bytes(output)
            if state!=0x102: raise WorkerError("worker wait failed")
            if time.monotonic()>=deadline: raise WorkerError("worker timeout")
    finally:
        if info.hProcess:
            if assigned: TerminateJob(job,1)
            elif not resumed: TerminateProcess(info.hProcess,1)
            Wait(info.hProcess,5000)
        if writer:
            writer.join(5)
        elif input_write:
            Close(input_write)
        if attr: DeleteAttrs(attr)
        for handle in (info.hThread,info.hProcess,write,read,input_read,job):
            if handle: Close(handle)
