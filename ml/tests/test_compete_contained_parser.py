import hashlib
import io
import json
import struct
import sys
import zipfile
from pathlib import Path
import pytest
import xlwt

pytestmark=pytest.mark.skipif(sys.platform!='win32',reason='Windows Job Objects required')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'/'compete'))
if sys.platform=='win32': import windows_worker as worker

SENTINEL='SENSITIVE_FICTIONAL_42'

def book(sheet, headers, rows):
    w=xlwt.Workbook(); s=w.add_sheet(sheet)
    for j,v in enumerate(headers): s.write(0,j,v)
    for i,row in enumerate(rows,1):
        for j,v in enumerate(row):
            if v is not None:s.write(i,j,v)
    result=io.BytesIO();w.save(result);return result.getvalue()

def make_archive(*, ids=None, target=None, headers=None, extra=False, corrupt=False, huge=False):
    ids=ids if ids is not None else [f'{SENTINEL}_{i}' for i in range(12)]
    target=target if target is not None else [1]*6+[2]*6
    headers=headers or ['subjid','rrydl','age round','ae']
    a=book('ADSL',['subjid'],[[f'{SENTINEL}_{i}'] for i in range(12)])
    b=book('ADACRM',headers,[[ids[i],target[i],30,1][:len(headers)] for i in range(len(ids))])
    result=io.BytesIO()
    with zipfile.ZipFile(result,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('adsl.xls', b'x'*300001 if huge else (b'bad' if corrupt else a))
        z.writestr('adacrm.xls',b)
        if extra:z.writestr('unexpected',b'x')
    return result.getvalue()

def dictionary(names=None):
    names=names if names is not None else ['subjid','rrydl','age round','ae']
    return book('DICTIONARY',['variable'],[[x] for x in names])

def frame(a,d):
    return b''.join(struct.pack('>I',len(x))+hashlib.sha256(x).digest()+x for x in (a,d))

def run(payload,**kwargs):
    return worker.run_fictional_worker('compete',input_data=payload,timeout=20,memory_bytes=256*1024*1024,**kwargs)

def test_real_fictional_end_to_end_and_sanitized_output():
    code,out=run(frame(make_archive(),dictionary()))
    assert code==0, out
    report=json.loads(out)
    assert report['status']=='ok' and all(v is None for v in report['counts'].values())
    assert SENTINEL.encode() not in out and b'ae' not in out
    assert report['peak_commit_bytes']>0 and report['elapsed_seconds']>0

@pytest.mark.parametrize('case',['digest','archive','workbook','extra','expansion','missing','duplicate','dictionary','ids','duplicate_ids','target'])
def test_real_fictional_refusals_are_sanitized(case):
    kw={}; names=None
    if case=='workbook':kw['corrupt']=True
    if case=='extra':kw['extra']=True
    if case=='expansion':kw['huge']=True
    if case=='missing':kw['headers']=['subjid','missing','age round','ae']
    if case=='duplicate':kw['headers']=['subjid','rrydl','rrydl','ae']
    if case=='dictionary':names=['subjid','rrydl']
    if case=='ids':kw['ids']=[f'{SENTINEL}_{i+1}' for i in range(12)]
    if case=='duplicate_ids':kw['ids']=[f'{SENTINEL}_{i//2}' for i in range(12)]
    if case=='target':kw['target']=[SENTINEL]+[2]*11
    a=b'not-a-zip' if case=='archive' else make_archive(**kw)
    payload=bytearray(frame(a,dictionary(names)))
    if case=='digest':payload[4]^=1
    code,out=run(bytes(payload))
    assert code!=0 and out.strip()==b'{"status":"refused"}'
    assert SENTINEL.encode() not in out

def test_real_missing_target_is_preserved_and_suppressed():
    code,out=run(frame(make_archive(target=[None]+[1]*5+[2]*6),dictionary()))
    assert code==0 and json.loads(out)['counts']['unknown'] is None

def test_real_worker_output_limit():
    with pytest.raises(worker.WorkerError,match='output exceeds'):
        run(frame(make_archive(),dictionary()),output_limit=10)

def test_oversized_input_refused_before_launch():
    with pytest.raises(ValueError,match='oversized'):
        run(b'x'*1048577)


def test_real_xlsx_dictionary():
    import openpyxl
    w=openpyxl.Workbook(); s=w.active; s.title='DICTIONARY'; s.append(['variable'])
    for v in ('subjid','rrydl','age round','ae'): s.append([v])
    out=io.BytesIO(); w.save(out)
    code,result=run(frame(make_archive(),out.getvalue()))
    assert code==0 and json.loads(result)['status']=='ok'


def test_real_larger_fictional_fixture():
    ids=[f'{SENTINEL}_{i}' for i in range(1000)]
    a=book('ADSL',['subjid'],[[v] for v in ids])
    headers=['subjid','rrydl','age round','comy','sex','hyp','dia','ae']
    b=book('ADACRM',headers,[[v,1 if i<500 else 2,30,8,1,2,2,1] for i,v in enumerate(ids)])
    data=io.BytesIO()
    with zipfile.ZipFile(data,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('adsl.xls',a); z.writestr('adacrm.xls',b)
    code,out=run(frame(data.getvalue(),dictionary(headers)))
    assert code==0
    report=json.loads(out)
    assert report['counts']=={'rows':1000,'responder':500,'non_responder':500,'unknown':0,'baseline_columns_present':5}
    print('fictional_benchmark',json.dumps(report,sort_keys=True))


def test_real_contained_parser_timeout():
    with pytest.raises(worker.WorkerError, match='timeout'):
        worker.run_fictional_worker('compete', input_data=frame(make_archive(),dictionary()), timeout=0.1, memory_bytes=256*1024*1024)


def test_real_framing_truncation_refusal():
    code,out=run(frame(make_archive(),dictionary())[:-4])
    assert code!=0 and out.strip()==b'{"status":"refused"}'
