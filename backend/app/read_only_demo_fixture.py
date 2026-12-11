"""Credential-free, process-owned synthetic fixture; no listener or import-time I/O.

POSIX only. The current UID, process and temporary parent are trusted. Checks
cannot defeat a hostile process with the same UID replacing paths between checks.
Targets are retained on success or failure; no automatic deletion is performed.
"""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
from contextlib import closing
from datetime import date
from types import SimpleNamespace

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from . import models
from .analytics import summarize

REFERENCE_DATE = date(2026, 1, 3)
INERT_EMAIL = 'readonly-fixture@synthetic.example.test'
INERT_CREDENTIAL = '!synthetic-disabled-no-credential!'
MAX_FIXTURE_BYTES = 2 * 1024 * 1024
FIXTURE_MARKER = 'readonly-synthetic/v1'
FIXTURE_DIGEST = '20f3139312cdcf739721f7cc05c04f012a9ad4ecf32ac41e7f2082d80f9ac910'
STAMP = '2026-01-03T12:00:00+00:00'
EXPECTED_COUNTS = {'users':1,'episodes':2,'wellness':1,'early_symptoms':1,
                   'daily_checkins':1,'checkin_revisions':1,'profiles':1,'demo_deployments':1,
                   'login_sessions':0,'contacts':0,'sharing_consents':0,'attack_sessions':0,
                   'support_preferences':0,'support_feedback':0}


class FixtureError(RuntimeError):
    pass


class ReadOnlyFixture:
    """Create exactly one new fixture; paths and database URLs are never accepted."""
    def __init__(self):
        self._ready = False
        self._pid = os.getpid()
        if os.name != 'posix' or not all(hasattr(os, key) for key in ('O_NOFOLLOW','O_DIRECTORY','geteuid')):
            raise FixtureError('POSIX fixture ownership protections required')
        self._directory = Path(tempfile.mkdtemp(prefix='migramind-readonly-synthetic-'))
        root = self._directory.lstat()
        if not stat.S_ISDIR(root.st_mode) or root.st_uid != os.geteuid() or stat.S_IMODE(root.st_mode) != 0o700:
            raise FixtureError('Private fixture directory required')
        self._root_id = (root.st_dev, root.st_ino)
        self._path = self._directory / 'fixture.sqlite'
        dirfd = os.open(self._directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            current=os.fstat(dirfd)
            if (current.st_dev,current.st_ino)!=self._root_id:
                raise FixtureError('Fixture directory changed')
            fd=os.open('fixture.sqlite',os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,0o600,dir_fd=dirfd)
            try:
                info=os.fstat(fd)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.geteuid():
                    raise FixtureError('Fixture file ownership invalid')
                self._file_id=(info.st_dev,info.st_ino)
            finally: os.close(fd)
        finally: os.close(dirfd)
        engine=None
        try:
            self._check()
            engine=create_engine('sqlite://',creator=self._writable_connection,poolclass=NullPool)
            config=Config()
            config.set_main_option('script_location',str(Path(__file__).resolve().parents[1]/'alembic'))
            config.attributes['target_metadata']=models.Base.metadata
            with engine.connect() as connection:
                config.attributes['connection']=connection
                command.upgrade(config,'010')
            self._check()
            with Session(engine) as session:
                self._seed(session)
                session.commit()
            engine.dispose()
            engine=None
            self._check()
            # Fresh read-only connection, opened only after all writable connections close.
            with closing(self._readonly_connection()) as connection:
                self._validate(connection)
            self._check()
            self._ready=True
        except BaseException:
            if engine is not None: engine.dispose()
            raise FixtureError('Synthetic fixture initialization failed; target retained') from None

    def _check(self):
        if os.getpid()!=self._pid: raise FixtureError('Fixture belongs to another process')
        root=self._directory.lstat(); info=self._path.lstat()
        if (not stat.S_ISDIR(root.st_mode) or root.st_uid!=os.geteuid() or stat.S_IMODE(root.st_mode)!=0o700
            or (root.st_dev,root.st_ino)!=self._root_id or not stat.S_ISREG(info.st_mode)
            or info.st_uid!=os.geteuid() or info.st_nlink!=1 or stat.S_IMODE(info.st_mode)!=0o600
            or info.st_size>MAX_FIXTURE_BYTES
            or (info.st_dev,info.st_ino)!=self._file_id or set(os.listdir(self._directory))!={self._path.name}):
            raise FixtureError('Fixture identity or contents changed')

    def _writable_connection(self):
        self._check()
        connection=sqlite3.connect(self._path.as_uri()+'?mode=rw',uri=True)
        try:
            self._check()
            connection.execute('PRAGMA foreign_keys=ON')
            return connection
        except BaseException:
            connection.close(); raise

    def _readonly_connection(self):
        self._check()
        connection=sqlite3.connect(self._path.as_uri()+'?mode=ro',uri=True)
        try:
            self._check()
            connection.execute('PRAGMA query_only=ON')
            if connection.execute('PRAGMA query_only').fetchone()!=(1,):raise FixtureError('Read-only guard unavailable')
            return connection
        except BaseException:
            connection.close(); raise

    @staticmethod
    def _seed(session):
        user=models.User(id=1,email=INERT_EMAIL,display_name='Fictional example',password_hash=INERT_CREDENTIAL,created_at=STAMP)
        session.add(user);session.flush()
        session.add_all([
            models.DemoDeployment(id=1,fixture_version=FIXTURE_MARKER,created_at=STAMP),
            models.Episode(id=1,owner_id=1,date='2026-01-02',severity=4,duration=60,trigger='Stress',notes='Fictional example',symptoms=['Nausea']),
            models.Episode(id=2,owner_id=1,date='2026-01-02',severity=0,duration=None,trigger='Unknown',notes='Fictional example',symptoms=['Fatigue']),
            models.Wellness(id=1,owner_id=1,date='2026-01-02',timezone_name='UTC',recorded_at=STAMP,sleep_hours=0.0,sleep_quality=None,stress=None,hydration_ml=0,missed_meals=False,screen_hours=None,menstrual_notes=None,episode_observation='episode',observation_recorded_at=STAMP),
            models.EarlySymptom(id=1,owner_id=1,symptom='Fatigue',onset_at='2026-01-02T09:00:00+00:00',timezone_name='UTC',recorded_at=STAMP,notes='Fictional observation'),
            models.Profile(id=1,owner_id=1,name='Fictional example',support='Quiet company',avoid='Bright lights',communication='Ask first',environment='A quiet room'),
        ])
        values={'date':'2026-01-02','timezone_name':'UTC','status':'migraine','event_at':'2026-01-02T12:00:00+00:00','observed_at':STAMP,'sleep_hours':0,'stress':None}
        session.add(models.DailyCheckin(id=1,owner_id=1,date='2026-01-02',timezone_name='UTC',created_at=STAMP,revision=1,values=values));session.flush()
        session.add(models.CheckinRevision(id=1,owner_id=1,checkin_id=1,revision=1,action='creation',recorded_at=STAMP,values=values))

    def _validate(self,connection):
        if connection.execute('PRAGMA query_only').fetchone()!=(1,):raise FixtureError('Read-only guard unavailable')
        if connection.execute('SELECT version_num FROM alembic_version').fetchall()!=[('010',)]:raise FixtureError('Unexpected revision')
        if connection.execute('PRAGMA foreign_key_check').fetchall():raise FixtureError('Invalid fixture relationships')
        for table, expected in EXPECTED_COUNTS.items():
            if connection.execute('SELECT count(*) FROM "'+table+'"').fetchone()[0]!=expected:raise FixtureError('Unexpected fixture row count')
        tables={row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        if tables != set(EXPECTED_COUNTS)|{'alembic_version'}:raise FixtureError('Unexpected fixture schema')
        if connection.execute("SELECT name FROM sqlite_master WHERE type IN ('view','trigger')").fetchall():raise FixtureError('Unexpected fixture schema')
        if connection.execute('PRAGMA integrity_check(1)').fetchone()!=('ok',):raise FixtureError('Fixture integrity failed')
        rows={table:connection.execute('SELECT * FROM "'+table+'" ORDER BY id LIMIT ?', (EXPECTED_COUNTS[table]+1,)).fetchall() for table in sorted(EXPECTED_COUNTS)}
        digest=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if digest!=FIXTURE_DIGEST:raise FixtureError('Unexpected fixture contents')
        if connection.execute('SELECT id,email,password_hash FROM users').fetchall()!=[(1,INERT_EMAIL,INERT_CREDENTIAL)]:raise FixtureError('Unexpected fixture identity')
        if connection.execute('SELECT id,fixture_version FROM demo_deployments').fetchall()!=[(1,FIXTURE_MARKER)]:raise FixtureError('Unexpected fixture marker')
        if connection.execute('SELECT id,date,severity,duration,owner_id FROM episodes ORDER BY id').fetchall()!=[(1,'2026-01-02',4,60,1),(2,'2026-01-02',0,None,1)]:raise FixtureError('Unexpected episode fixture')
        if connection.execute('SELECT id,date,sleep_hours,hydration_ml,owner_id FROM wellness').fetchall()!=[(1,'2026-01-02',0.0,0,1)]:raise FixtureError('Unexpected wellness fixture')
        if connection.execute('SELECT id,owner_id,date,revision FROM daily_checkins').fetchall()!=[(1,1,'2026-01-02',1)]:raise FixtureError('Unexpected check-in fixture')
        if connection.execute('SELECT id,owner_id,symptom FROM early_symptoms').fetchall()!=[(1,1,'Fatigue')]:raise FixtureError('Unexpected early symptom fixture')
        if connection.execute('SELECT id,owner_id,name FROM profiles').fetchall()!=[(1,1,'Fictional example')]:raise FixtureError('Unexpected profile fixture')

    def verify(self):
        if not self._ready:raise FixtureError('Fixture is not ready')
        try:
            with closing(self._readonly_connection()) as connection:self._validate(connection)
            self._check()
            return True
        except Exception:raise FixtureError('Synthetic fixture unavailable') from None

    def records(self):
        """Return only bounded fictional display fields; never expose a connection."""
        if not self._ready:raise FixtureError('Fixture is not ready')
        try:
            with closing(self._readonly_connection()) as connection:
                self._validate(connection)
                episodes=[{'date':r[0],'severity':r[1],'duration':r[2],'trigger':r[3],
                           'notes':r[4],'symptoms':json.loads(r[5])}
                          for r in connection.execute('SELECT date,severity,duration,trigger,notes,symptoms FROM episodes ORDER BY id LIMIT 3')]
                wellness=[{'date':r[0],'sleep_hours':r[1],'stress':r[2],'hydration_ml':r[3]}
                          for r in connection.execute('SELECT date,sleep_hours,stress,hydration_ml FROM wellness ORDER BY id LIMIT 2')]
                early=[{'symptom':r[0],'onset_at':r[1]} for r in connection.execute('SELECT symptom,onset_at FROM early_symptoms ORDER BY id LIMIT 2')]
                daily=[{'date':r[0],'revision':r[1],'status':json.loads(r[2])['status']}
                       for r in connection.execute('SELECT date,revision,"values" FROM daily_checkins ORDER BY id LIMIT 2')]
                profile=[{'name':r[0],'support':r[1],'avoid':r[2],'communication':r[3],'environment':r[4]}
                         for r in connection.execute('SELECT name,support,avoid,communication,environment FROM profiles ORDER BY id LIMIT 2')]
            self._check()
            if len(episodes)!=2 or len(wellness)!=1 or len(early)!=1 or len(daily)!=1 or len(profile)!=1:
                raise FixtureError('Unexpected fixture projection')
            return {'episodes':episodes,'wellness':wellness,'early_symptoms':early,'daily_status':daily,'support_profile':profile[0]}
        except Exception:raise FixtureError('Synthetic fixture unavailable') from None

    def summary(self):
        if not self.verify():raise FixtureError('Fixture is not ready')
        try:
            with closing(self._readonly_connection()) as connection:
                episodes=[SimpleNamespace(date=r[0],severity=r[1],duration=r[2],started_at=None,ended_at=None) for r in connection.execute('SELECT date,severity,duration FROM episodes ORDER BY id LIMIT 3')]
                wellness=[SimpleNamespace(date=r[0]) for r in connection.execute('SELECT date FROM wellness ORDER BY id LIMIT 2')]
            self._check()
            return summarize(episodes,wellness,REFERENCE_DATE,'UTC')
        except Exception:raise FixtureError('Synthetic fixture unavailable') from None

    def close(self):
        self._ready=False
