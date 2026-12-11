"""Synthetic in-process tests; no listeners and no personal database."""
import asyncio
import os
import subprocess
import sys
from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from app import read_only_demo_api as api
from app.read_only_demo_fixture import ReadOnlyFixture,FixtureError

posix=pytest.mark.skipif(os.name!='posix',reason='Fixture requires POSIX ownership protections')


def test_import_does_not_initialize_database_or_application():
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','PYTHONPATH') if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHON_DOTENV_DISABLED='1',DATABASE_URL='synthetic-invalid-must-not-be-read')
    script="""import os,sys,sqlite3,sqlalchemy
from sqlalchemy.engine import Engine
def forbidden(*args,**kwargs):raise AssertionError('unexpected database access')
sqlalchemy.create_engine=forbidden; Engine.connect=forbidden; sqlite3.connect=forbidden
original=type(os.environ).__getitem__
def guarded(self,key):
 if key=='DATABASE_URL':raise AssertionError('database configuration read')
 return original(self,key)
type(os.environ).__getitem__=guarded
import app.read_only_demo_api
assert 'app.main' not in sys.modules and 'dotenv' not in sys.modules
"""
    result=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr


def test_factory_rejects_fake_and_uninitialized_fixture():
    with pytest.raises(ValueError):api.create_app(object(), allowed_hosts=('testserver',))
    invalid=ReadOnlyFixture.__new__(ReadOnlyFixture);invalid._ready=False
    with pytest.raises(ValueError):api.create_app(invalid, allowed_hosts=('testserver',))


def test_readonly_hosted_entry_is_blocked():
    with pytest.raises(SystemExit,match='serving blocked'):api.main()


def test_existing_deployment_entry_remains_loopback_only():
    # Main has a separate existing synthetic entry, not D1's blocked hosted module.
    # Check its actual uvicorn binding without importing app.main or starting it.
    import ast
    from pathlib import Path
    tree=ast.parse((Path(__file__).resolve().parents[1]/'app'/'serve.py').read_text(encoding='utf-8'))
    calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)
           and isinstance(node.func.value,ast.Name) and node.func.value.id=='uvicorn' and node.func.attr=='run']
    assert len(calls)==1
    keywords={kw.arg:kw.value for kw in calls[0].keywords}
    assert ast.literal_eval(keywords['host'])=='127.0.0.1'
    assert ast.literal_eval(keywords['workers'])==1
    assert ast.literal_eval(calls[0].args[0])=='app.main:app'


def run_boundary(messages,*,path='/api/health',method='GET',query=b'',headers=()):
    observed={'dispatch':0,'received':0,'sent':[]}
    async def downstream(scope,receive,send):observed['dispatch']+=1
    iterator=iter(messages)
    async def receive():
        observed['received']+=1
        return next(iterator,{'type':'http.disconnect'})
    async def send(message):observed['sent'].append(message)
    scope={'type':'http','scheme':'https','path':path,'method':method,'query_string':query,'headers':[(b'host',b'testserver')]+list(headers)}
    asyncio.run(api.RequestBoundary(downstream, ('testserver',))(scope,receive,send))
    return observed


def test_streamed_body_rejected_without_draining():
    result=run_boundary([{'type':'http.request','body':b'not empty','more_body':True}]+[{'type':'http.request','body':b'extra','more_body':False}])
    assert result['dispatch']==0 and result['received']==1
    assert result['sent'][0]['status']==400
    assert b'not empty' not in result['sent'][-1]['body']


def test_empty_stream_is_bounded_and_duplicate_content_length_rejected():
    result=run_boundary([{'type':'http.request','body':b'','more_body':True}]*20)
    assert result['received']==api.MAX_EMPTY_BODY_MESSAGES and result['sent'][0]['status']==400
    result=run_boundary([],headers=[(b'content-length',b'0'),(b'content-length',b'0')])
    assert result['received']==0 and result['sent'][0]['status']==400


@pytest.fixture
def live_fixture():
    f=ReadOnlyFixture()
    try:yield f
    finally:f.close()


@posix
def test_exact_routes_records_and_server_calculated_insights(live_fixture):
    app=api.create_app(live_fixture, allowed_hosts=('testserver',))
    assert {(r.path,tuple(sorted(r.methods))) for r in app.routes}=={(p,('GET',)) for p in ('/api/demo/v1/records','/api/demo/v1/insights','/api/demo/v1/patterns','/api/demo/v1/readiness','/api/health','/api/ready')}
    with TestClient(app,base_url='https://testserver') as client:
        health=client.get('/api/health');ready=client.get('/api/ready')
        records=client.get('/api/demo/v1/records');insights=client.get('/api/demo/v1/insights')
        assert health.json()=={'status':'ok'} and ready.json()=={'status':'ready'}
        assert records.status_code==insights.status_code==200
        values=records.json();summary=insights.json()
        assert len(values['episodes'])==2 and values['episodes'][1]['severity']==0 and values['episodes'][1]['duration'] is None
        assert values['wellness'][0]['sleep_hours']==0 and values['wellness'][0]['stress'] is None
        assert summary['episode_count']==len(values['episodes'])==2 and summary['headache_days']==1
        assert summary['average_severity']==sum(e['severity'] for e in values['episodes'])/2==2
        assert summary['average_duration_minutes']==60 and summary['duration_count']==1
        assert summary['window_end']=='2026-01-03' and summary['timezone_name']=='UTC'
        for response in (health,ready,records,insights):
            assert 'set-cookie' not in response.headers and len(response.content)<=api.MAX_RESPONSE_BYTES
        assert 'owner_id' not in records.text and 'password_hash' not in records.text and 'readonly-fixture@' not in records.text
        with closing(live_fixture._readonly_connection()) as c:assert c.execute('SELECT count(*) FROM login_sessions').fetchone()==(0,)


@posix
def test_unknown_methods_queries_and_authentication_paths_refuse(live_fixture):
    with TestClient(api.create_app(live_fixture, allowed_hosts=('testserver',)),base_url='https://testserver') as c:
        for path in ['/api/auth/login','/api/auth/register','/api/auth/session','/api/auth/logout','/api/account','/api/export','/api/episodes','/docs','/redoc','/openapi.json','/api/demo/v1/records/']:
            response=c.get(path);assert response.status_code==404 and 'set-cookie' not in response.headers
        for method in ['POST','PUT','PATCH','DELETE','HEAD','OPTIONS']:
            assert c.request(method,'/api/demo/v1/records').status_code==405
        result=c.get('/api/demo/v1/records?private-synthetic=value')
        assert result.status_code==400 and 'private-synthetic' not in result.text
        result=c.request('GET','/api/demo/v1/records',content=b'synthetic body')
        assert result.status_code==400 and 'synthetic body' not in result.text


@posix
def test_unready_replaced_and_response_errors_are_sanitized(live_fixture,monkeypatch):
    app=api.create_app(live_fixture, allowed_hosts=('testserver',))
    with TestClient(app,base_url='https://testserver') as c:
        monkeypatch.setattr(live_fixture,'records',lambda: (_ for _ in ()).throw(RuntimeError('synthetic private detail')))
        response=c.get('/api/demo/v1/records')
        assert response.status_code==503 and 'synthetic private detail' not in response.text
        live_fixture.close()
        assert c.get('/api/ready').json()=={'status':'unavailable'} and c.get('/api/ready').status_code==503
        assert c.get('/api/demo/v1/insights').status_code==503


@posix
def test_response_size_limit_fails_closed(live_fixture,monkeypatch):
    app=api.create_app(live_fixture, allowed_hosts=('testserver',));monkeypatch.setattr(api,'MAX_RESPONSE_BYTES',1)
    with TestClient(app,base_url='https://testserver') as c:assert c.get('/api/demo/v1/records').status_code==503


@posix
def test_substituted_fixture_makes_ready_and_records_unavailable(live_fixture):
    app=api.create_app(live_fixture, allowed_hosts=('testserver',))
    with TestClient(app,base_url='https://testserver') as client:
        saved=live_fixture._directory/'preserved.sqlite'
        live_fixture._path.rename(saved)
        fd=os.open(live_fixture._path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        assert client.get('/api/ready').status_code==503
        assert client.get('/api/demo/v1/records').status_code==503
        assert client.get('/api/health').json()=={'status':'ok'}
        assert saved.exists() and live_fixture._path.exists()


def test_stalled_request_body_is_rejected_within_bound(monkeypatch):
    monkeypatch.setattr(api,'BODY_WAIT_SECONDS',0.01)
    sent=[]
    async def receive():await asyncio.Event().wait()
    async def send(message):sent.append(message)
    async def downstream(scope,receive,send):pytest.fail('stalled body was dispatched')
    scope={'type':'http','scheme':'https','path':'/api/health','method':'GET','query_string':b'','headers':[(b'host',b'testserver')]}
    asyncio.run(api.RequestBoundary(downstream, ('testserver',))(scope,receive,send))
    assert sent[0]['status']==400


@posix
def test_full_factory_never_imports_application_main():
    env={k:os.environ[k] for k in ('PATH','TMPDIR','PYTHONPATH') if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHON_DOTENV_DISABLED='1',DATABASE_URL='synthetic-invalid-must-not-be-used')
    script="""import os,sys
original=type(os.environ).__getitem__
def guarded(self,key):
 if key=='DATABASE_URL':raise AssertionError('database configuration read')
 return original(self,key)
type(os.environ).__getitem__=guarded
from app.read_only_demo_fixture import ReadOnlyFixture
from app.read_only_demo_api import create_app
f=ReadOnlyFixture(); a=create_app(f, allowed_hosts=('testserver',))
assert 'app.main' not in sys.modules and len(a.routes)==6
f.close()
"""
    result=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True,timeout=60)
    assert result.returncode==0,result.stderr


@posix
@pytest.mark.parametrize('days',[7,30,90])
def test_patterns_and_readiness_are_consistent(live_fixture,days):
    with TestClient(api.create_app(live_fixture, allowed_hosts=('testserver',)),base_url='https://testserver') as client:
        records=client.get('/api/demo/v1/records').json()
        summary=client.get('/api/demo/v1/insights').json()
        response=client.get('/api/demo/v1/patterns',params={'days':days})
        assert response.status_code==200
        pattern=response.json()
        ready=client.get('/api/demo/v1/readiness').json()
        assert pattern['days']==days and pattern['window_end']=='2026-01-03'
        assert pattern['episode_count']==summary['episode_count']==len(records['episodes'])==2
        assert pattern['headache_days']==summary['headache_days']==1
        assert pattern['average_severity']==summary['average_severity']==2.0
        assert pattern['average_duration_minutes']==summary['average_duration_minutes']==60.0
        assert pattern['missing_severity']==0 and pattern['missing_duration']==1
        assert pattern['status']=='insufficient_data' and pattern['timed_episodes']==0
        assert pattern['unrecorded_dates']==days-1
        assert pattern['symptom_frequencies']==[{'name':'Fatigue','count':1},{'name':'Nausea','count':1}]
        assert pattern['associated_factor_frequencies']==[{'name':'Stress','count':1}]
        assert ready['fictional_record_counts']['episodes']==2 and ready['missing_duration']==1
        assert ready['missing_wellness_fields']=={'sleep_hours':0,'stress':1,'hydration_ml':0}
        assert ready['model_development_ready'] is False and not ready['timed_pattern_comparison_available']
        for forbidden in ('owner_id','password','session','probability','score','readonly-fixture@'):
            assert forbidden not in response.text and forbidden not in client.get('/api/demo/v1/readiness').text
        assert len(response.content)<=api.MAX_RESPONSE_BYTES and 'set-cookie' not in response.headers


@posix
def test_pattern_query_restrictions_and_default(live_fixture):
    with TestClient(api.create_app(live_fixture, allowed_hosts=('testserver',)),base_url='https://testserver') as client:
        assert client.get('/api/demo/v1/patterns').json()['days']==30
        for query in ('days=8','days=007','days=7&days=7','days=7&other=x','days=','other=7','days='+('7'*100),'days=%37'):
            result=client.get('/api/demo/v1/patterns?'+query)
            assert result.status_code==400 and query not in result.text
        for path in api.PATHS- {api.PATTERN_PATH}:
            assert client.get(path+'?days=7').status_code==400
        for path in (api.PATTERN_PATH,'/api/demo/v1/readiness'):
            assert client.post(path).status_code==405
            assert client.request('GET',path,content=b'private').status_code==400


@posix
def test_pattern_and_readiness_refuse_failed_fixture(live_fixture,monkeypatch):
    app=api.create_app(live_fixture, allowed_hosts=('testserver',))
    def unavailable():raise RuntimeError('sensitive fixture detail')
    monkeypatch.setattr(live_fixture,'records',unavailable)
    with TestClient(app,base_url='https://testserver') as client:
        for path in ('/api/demo/v1/patterns','/api/demo/v1/readiness'):
            result=client.get(path)
            assert result.status_code==503 and 'sensitive fixture detail' not in result.text
            assert 'set-cookie' not in result.headers


def test_pattern_query_boundary_rejects_malformed_and_oversized_bytes():
    body=[{'type':'http.request','body':b'','more_body':False}]
    for query in (b'days=7&days=7',b'days=7&x=1',b'days=7%00',b'days=7'+b'x'*100,b'\xff'):
        result=run_boundary(body,path=api.PATTERN_PATH,query=query)
        assert result['dispatch']==0 and result['sent'][0]['status']==400
    for query in (b'',b'days=7',b'days=30',b'days=90'):
        assert run_boundary(body,path=api.PATTERN_PATH,query=query)['dispatch']==1


def test_host_configuration_fails_closed():
    for hosts in ((), ('*',), ('EXAMPLE.com',), ('example.com:443',), ('a', 'a')):
        with pytest.raises(ValueError,match='hosts'):api.create_app(object(),allowed_hosts=hosts)


def test_request_host_scheme_forwarding_and_limits():
    async def run(headers,scheme='https',path='/api/health'):
        sent=[];dispatched=[]
        async def app(scope,receive,send):dispatched.append(True)
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        async def send(message):sent.append(message)
        scope={'type':'http','scheme':scheme,'path':path,'method':'GET','query_string':b'','headers':headers}
        await api.RequestBoundary(app,('testserver',))(scope,receive,send)
        return dispatched,sent
    async def cases():
        good=[(b'host',b'testserver')]
        for headers,scheme,path in [([], 'https','/api/health'), ([(b'host',b'bad')],'https','/api/health'),
            (good+good,'https','/api/health'),(good,'http','/api/health'),
            (good+[(b'x-forwarded-proto',b'https')],'http','/api/health'),
            (good+[(b'x-forwarded-for',b'1.2.3.4')],'https','/api/health'),
            (good+[(b'forwarded',b'proto=https')],'https','/api/health'),
            (good+[(b'x-test',b'x'*8192)],'https','/api/health'),
            (good+[(('x-%s'%i).encode(),b'x') for i in range(33)],'https','/api/health'),
            (good,'https','/'+('x'*129)),(good+[(b'invalid name',b'x')],'https','/api/health')]:
            dispatched,sent=await run(headers,scheme,path)
            assert not dispatched and sent[0]['status']==400
            assert (b'x-content-type-options',b'nosniff') in sent[0]['headers']
        assert (await run(good))[0]
    asyncio.run(cases())


def test_admission_overload_release_exception_and_cancellation():
    async def scenario():
        started=asyncio.Event(); unblock=asyncio.Event(); active=0
        async def app(scope,receive,send):
            nonlocal active
            active+=1
            if active==api.MAX_CONCURRENT:started.set()
            await unblock.wait()
        boundary=api.RequestBoundary(app,('testserver',))
        scope={'type':'http','scheme':'https','path':'/api/health','method':'GET','query_string':b'','headers':[(b'host',b'testserver')]}
        async def receive():return {'type':'http.request','body':b'','more_body':False}
        sent=[]
        async def send(m):sent.append(m)
        tasks=[asyncio.create_task(boundary(scope,receive,send)) for _ in range(api.MAX_CONCURRENT)]
        await asyncio.wait_for(started.wait(),2)
        await asyncio.wait_for(boundary(scope,receive,send),0.5)
        assert sent[-2]['status']==503 and active==api.MAX_CONCURRENT
        tasks[0].cancel()
        with pytest.raises(asyncio.CancelledError):await tasks[0]
        sent.clear();await boundary(scope,receive,send)
        assert sent[-2]['status']==503
        unblock.set();await asyncio.gather(*tasks[1:]);await asyncio.sleep(0)
        await boundary(scope,receive,send)
        assert active==api.MAX_CONCURRENT+1
        async def broken(scope,receive,send):raise RuntimeError('secret')
        failed=api.RequestBoundary(broken,('testserver',));sent.clear()
        for i in range(api.MAX_CONCURRENT+1):await failed(scope,receive,send)
        assert all(b'secret' not in str(m).encode() for m in sent)
    asyncio.run(scenario())


@posix
def test_security_headers_on_success_and_error(live_fixture):
    with TestClient(api.create_app(live_fixture,allowed_hosts=('testserver',)),base_url='https://testserver') as c:
        for path in ('/api/health','/api/demo/v1/records','/missing'):
            r=c.get(path)
            assert r.headers['cache-control']=='no-store'
            assert r.headers['x-content-type-options']=='nosniff'
            assert r.headers['referrer-policy']=='no-referrer'
            assert r.headers['x-frame-options']=='DENY'
            assert 'set-cookie' not in r.headers
