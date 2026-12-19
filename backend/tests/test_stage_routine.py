"""Offline catalog snapshots only. No connection or routine invocation."""
from unittest.mock import MagicMock
import pytest
import stage_routine as target


def snapshot():
    db=MagicMock()
    db.execute.return_value.fetchone.return_value=('on',)
    cur=db.cursor.return_value.__enter__.return_value
    cur.execute.return_value.fetchone.return_value=dict(
        schema_name='public',name='fixture',kind='f',language='plpgsql',result='event_trigger',
        arguments='',returns_set=False,owner_name='postgres',owner_oid=10,superuser=False,
        bypassrls=True,createrole=True,definer=True,schema_usage=True,executable=True,
        default_acl=True,paths=['pg_catalog'],parsed_body=False,
        body="BEGIN EXECUTE 'alter table private_fixture enable row level security'; END;")
    cur.execute.return_value.fetchall.side_effect=[
        [dict(grantor=10,grantee=0,is_grantable=False)],
        [dict(direction='outgoing',deptype='e',catalog='pg_extension',oid=49,subid=0,
              extname='fixture_extension',extversion='1.0')],
        [dict(oid=50,evtevent='ddl_command_end',evtenabled='O',evttags=['CREATE TABLE'])]]
    return db,cur


def test_inspect_metadata_only(capsys):
    db,cur=snapshot()
    target.inspect_17273(db)
    out=capsys.readouterr().out
    assert 'public.fixture()' in out and 'fixture_extension 1.0' in out
    assert 'Event trigger 50' in out and 'PUBLIC EXECUTE True' in out
    assert 'dynamic SQL' in out and 'enable RLS' in out
    assert 'private_fixture' not in out and 'BEGIN EXECUTE' not in out
    assert [call.args[0] for call in db.execute.call_args_list]==[
        'SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY','SHOW transaction_read_only']
    assert [call.args[0] for call in cur.execute.call_args_list]==[
        target.IDENTITY,target.ACL,target.DEPS,target.TRIGGERS]
    for call in cur.execute.call_args_list:
        query=call.args[0]
        assert query.strip().startswith('SELECT') and '17273' in query and 'fixture' not in query
    assert 'n.oid=2200' in target.IDENTITY


def test_missing_oid_stops_inspection(capsys):
    db,cur=snapshot()
    cur.execute.return_value.fetchone.return_value=None
    target.inspect_17273(db)
    assert 'No routine' in capsys.readouterr().out
    cur.execute.assert_called_once_with(target.IDENTITY)


def test_read_only_guard():
    db,cur=snapshot()
    db.execute.return_value.fetchone.return_value=('off',)
    with pytest.raises(SystemExit):
        target.inspect_17273(db)
    cur.execute.assert_not_called()


def test_auto_dependency_is_not_membership(capsys):
    db,cur=snapshot()
    cur.execute.return_value.fetchall.side_effect=[[],[dict(
        direction='outgoing',deptype='x',catalog='pg_extension',oid=88,subid=0,
        extname='not_a_member',extversion='1')],[]]
    target.inspect_17273(db)
    assert 'Extension membership: not established' in capsys.readouterr().out


def test_no_body_or_secret_output():
    for language,parsed in [('c',False),('plpgsql',False),('sql',True)]:
        out=target.indicators(dict(language=language,parsed_body=parsed,body='private_sentinel'))
        assert 'private_sentinel' not in out
    assert target.metadata("name\n[PASS]")== '[redacted]'


@pytest.mark.parametrize('field,value',[
    ('host','other.invalid'),('port',6543),('dbname','different'),
    ('user','postgres.other'),('server_version',160000),
    ('sslmode','require'),('ssl_in_use',False),('sslrootcert','missing')
])
def test_event_scope_requires_verified_session(monkeypatch,tmp_path,field,value):
    from app import stage_policy as policy
    ca=tmp_path/'root'
    ca.write_bytes(b'fixture certificate')
    monkeypatch.setattr(policy,'CA_HASH',target.hashlib.sha256(ca.read_bytes()).hexdigest())
    db=MagicMock()
    db.info.host,db.info.port,db.info.dbname=policy.HOST,5432,'postgres'
    db.info.server_version=170012
    db.pgconn.ssl_in_use=True
    params={'sslrootcert':str(ca),'sslmode':'verify-full'}
    db.info.get_parameters.return_value=params
    for role in ('postgres',policy.ROLE,policy.MIG):
        db.info.user=role+'.'+policy.REF
        assert policy.project_session(db)
    if field in params:
        params[field]=value
    else:
        setattr(db.pgconn if field=='ssl_in_use' else db.info,field,value)
    assert not policy.project_session(db)


def test_fingerprint_ignores_no_source_changes(monkeypatch,capsys):
    db,cur=snapshot()
    row=cur.execute.return_value.fetchone.return_value
    digest=target.hashlib.sha256(row['body'].encode()).hexdigest()
    monkeypatch.setattr(target,'REVIEWED_SHA256',digest)
    target.inspect_17273(db)
    assert 'SHA-256 match: True' in capsys.readouterr().out
    db,cur=snapshot()
    cur.execute.return_value.fetchone.return_value['body']+=' '
    target.inspect_17273(db)
    assert 'SHA-256 match: False' in capsys.readouterr().out


def test_reviewed_pg17_fixture_only(capsys):
    from stage_event_check import BODY
    from app import stage_policy
    assert len(BODY.encode())==1055
    assert target.digest(BODY)==stage_policy.RLS_BODY_SHA256=='325ae266d9b166715ef5230ceaf7ff9d523e483cf5610dfb9779ab3f183f4af9'
    assert target.RLS_BODY_SHA256!=stage_policy.RLS_BODY_SHA256
    for body in (BODY,BODY+' ',BODY.replace('%I.%I','%s.%s'),BODY.replace("'public'","'pg_temp'"),
                 BODY.replace('pg_catalog.pg_class','pg_class'),BODY.replace('cmd.objid','cmd.classid')):
        target.compare_body(dict(body=body,parsed_body=False,language='plpgsql'))
        assert ('Exact reviewed Phase 19I body' in capsys.readouterr().out)==(body==BODY)


def test_comments_not_confused_with_literals():
    body = "BEGIN /*outer /*nested*/ -- keep */ EXECUTE 'a--b /*c*/ ''ok'''; --hidden\r\nEND;"
    tokens,_,comments = target.scan(body)
    assert tokens == ['BEGIN','EXECUTE',"'a--b /*c*/ ''ok'''",';','END',';']
    assert [kind for kind,_ in comments]==['block','line']


@pytest.mark.parametrize('body',["BEGIN /* unclosed","BEGIN 'unterminated","BEGIN $q$sql$q$",
                                  "BEGIN #directive", "BEGIN 'a\\b'"])
def test_unsupported_lexing_never_verified(body,capsys):
    target.compare_body(dict(body=body,parsed_body=False,language='plpgsql'))
    result=capsys.readouterr().out
    assert 'No equivalence' in result and '[19I end]' in result


def test_full_token_comparison(monkeypatch,capsys):
    gaps=target.reference_gaps()
    # Assemble a synthetic 130-token stream with the same inter-token gap layout.
    tokens=[';']*127+["'private-sentinel'","END",";"]
    reference=''.join(g+t for g,t in zip(gaps,tokens))+gaps[-1]
    monkeypatch.setattr(target,'RLS_BODY_SHA256',target.digest(reference))
    monkeypatch.setattr(target,'SECTIONS',[('fixture',130,target.token_hash(tokens))])
    def report(body):
        target.compare_body(dict(body=body,definition='private-definition',parsed_body=False,language='plpgsql'))
        out=capsys.readouterr().out
        assert 'private-sentinel' not in out and 'private-definition' not in out
        assert target.RLS_BODY_SHA256==target.digest(reference)
        return out
    assert 'Exact reference body' in report(reference)
    assert 'formatting.' in report(reference.replace('\n','\r\n'))
    assert 'comments and/or formatting' in report('/* comment */'+reference)
    assert '[DIFF]' in report(reference.replace('private-sentinel','private- sentinel'))
    assert '[DIFF]' in report(reference+' EXECUTE cmd;')
    assert '[DIFF]' in report(reference+' RAISE;')
    assert '[DIFF]' in report(reference.replace('END','RETURN'))

def test_changed_sql_is_bounded_and_redacted(capsys):
    body = """DECLARE private_var text; -- private_comment
BEGIN private_var := format('%I.%I', cmd.schema_name, cmd.object_identity);
EXECUTE format('ALTER TABLE IF EXISTS %s ENABLE ROW LEVEL SECURITY', private_var);
EXCEPTION WHEN OTHERS THEN RAISE LOG 'private_message', SQLERRM; RAISE;
EXECUTE 'alter table %s enable row level security; SELECT private_secret';
END;"""
    row=dict(body=body,definition='private_definition',name='rls_auto_enable',
             schema_name='public',parsed_body=False,language='plpgsql')
    target.compare_body(row)
    out=capsys.readouterr().out
    assert 'private_' not in out and '[redacted literal]' in out
    assert '[SQL L2] BEGIN [name1] : = format' in out
    assert "format ( '%I.%I' , cmd . schema_name , cmd . object_identity )" in out
    assert "'ALTER TABLE IF EXISTS %s ENABLE ROW LEVEL SECURITY' , [name1]" in out
    assert 'WHEN OTHERS THEN RAISE LOG [redacted literal] , SQLERRM ; RAISE ;' in out
    assert 'Keep blocked' in out
    target.compare_body(dict(row,definition=None))
    assert '[SQL L' not in capsys.readouterr().out
