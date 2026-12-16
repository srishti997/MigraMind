from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, update
from pathlib import Path
import os
import subprocess
import sys
from alembic import command
from alembic.config import Config

from app.hosted_sandbox import create_sandbox_app, initialize_synthetic_schema, quota

ORIGIN = 'https://demo.example.test'


@pytest.fixture
def sandbox(tmp_path):
    path = tmp_path / 'fictional-sandbox-synthetic.sqlite'
    engine = create_engine('sqlite:///' + path.as_posix(), connect_args={'check_same_thread': False, 'timeout': 10})
    initialize_synthetic_schema(engine)
    now = [1700000000]
    app = create_sandbox_app(engine, origin=ORIGIN, clock=lambda: now[0])
    yield engine, app, now
    engine.dispose()


def client(app):
    return TestClient(app, base_url=ORIGIN, headers={'Origin': ORIGIN})


def start(c):
    r = c.post('/sandbox/session', json={})
    assert r.status_code == 200, r.text
    c.headers['X-Sandbox-CSRF'] = r.json()['csrf_token']
    assert 'Secure' in r.headers['set-cookie'] and 'HttpOnly' in r.headers['set-cookie']
    return r


def test_isolation_crud_restart_and_revocation(sandbox):
    engine, app, now = sandbox
    with client(app) as a, client(app) as b:
        start(a); start(b)
        assert a.post('/sandbox/records', json={'preset':'episode_example'}).status_code == 200
        entry = a.get('/sandbox/records').json()['records'][0]
        assert b.get('/sandbox/records').json()['records'] == []
        assert b.request('DELETE','/sandbox/records',json={'id':entry['id']}).status_code == 404
        assert a.put('/sandbox/records',json={'id':entry['id'],'preset':'wellness_example'}).status_code == 200
        restarted = create_sandbox_app(engine,origin=ORIGIN,clock=lambda:now[0])
        with client(restarted) as fresh:
            fresh.cookies.update(a.cookies); fresh.headers['X-Sandbox-CSRF'] = a.headers['X-Sandbox-CSRF']
            assert fresh.get('/sandbox/records').json()['records'][0]['preset'] == 'wellness_example'
            assert fresh.request('DELETE','/sandbox/records',json={'id':entry['id']}).status_code == 200
            assert fresh.post('/sandbox/revoke',json={}).status_code == 200
        assert a.get('/sandbox/records').status_code == 401


def test_expiry_origin_csrf_and_input_guards(sandbox):
    _,app,now=sandbox
    with client(app) as c:
        start(c)
        assert c.get('/sandbox/records',headers={'X-Sandbox-CSRF':'bad'}).status_code == 401
        assert c.post('/sandbox/records',json={'preset':'episode_example','notes':'private'}).status_code == 422
        assert c.post('/sandbox/records',content='{"preset":"episode_example","preset":"wellness_example"}',headers={'Content-Type':'application/json'}).status_code == 422
        assert c.post('/sandbox/records',json={'preset':'not-a-preset'}).status_code == 422
        assert c.post('/sandbox/records',content='x'*257,headers={'Content-Type':'application/json'}).status_code == 413
        assert c.get('/sandbox/records',headers={'Origin':'https://attacker.example.test'}).status_code == 403
        assert c.post('/sandbox/session',json={}).status_code == 409
        now[0]+=3600
        assert c.get('/sandbox/records').status_code == 401


def test_limits_and_reset_does_not_reset_action_budget(sandbox):
    _,app,_=sandbox
    with client(app) as c:
        start(c)
        for _ in range(6): assert c.post('/sandbox/records',json={'preset':'episode_example'}).status_code == 200
        assert c.post('/sandbox/records',json={'preset':'episode_example'}).status_code == 422
        for _ in range(18): assert c.post('/sandbox/reset',json={}).status_code == 200
        assert c.post('/sandbox/reset',json={}).status_code == 429
        assert c.post('/sandbox/revoke',json={}).status_code == 200


def test_concurrent_mutations_cannot_exceed_capacity(sandbox):
    _,app,_=sandbox
    with client(app) as c:
        start(c)
        cookie=c.cookies.get('__Host-migramind_sandbox'); csrf=c.headers['X-Sandbox-CSRF']
        def create(_):
            with client(app) as other:
                other.cookies.set('__Host-migramind_sandbox',cookie)
                other.headers['X-Sandbox-CSRF']=csrf
                return other.post('/sandbox/records',json={'preset':'episode_example'}).status_code
        with ThreadPoolExecutor(max_workers=8) as pool: result=list(pool.map(create,range(12)))
        assert result.count(200)==6 and len(c.get('/sandbox/records').json()['records'])==6


def test_separate_migration_and_required_injected_connection(tmp_path):
    config=Config(); config.set_main_option('script_location',str(Path(__file__).resolve().parents[1]/'hosted_sandbox_migrations'))
    with pytest.raises(RuntimeError, match='injected|Explicit'):
        command.upgrade(config,'head')
    engine=create_engine('sqlite:///'+(tmp_path/'migration-synthetic.sqlite').as_posix())
    with engine.begin() as conn:
        config.attributes['connection']=conn
        command.upgrade(config,'head')
    with client(create_sandbox_app(engine,origin=ORIGIN)) as c:
        start(c)
        assert c.post('/sandbox/records',json={'preset':'checkin_example'}).status_code == 200
    engine.dispose()


def test_session_creation_is_globally_bounded_and_expired_rows_are_reclaimed(sandbox):
    _,app,now=sandbox
    for _ in range(20):
        with client(app) as c: assert c.post('/sandbox/session',json={}).status_code==200
    with client(app) as c: assert c.post('/sandbox/session',json={}).status_code==429
    now[0]+=3601
    with client(app) as c: assert c.post('/sandbox/session',json={}).status_code==200


def test_fictional_records_survive_new_python_process(tmp_path):
    path=tmp_path/'restart-synthetic.sqlite'; url='sqlite:///'+path.as_posix()
    engine=create_engine(url,connect_args={'check_same_thread':False}); initialize_synthetic_schema(engine)
    with client(create_sandbox_app(engine,origin=ORIGIN)) as c:
        start(c); assert c.post('/sandbox/records',json={'preset':'episode_example'}).status_code==200
        env={**os.environ,'SANDBOX_TEST_URL':url,'SANDBOX_TEST_COOKIE':c.cookies.get('__Host-migramind_sandbox'), 'SANDBOX_TEST_CSRF':c.headers['X-Sandbox-CSRF']}
        code="""import os
from sqlalchemy import create_engine
from fastapi.testclient import TestClient
from app.hosted_sandbox import create_sandbox_app
e=create_engine(os.environ['SANDBOX_TEST_URL'],connect_args={'check_same_thread':False})
with TestClient(create_sandbox_app(e,origin='https://demo.example.test'),base_url='https://demo.example.test',headers={'Origin':'https://demo.example.test','X-Sandbox-CSRF':os.environ['SANDBOX_TEST_CSRF']}) as c:
 c.cookies.set('__Host-migramind_sandbox',os.environ['SANDBOX_TEST_COOKIE'])
 assert c.get('/sandbox/records').json()['records'][0]['preset']=='episode_example'
e.dispose()
"""
        result=subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).resolve().parents[1],env=env,capture_output=True,text=True,timeout=30)
        assert result.returncode==0,'synthetic subprocess failed'
    engine.dispose()


def test_global_request_budget_applies_to_reads(sandbox):
    engine,app,now=sandbox
    with client(app) as c:
        start(c)
        with engine.begin() as conn:
            conn.execute(update(quota).values(request_window=now[0]//60,requests=600))
        assert c.get('/sandbox/records').status_code == 429
        now[0]+=60
        assert c.get('/sandbox/records').status_code == 200


def test_concurrent_resets_respect_action_limit(sandbox):
    _,app,_=sandbox
    with client(app) as c:
        start(c)
        for _ in range(20): assert c.post('/sandbox/reset',json={}).status_code==200
        cookie=c.cookies.get('__Host-migramind_sandbox'); csrf=c.headers['X-Sandbox-CSRF']
        def reset(_):
            with client(app) as other:
                other.cookies.set('__Host-migramind_sandbox',cookie); other.headers['X-Sandbox-CSRF']=csrf
                return other.post('/sandbox/reset',json={}).status_code
        with ThreadPoolExecutor(max_workers=8) as pool: result=list(pool.map(reset,range(12)))
        assert result.count(200)==4 and result.count(429)==8
        assert c.get('/sandbox/records').json()['actions_used']==24


def test_ordinary_database_name_rejected_before_file_creation(tmp_path):
    path=tmp_path/'personal.sqlite'; engine=create_engine('sqlite:///'+path.as_posix())
    with pytest.raises(ValueError,match='synthetic'):
        initialize_synthetic_schema(engine)
    assert not path.exists()
    engine.dispose()
