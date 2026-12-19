"""Offline contracts only. Never contact a PostgreSQL server."""
from unittest.mock import MagicMock
from app.stage_policy import BOUNDARY
import pytest
import supabase_stage as stage


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    def reject(*args, **kwargs):
        pytest.fail("Unexpected database connection")
    monkeypatch.setattr(stage.psycopg, "connect", reject)


def test_offline_plan(capsys):
    stage.main("Plan", "")
    output = capsys.readouterr().out
    assert stage.DDL in output and stage.SETUP in output
    assert "REVOKE TEMP" not in output
    assert "FROM PUBLIC" not in stage.DDL.split("CREATE SCHEMA")[0]
    assert "SET LOCAL ROLE mm_stage_migrator" in output


@pytest.mark.parametrize("index", range(1,len(stage.BLOCKS)))
def test_block_before_ddl(index):
    db = MagicMock()
    flags = [False] * len(stage.BLOCKS)
    flags[index] = True
    db.execute.return_value.fetchone.return_value = tuple(flags)
    with pytest.raises(SystemExit) as error:
        stage.provision(db,{})
    assert stage.BLOCKS[index] in str(error.value)
    db.execute.assert_called_once_with(stage.PREFLIGHT)
    db.pgconn.encrypt_password.assert_not_called()


def test_check_never_provisions(monkeypatch,tmp_path):
    path = tmp_path / "stub"
    path.write_bytes(b"offline")
    monkeypatch.setattr(stage,"CA_HASH",stage.hashlib.sha256(path.read_bytes()).hexdigest())
    db = MagicMock()
    db.execute.return_value.fetchone.return_value = (False,)*len(stage.BLOCKS)
    monkeypatch.setattr(stage,"hidden",lambda label:"fiction")
    monkeypatch.setattr(stage,"connect",lambda *args:db)
    db.__enter__.return_value = db
    stage.main("Check",path)
    assert [call.args[0] for call in db.execute.call_args_list] == [
        "SET TRANSACTION READ ONLY",stage.PREFLIGHT,BOUNDARY]


def test_rendering_excludes_passwords():
    db = MagicMock()
    db.execute.return_value.fetchone.side_effect = [
        (False,)*len(stage.BLOCKS), (True,)*6]
    db.pgconn.encrypt_password.return_value = b"SCRAM-SHA-256$dummy"
    stage.provision(db,{stage.MIG:"fiction-one",stage.ROLE:"fiction-two"})
    statement = db.execute.call_args_list[2].args[0].as_string()
    assert "fiction-" not in statement
    assert statement.count("SCRAM-SHA-256$dummy")==2


def test_pooler_identity_check(monkeypatch):
    db = MagicMock()
    db.info.host,db.info.port,db.info.server_version = stage.HOST,5432,170012
    db.info.user = stage.ROLE+"."+stage.REF
    db.pgconn.ssl_in_use = True
    db.execute.return_value.fetchone.return_value = ("postgres","postgres","postgres",[stage.SCHEMA])
    fake = MagicMock(return_value=db)
    monkeypatch.setattr(stage.psycopg,"connect",fake)
    with pytest.raises(SystemExit,match="SQL identity"):
        stage.connect(stage.ROLE,"fiction","test-ca")
    assert fake.call_args.kwargs["sslmode"]=="verify-full"
    assert fake.call_args.kwargs["sslrootcert"]=="test-ca"
    db.close.assert_called_once()


def test_check_reports_public_temp_without_role_names(monkeypatch,tmp_path,capsys):
    ca = tmp_path / "ca"
    ca.write_bytes(b"offline")
    monkeypatch.setattr(stage,"CA_HASH",stage.hashlib.sha256(ca.read_bytes()).hexdigest())
    db = MagicMock()
    db.__enter__.return_value = db
    db.execute.return_value.fetchone.side_effect = [(True,False,False,False,False,False),(3,4)]
    monkeypatch.setattr(stage,"hidden",lambda label:"private-fixture")
    monkeypatch.setattr(stage,"connect",lambda *args:db)
    assert stage.cli("Check",ca)==0
    output = capsys.readouterr().out
    assert "[EXCEPTION] PUBLIC TEMP" in output and "3 login, 4 non-login" in output
    assert "private-fixture" not in output
    assert [c.args[0] for c in db.execute.call_args_list]==[
        "SET TRANSACTION READ ONLY",stage.PREFLIGHT,stage.TEMP_REVIEW,BOUNDARY]


def test_connection_failure_is_sanitised(monkeypatch,capsys):
    def fail(*args):
        raise stage.psycopg.OperationalError("private-fixture")
    monkeypatch.setattr(stage,"main",fail)
    assert stage.cli("Check","unused")==1
    output = capsys.readouterr().out
    assert "Pooler connection failed" in output and "private-fixture" not in output


def test_only_pinned_fictional_target(monkeypatch,tmp_path):
    from app import stage_policy as policy
    from sqlalchemy import URL
    ca = tmp_path / 'ca'
    ca.write_bytes(b'offline')
    monkeypatch.setattr(policy,"CA_HASH",stage.hashlib.sha256(ca.read_bytes()).hexdigest())
    target = URL.create("postgresql+psycopg",host=stage.HOST,port=5432,database="postgres",
                        username=stage.ROLE+'.'+stage.REF,
                        query={"sslmode":"verify-full","sslrootcert":str(ca)})
    assert policy.designated(target)
    for change in (dict(host='example.test'),dict(port=6543),dict(database='other'),
                   dict(username=stage.ROLE+'.other'),dict(username='postgres.'+stage.REF),
                   dict(query={"sslmode":"require"})):
        assert not policy.designated(target.set(**change))
    ca.write_bytes(b'wrong')
    assert not policy.designated(target)


def test_temp_cannot_mask_other_block():
    db = MagicMock()
    db.execute.return_value.fetchone.return_value=(True,True,False,False,False,False)
    with pytest.raises(stage.PolicyBlocked,match='PUBLIC database CREATE'):
        stage.preflight(db)


@pytest.mark.parametrize('roles,schema,tables,state',[
    ([],None,[], 'EMPTY'),
    ([stage.MIG],None,[], 'REVIEW'),
    ([stage.ROLE],None,[], 'REVIEW'),
    ([],(True,)*4,[], 'REVIEW'),
    ([stage.MIG,stage.ROLE],None,[], 'REVIEW'),
    ([stage.MIG,stage.ROLE],(False,True,True,True),[], 'REVIEW'),
    ([stage.MIG,stage.ROLE],(True,)*4,[], 'PROVISIONED'),
    ([stage.MIG,stage.ROLE],(True,True,True,False),['alembic_version'], 'REVIEW'),
    ([stage.MIG,stage.ROLE],(True,True,True,False),stage.EXPECTED, 'AUDIT_ONLY'),
])
def test_readonly_inventory(monkeypatch,roles,schema,tables,state):
    db=MagicMock()
    db.execute.return_value.fetchone.side_effect=[('on',),schema,(True,)]
    db.execute.return_value.fetchall.side_effect=[
        [(role,True) for role in roles],[(name,'r',True) for name in tables]]
    monkeypatch.setattr(stage,'role_findings',lambda *args,**kw: [])
    monkeypatch.setattr(stage,'check_schema',lambda db:None)
    if state=='REVIEW':
        with pytest.raises(stage.PolicyBlocked):
            stage.reconcile(db)
    else:
        assert stage.reconcile(db)==state
    commands=[call.args[0].strip() for call in db.execute.call_args_list]
    assert commands[:2]==['SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY',
                          'SHOW transaction_read_only']
    assert all(cmd.startswith('SELECT') and 'FROM migramind_stage.' not in cmd for cmd in commands[2:])


def test_no_write_on_existing_install(monkeypatch):
    audit = MagicMock()
    monkeypatch.setattr(stage,'audit',audit)
    monkeypatch.setattr(stage,'role_engine',lambda *args:'runtime')
    for name in ('initialize','persistence','provision'):
        monkeypatch.setattr(stage,name,lambda *a,**k:pytest.fail('Unexpected write'))
    stage.finish('AUDIT_ONLY',{stage.ROLE:'fiction'},'stub')
    audit.assert_called_once_with('runtime')


def test_resume_empty_schema_does_not_recreate_roles(monkeypatch,tmp_path):
    ca=tmp_path/'ca'
    ca.write_bytes(b'offline')
    monkeypatch.setattr(stage,'CA_HASH',stage.hashlib.sha256(ca.read_bytes()).hexdigest())
    monkeypatch.setattr(stage,'connect',MagicMock())
    monkeypatch.setattr(stage,'hidden',lambda label:'fiction')
    monkeypatch.setattr(stage,'confirm',lambda label:None)
    monkeypatch.setattr(stage,'provision',lambda *args:pytest.fail('Duplicate provisioning'))
    monkeypatch.setattr(stage,'reconcile',MagicMock(return_value='PROVISIONED'))
    monkeypatch.setattr(stage,'finish',MagicMock())
    assert stage.cli('Resume',ca)==0
    assert stage.reconcile.call_count==2
    assert stage.finish.call_args.args[0]=='PROVISIONED'
    stage.reconcile.side_effect=['PROVISIONED','AUDIT_ONLY']
    assert stage.cli('Resume',ca)==1
    assert stage.finish.call_count==1


def test_wrapped_sql_error_reports_phase_only(monkeypatch,capsys):
    def fail(*args):
        stage.phase('migration')
        raise stage.DBAPIError('private-sql',{},stage.psycopg.errors.InsufficientPrivilege('private-secret'))
    monkeypatch.setattr(stage,'main',fail)
    assert stage.cli('Resume','stub')==1
    output=capsys.readouterr().out
    assert '42501' in output and 'Stopped during: migration' in output and 'private-' not in output


def test_readonly_admin_connection_parity(monkeypatch,tmp_path):
    # Test only the shared read-only entry point. Never dispatch a provisioning command.
    connect=MagicMock()
    monkeypatch.setattr(stage.psycopg,'connect',connect)
    monkeypatch.setattr(stage,'reconcile',lambda db:'EMPTY')
    inspect=MagicMock()
    monkeypatch.setattr(stage,'inspect_17273',inspect)
    db=connect.return_value
    db.__enter__.return_value=db
    db.info.host,db.info.port,db.info.server_version=stage.HOST,5432,170012
    db.info.user='postgres.'+stage.REF
    from app import stage_policy
    ca=tmp_path/'ca.pem'
    ca.write_bytes(b'offline pooler CA')
    monkeypatch.setattr(stage_policy,'CA_HASH',stage.hashlib.sha256(ca.read_bytes()).hexdigest())
    db.info.dbname='postgres'
    db.info.get_parameters.return_value={'sslmode':'verify-full','sslrootcert':str(ca)}
    db.pgconn.ssl_in_use=True
    password='  Fict!on@/:%#é' + chr(0x2603) + ' '
    calls=[]
    for source in ('Reconcile','Apply'):
        db.execute.reset_mock()
        db.execute.return_value.fetchone.side_effect=[
            ('postgres','postgres','postgres',['pg_catalog']), (False,)*6]
        stage.inspect_admin(source,password,ca)
        calls.append((connect.call_args,db.execute.call_args_list.copy()))
    assert calls[0]==calls[1]
    inspect.assert_called_once_with(db)
    assert calls[0][0].kwargs == dict(host=stage.HOST,port=5432,dbname='postgres',
        user='postgres.'+stage.REF,password=password,sslmode='verify-full',
        sslrootcert=str(ca),gssencmode='disable',connect_timeout=8,prepare_threshold=None)
    assert calls[0][1][-3].args[0]=='SET TRANSACTION READ ONLY'
    assert calls[0][1][-2].args[0]==stage.PREFLIGHT
    assert calls[0][1][-1].args[0]==BOUNDARY


@pytest.mark.parametrize('value', [' space ', 'unicode-λ', 'colon:@%/+?='])
def test_admin_input_preserved(monkeypatch,capsys,value):
    prompt=MagicMock(return_value=value)
    monkeypatch.setattr(stage,'hidden',prompt)
    assert stage.administrator_password()==value
    assert prompt.call_count==(2 if value!=value.strip() else 1)
    assert value not in capsys.readouterr().out


@pytest.mark.parametrize('value',['edge ', 'bad'+chr(13), 'bad'+chr(0), 'bad'+chr(0xd800)])
def test_admin_input_rejected_before_network(monkeypatch,value):
    monkeypatch.setattr(stage,'hidden',MagicMock(side_effect=[value,'mismatch']))
    with pytest.raises(SystemExit):
        stage.administrator_password()


@pytest.mark.parametrize('detail,category',[
    ('password authentication failed for user','Password authentication'),
    ('authentication failed','Login rejected'),
    ('[Errno 11001] getaddrinfo failed','DNS'),
    ('connection refused','Network'),
    ('connection timeout expired','Connection or login timed out'),
    ('SSL error: certificate verify failed','TLS'),
    ('FATAL: Tenant or user not found','Pooler routing'),
    ('MaxClientsInSessionMode','Pooler routing'),
    ('opaque failure','without a recognised cause')])
def test_driver_startup_errors_without_sqlstate(detail,category):
    error=stage.psycopg.OperationalError(detail+' private-fixture')
    diagnostic=stage.database_diagnostic(error)
    assert category in diagnostic and 'private-fixture' not in diagnostic


@pytest.mark.parametrize('index,reason',list(enumerate([
    'owner is not migrator','migrator lacks USAGE','migrator lacks CREATE',
    'runtime lacks USAGE','runtime has CREATE','PUBLIC has CREATE or USAGE'])))
def test_schema_diagnostics(index,reason):
    db=MagicMock()
    row=[True]*6
    row[index]=False
    db.execute.return_value.fetchone.return_value=tuple(row)
    with pytest.raises(stage.PolicyBlocked) as error:
        stage.check_schema(db)
    assert reason in str(error.value)


def test_public_acl_block_before_password_rendering(capsys):
    db=MagicMock()
    db.execute.return_value.fetchone.return_value=(True,False,False,False,False,False)
    db.execute.return_value.fetchall.return_value=[('external relation SELECT schema_oid=5 object_oid=8',)]
    with pytest.raises(stage.PolicyBlocked):
        stage.provision(db,{})
    assert '[BLOCK] public external relation SELECT' in capsys.readouterr().out
    db.pgconn.encrypt_password.assert_not_called()


def test_all_subject_findings_reported(capsys):
    db=MagicMock()
    db.execute.return_value.fetchall.side_effect=[
        [('INHERIT',),('BYPASSRLS',)],[('role missing',)]]
    with pytest.raises(stage.PolicyBlocked):
        stage.boundary(db,stage.MIG,stage.ROLE)
    result=capsys.readouterr().out
    assert stage.MIG+' INHERIT' in result and stage.MIG+' BYPASSRLS' in result
    assert stage.ROLE+' role missing' in result
