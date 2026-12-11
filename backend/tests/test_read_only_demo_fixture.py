"""Synthetic fixture tests: no personal database, network or service listener."""
import os
import sqlite3
import stat
import subprocess
import sys
from contextlib import closing

import pytest
from argon2.exceptions import InvalidHashError
from app.auth import hasher

from app import read_only_demo_fixture as fixture

posix=pytest.mark.skipif(os.name!='posix',reason='Fixture requires POSIX ownership protections')


def test_import_is_inert_in_a_fresh_process():
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','PYTHONPATH') if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHON_DOTENV_DISABLED='1',DATABASE_URL='synthetic-invalid-must-not-be-read')
    script="""import os, sys, sqlite3, sqlalchemy
from sqlalchemy.engine import Engine
def forbidden(*args,**kwargs): raise AssertionError('unexpected connection')
sqlalchemy.create_engine=forbidden
Engine.connect=forbidden
sqlite3.connect=forbidden
original_getitem=type(os.environ).__getitem__
def guarded_getitem(self,key):
 if key=='DATABASE_URL': raise AssertionError('application database configuration read')
 return original_getitem(self,key)
type(os.environ).__getitem__=guarded_getitem
import app.read_only_demo_fixture
assert 'app.main' not in sys.modules and 'dotenv' not in sys.modules
"""
    result=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr


def test_no_caller_database_path_or_url_is_accepted():
    with pytest.raises(TypeError):fixture.ReadOnlyFixture('sqlite:///synthetic-existing.sqlite')
    with pytest.raises(TypeError):fixture.ReadOnlyFixture(database_url='sqlite://')


def test_inert_credential_is_not_a_valid_argon2_hash():
    # Authentication uses Argon2 verify and handles InvalidHashError as refusal.
    with pytest.raises(InvalidHashError):hasher.verify(fixture.INERT_CREDENTIAL,'synthetic-attempt')
    assert fixture.INERT_EMAIL!='demo@synthetic.example.test'


def test_non_posix_refuses_before_creating_target(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail('Target creation must not be attempted')
    monkeypatch.setattr(fixture.tempfile,'mkdtemp',forbidden)
    with monkeypatch.context() as m:
        m.setattr(fixture.os,'name','nt')
        with pytest.raises(fixture.FixtureError,match='POSIX'):fixture.ReadOnlyFixture()


@posix
def test_complete_initialization_does_not_import_application_main():
    env={k:os.environ[k] for k in ('PATH','TMPDIR','PYTHONPATH') if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',PYTHON_DOTENV_DISABLED='1',DATABASE_URL='synthetic-invalid-must-not-be-used')
    script="""import os, sys
original=type(os.environ).__getitem__
def guarded(self,key):
 if key=='DATABASE_URL': raise AssertionError('application database configuration read')
 return original(self,key)
type(os.environ).__getitem__=guarded
from app.read_only_demo_fixture import ReadOnlyFixture
f=ReadOnlyFixture(); assert f.verify(); assert 'app.main' not in sys.modules; f.close()
"""
    result=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True,timeout=60)
    assert result.returncode==0,result.stderr


@posix
def test_fresh_migrated_fixture_is_complete_readonly_and_deterministic():
    f=fixture.ReadOnlyFixture()
    try:
        assert f.verify()
        root=f._directory.lstat();target=f._path.lstat()
        assert root.st_uid==os.geteuid() and stat.S_IMODE(root.st_mode)==0o700
        assert target.st_uid==os.geteuid() and stat.S_IMODE(target.st_mode)==0o600
        assert (target.st_dev,target.st_ino)==f._file_id and target.st_nlink==1
        assert not hasattr(f,'_engine')
        assert fixture.REFERENCE_DATE.isoformat()=='2026-01-03'
        with closing(f._readonly_connection()) as c:
            assert c.execute('SELECT version_num FROM alembic_version').fetchall()==[('010',)]
            assert c.execute('SELECT COUNT(*) FROM login_sessions').fetchone()==(0,)
            assert c.execute('SELECT password_hash FROM users').fetchone()==(fixture.INERT_CREDENTIAL,)
            assert c.execute('SELECT severity,duration FROM episodes ORDER BY id').fetchall()==[(4,60),(0,None)]
            assert c.execute('SELECT sleep_hours,stress,hydration_ml FROM wellness').fetchone()==(0.0,None,0)
            assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
        summary=f.summary()
        assert (summary['episode_count'],summary['headache_days'],summary['average_severity'],summary['severity_count'],summary['average_duration_minutes'],summary['duration_count'])==(2,1,2.0,2,60.0,1)
        assert summary['window_end']=='2026-01-03' and summary['timezone_name']=='UTC'
    finally:f.close()
    with pytest.raises(fixture.FixtureError):f.verify()


@posix
def test_independent_initializations_never_reuse_a_target():
    a=fixture.ReadOnlyFixture();b=fixture.ReadOnlyFixture()
    try:
        assert a._path!=b._path and a._file_id!=b._file_id
        assert a.summary()==b.summary()
    finally:a.close();b.close()


@posix
def test_readonly_mode_and_query_only_each_reject_writes():
    f=fixture.ReadOnlyFixture()
    try:
        with closing(f._readonly_connection()) as c:
            for sql in ('INSERT INTO users (email,display_name,password_hash,created_at) VALUES ("x","x","x","x")','UPDATE episodes SET severity=9','DELETE FROM episodes','CREATE TABLE forbidden (id INTEGER)'):
                with pytest.raises(sqlite3.OperationalError):c.execute(sql)
            c.execute('PRAGMA query_only=OFF')
            with pytest.raises(sqlite3.OperationalError):c.execute('DELETE FROM episodes')
        assert f.verify()
    finally:f.close()


@posix
def test_unexpected_sidecar_is_retained_and_rejected():
    f=fixture.ReadOnlyFixture()
    try:
        extra=f._directory/'fixture.sqlite-wal';extra.write_bytes(b'fictional sentinel')
        with pytest.raises(fixture.FixtureError):f.verify()
        assert extra.read_bytes()==b'fictional sentinel'
    finally:f.close()


@posix
@pytest.mark.parametrize('replacement',['file','symlink'])
def test_substituted_file_is_retained_and_rejected(replacement):
    f=fixture.ReadOnlyFixture()
    try:
        preserved=f._directory/'preserved.sqlite';f._path.rename(preserved)
        if replacement=='symlink':os.symlink(preserved.name,f._path)
        else:
            fd=os.open(f._path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        with pytest.raises(fixture.FixtureError):f.verify()
        assert preserved.exists() and f._path.exists()
    finally:f.close()


@posix
@pytest.mark.parametrize('stage',['migration','seed','interrupted'])
def test_failed_initialization_never_publishes_fixture(monkeypatch,stage):
    obj=fixture.ReadOnlyFixture.__new__(fixture.ReadOnlyFixture)
    def fail(*args,**kwargs):
        if stage=='interrupted':raise KeyboardInterrupt()
        raise RuntimeError('synthetic failure')
    if stage in ('migration','interrupted'):monkeypatch.setattr(fixture.command,'upgrade',fail)
    else:monkeypatch.setattr(fixture.ReadOnlyFixture,'_seed',fail)
    with pytest.raises(fixture.FixtureError,match='initialization failed'):obj.__init__()
    assert obj._ready is False
    with pytest.raises(fixture.FixtureError):obj.verify()
    assert obj._path.exists()


@posix
@pytest.mark.parametrize('mutation',[
    "INSERT INTO login_sessions(user_id,token_digest,csrf_token,expires_at) VALUES(NULL,'synthetic','synthetic','2000')",
    "UPDATE episodes SET notes='unexpected' WHERE id=1",
    'CREATE TABLE unexpected_synthetic (id INTEGER)',
])
def test_oversized_or_changed_fixture_is_rejected(mutation):
    f=fixture.ReadOnlyFixture()
    try:
        with closing(sqlite3.connect(f._path.as_uri()+'?mode=rw',uri=True)) as c:
            c.execute(mutation);c.commit()
        with pytest.raises(fixture.FixtureError):f.verify()
    finally:f.close()


@posix
def test_no_application_database_configuration_is_used(monkeypatch):
    seen=[];create=fixture.create_engine
    def observed(url,*args,**kwargs):seen.append(url);return create(url,*args,**kwargs)
    monkeypatch.setattr(fixture,'create_engine',observed)
    monkeypatch.setenv('DATABASE_URL','synthetic-invalid-must-not-be-used')
    f=fixture.ReadOnlyFixture()
    try:assert f.verify() and seen==['sqlite://']
    finally:f.close()


@posix
def test_oversized_database_file_is_refused_before_reading():
    f=fixture.ReadOnlyFixture()
    try:
        with open(f._path,'ab') as stream:stream.truncate(fixture.MAX_FIXTURE_BYTES+1)
        with pytest.raises(fixture.FixtureError):f.verify()
        assert f._path.stat().st_size==fixture.MAX_FIXTURE_BYTES+1
    finally:f.close()
