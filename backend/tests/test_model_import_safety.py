"""Isolated regression checks for the import-safe model boundary."""
import hashlib
import os
import subprocess
import sys

from sqlalchemy.dialects.sqlite import dialect
from sqlalchemy.schema import CreateIndex, CreateTable

from app import models


def test_models_import_in_fresh_process_without_application_side_effects():
    script = r"""
import os, socket, sqlite3, sys
import sqlalchemy
from sqlalchemy.engine import Engine
def forbidden(*args, **kwargs): raise AssertionError('forbidden side effect')
sqlalchemy.create_engine = forbidden
Engine.connect = forbidden
sqlite3.connect = forbidden
socket.socket.connect = forbidden
original_getitem = type(os.environ).__getitem__
def guarded_getitem(self, key):
    if key == 'DATABASE_URL': raise AssertionError('database configuration was read')
    return original_getitem(self, key)
type(os.environ).__getitem__ = guarded_getitem
def audit(event, args):
    if event == 'open':
        mode = args[1] if len(args) > 1 else None
        flags = args[2] if len(args) > 2 else 0
        if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)):
            raise AssertionError('filesystem write attempted')
sys.addaudithook(audit)
assert 'app.main' not in sys.modules and 'dotenv' not in sys.modules and 'fastapi' not in sys.modules
import app.models as models
assert 'app.main' not in sys.modules and 'dotenv' not in sys.modules and 'fastapi' not in sys.modules
assert len(models.Base.metadata.tables) == 14
"""
    env = {key: os.environ[key] for key in ('SYSTEMROOT','WINDIR','PATH','TMP','TEMP') if key in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHON_DOTENV_DISABLED='1', DATABASE_URL='synthetic-invalid-must-not-be-read')
    result = subprocess.run([sys.executable, '-c', script], env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_model_classes_use_one_metadata_and_main_reexports_same_objects():
    from app import main
    names = ('Base','Owned','DemoDeployment','User','LoginSession','DailyCheckin','CheckinRevision',
             'SharingConsent','Episode','Wellness','EarlySymptom','Contact','Profile','AttackSession',
             'SupportPreferences','SupportFeedback')
    for name in names:
        assert getattr(main,name) is getattr(models,name)
    for mapper in models.Base.registry.mappers:
        assert mapper.local_table.metadata is models.Base.metadata
    assert len(models.Base.metadata.tables) == 14


def test_sqlite_model_ddl_matches_pre_refactor_baseline():
    # Captured from the existing declarations before extraction with locked SQLAlchemy.
    statements=[]
    for table in sorted(models.Base.metadata.tables.values(),key=lambda value:value.name):
        statements.append(str(CreateTable(table).compile(dialect=dialect())))
        statements.extend(sorted(str(CreateIndex(index).compile(dialect=dialect())) for index in table.indexes))
    assert hashlib.sha256('\n'.join(statements).encode()).hexdigest() == '2448e368a8fa91e7afc57bc0da3dbab3d62394b7fbfcddfbbbd3d1b5a404d66a'
    assert models.Episode.__table__.c.symptoms.default.arg(None) == []
    assert models.SupportPreferences.__table__.c.emergency_number.default.arg == '112'


def test_current_migration_comparison_uses_only_in_memory_database():
    from pathlib import Path
    from alembic import command
    from alembic.autogenerate import compare_metadata
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    engine=create_engine('sqlite://',poolclass=StaticPool)
    try:
        config=Config()
        config.set_main_option('script_location',str(Path(__file__).resolve().parents[1]/'alembic'))
        config.attributes['target_metadata']=models.Base.metadata
        with engine.connect() as connection:
            config.attributes['connection']=connection
            command.upgrade(config,'head')
            changes=compare_metadata(MigrationContext.configure(connection),models.Base.metadata)
        diffs=[item for group in changes for item in (group if isinstance(group,list) else [group])]
        assert sorted((item[0],item[2],item[3]) for item in diffs)==[
            ('modify_type','wellness','screen_hours'),('modify_type','wellness','sleep_hours')]
    finally:
        engine.dispose()
