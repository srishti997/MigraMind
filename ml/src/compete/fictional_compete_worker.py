"""Fixed synthetic-only validation executed within the Windows worker."""
import hashlib
import io
import json
import struct
import sys
import time
import ctypes
import hmac
import numbers
import pandas as pd
import data_loader
import fictional_extract
import disclosure
import workbook_preflight

# Provisional subset only; actual source dictionary and timing remain unverified.
BASELINE = frozenset(('age round','comy','migpl1_v1','migpl3_v1','msqr_v1','msqp_v1','msqe_v1','sex','migzz_v1','mi','ang','smoke','hyp','dia','jwtt','bmi cat','ech29_v1'))
MAX_ARCHIVE = 700000
MAX_DICTIONARY = 200000

def _read_component(stream, maximum):
    header=stream.read(36)
    if len(header)!=36: raise ValueError('framing')
    size=struct.unpack('>I',header[:4])[0]
    if not 0<size<=maximum: raise ValueError('size')
    data=stream.read(size)
    if len(data)!=size or not hmac.compare_digest(hashlib.sha256(data).digest(),header[4:]): raise ValueError('digest')
    return data

def main():
    started=time.perf_counter()
    source=sys.stdin.buffer.read(1048577)
    if len(source)>1048576: raise ValueError('input')
    stream=io.BytesIO(source)
    archive=_read_component(stream,MAX_ARCHIVE)
    dictionary=_read_component(stream,MAX_DICTIONARY)
    if stream.read(1): raise ValueError('framing')
    files=fictional_extract.extract_fictional(archive,max_files=2,max_member_bytes=300000,max_total_bytes=500000)
    if set(files)!={'adsl.xls','adacrm.xls'}: raise ValueError('inventory')
    a=data_loader.read_workbook(files['adsl.xls'],format='xls',sheet='ADSL',required=('subjid',))
    b=data_loader.read_workbook(files['adacrm.xls'],format='xls',sheet='ADACRM',required=('subjid','rrydl'))
    dict_format='xlsx' if dictionary.startswith(b'PK\x03\x04') else 'xls'
    if dict_format=='xlsx': workbook_preflight.preflight_xlsx(dictionary,max_input=MAX_DICTIONARY,max_members=100,max_expanded=1000000,max_member=500000)
    d=data_loader.read_workbook(dictionary,format=dict_format,sheet='DICTIONARY',required=('variable',))
    variables=d['variable']
    if variables.isna().any() or not variables.map(lambda x:isinstance(x,str) and bool(x.strip())).all(): raise ValueError('dictionary')
    names=variables.map(str.strip)
    if names.duplicated().any() or not set(a.columns).union(b.columns).issubset(set(names)): raise ValueError('dictionary')
    for x in (a,b):
        ids=x['subjid']
        if ids.isna().any() or ids.duplicated().any(): raise ValueError('ids')
    if set(a['subjid'])!=set(b['subjid']): raise ValueError('ids')
    target=b['rrydl']; missing=target.isna()
    valid=target.map(lambda x:pd.isna(x) or isinstance(x,numbers.Real) and not isinstance(x,bool) and x in (1,2))
    if not valid.all(): raise ValueError('target')
    baseline=sorted(BASELINE.intersection(b.columns))
    counts={'rows':int(len(b)),'responder':int((target==1).sum()),'non_responder':int((target==2).sum()),'unknown':int(missing.sum()),'baseline_columns_present':len(baseline)}
    # All released counts are suppressed together, preventing subtraction within this report.
    safe=disclosure.suppress_counts(counts)
    class PMC(ctypes.Structure):
        _fields_=[('cb',ctypes.c_ulong),('faults',ctypes.c_ulong),('peak_working',ctypes.c_size_t),('working',ctypes.c_size_t),('peak_paged',ctypes.c_size_t),('paged',ctypes.c_size_t),('peak_nonpaged',ctypes.c_size_t),('nonpaged',ctypes.c_size_t),('pagefile',ctypes.c_size_t),('peak_pagefile',ctypes.c_size_t)]
    proc=ctypes.WinDLL('kernel32').GetCurrentProcess; proc.restype=ctypes.c_void_p
    getmem=ctypes.WinDLL('psapi').GetProcessMemoryInfo; getmem.argtypes=(ctypes.c_void_p,ctypes.POINTER(PMC),ctypes.c_ulong); getmem.restype=ctypes.c_int
    pm=PMC(); pm.cb=ctypes.sizeof(pm)
    if not getmem(proc(),ctypes.byref(pm),pm.cb): raise ValueError('memory')
    return {'status':'ok','counts':safe,'elapsed_seconds':round(time.perf_counter()-started,3),'peak_working_set_bytes':pm.peak_working,'peak_commit_bytes':pm.peak_pagefile}
