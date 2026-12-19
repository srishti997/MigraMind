import os, sys, subprocess, secrets, socket, tempfile, pathlib, traceback
from pathlib import Path
for k in list(os.environ):
    if k.startswith(('PG','DATABASE_','DEMO_')): del os.environ[k]
os.environ.update(APP_ENV='development', DATA_MODE='local', PYTHON_DOTENV_DISABLED='1', SESSION_IDLE_TIMEOUT_ENABLED='false', ALLOWED_HOSTS='testserver', CORS_ORIGINS='http://localhost:5173')
import psycopg
from psycopg import sql
from app.stage_migrate import initialize
from app import stage_migrate
from app.stage_policy import MIG, ROLE, scoped, safe_role, role_findings
from supabase_stage import provision, audit, persistence, reconcile, PolicyBlocked, preflight
import supabase_stage
from unittest.mock import patch
from contextlib import ExitStack
from stage_event_check import install, temporary_ddl
from app.personal_stage import application, guard_pool
from app.stage_backup import seal, unseal, EXCLUDE
from sqlalchemy import create_engine, event
from sqlalchemy.pool import NullPool
from cryptography.exceptions import InvalidTag
from fastapi.testclient import TestClient
tools=Path(r'C:\Program Files\PostgreSQL\17\bin')
def run(name,*args,stdin=None):
    result=subprocess.run([str(tools/(name+'.exe')),*args],input=stdin,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=55,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        print(name, result.returncode)
        print('command failed')
        raise RuntimeError('pg command')
def certificate(data):
    from cryptography import x509
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import hashes, serialization as enc
    import datetime as dt, ipaddress
    key = rsa.generate_private_key(public_exponent=65537,key_size=3072)
    identity = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,"localhost")])
    t = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(identity).issuer_name(identity)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(t-dt.timedelta(minutes=5)).not_valid_after(t+dt.timedelta(hours=1))
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),False)
            .sign(key,hashes.SHA256()))
    (data/'server.crt').write_bytes(cert.public_bytes(enc.Encoding.PEM))
    (data/'server.key').write_bytes(key.private_bytes(enc.Encoding.PEM,enc.PrivateFormat.PKCS8,enc.NoEncryption()))

if not __debug__:
    raise SystemExit("Run with assertions enabled")

with tempfile.TemporaryDirectory(prefix='migramind-fiction-only-') as tmp, ExitStack() as stack:
    root=Path(tmp); data=root/'pg'
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    secret=secrets.token_hex(32)
    pw=secrets.token_hex(32)
    name='postgres'
    opts=['-D',str(data),'-w','-t','35']
    def start():
        run('pg_ctl',*opts,'-l',str(root/'log'),'-o',f'-h 127.0.0.1 -p {port} -c ssl=on -c shared_buffers=16MB -c max_connections=15','start')
    def stop():run('pg_ctl',*opts,'-m','fast','stop')
    def connect(database):
        return psycopg.connect(host='127.0.0.1',port=port,user='fixture_owner',password=secret,dbname=database,connect_timeout=4,autocommit=True)
    def url(user,password):return f'postgresql+psycopg://{user}:{password}@127.0.0.1:{port}/{name}?sslmode=verify-full&sslrootcert={root.as_posix()}/server.crt'
    try:
        with tempfile.NamedTemporaryFile(dir=root,delete_on_close=False) as seed:
            seed.write((secret+'\n').encode());seed.close()
            run('initdb','-D',str(data),'-U','fixture_owner','-A','scram-sha-256','--pwfile='+seed.name,'--no-locale','-E','UTF8')
        certificate(data)
        (root/'server.crt').write_bytes((data/'server.crt').read_bytes())
        start()
        with connect('postgres') as conn:
            assert Path(conn.execute('show data_directory').fetchone()[0]).resolve()==data.resolve()
            admin=secrets.token_hex(32)
            conn.execute(sql.SQL('CREATE ROLE postgres LOGIN CREATEROLE PASSWORD {}').format(sql.Literal(admin)))
            conn.execute('ALTER DATABASE postgres OWNER TO postgres')
        with psycopg.connect(host='127.0.0.1',port=port,user='postgres',password=admin,dbname=name,
                             sslmode='verify-full',sslrootcert=str(root/'server.crt')) as db:
            # Local-only fault injection after creation, before either role can commit.
            with patch.object(supabase_stage,'DDL',supabase_stage.DDL+
                              'ALTER ROLE mm_stage_migrator INHERIT;'):
                try:
                    provision(db,{MIG:secret,ROLE:pw})
                except PolicyBlocked:
                    assert db.info.transaction_status==psycopg.pq.TransactionStatus.IDLE
                else:
                    raise AssertionError('Precommit violation was accepted')
            with connect(name) as observer:
                assert reconcile(observer)=='EMPTY'
            print('Independent connection confirmed role and schema rollback',flush=True)
            with db.transaction(force_rollback=True):
                assert role_findings(db,MIG,True)==['role missing']
                db.execute('CREATE TABLE public.fixture_acl(id int)')
                db.execute('GRANT SELECT(id) ON public.fixture_acl TO PUBLIC')
                db.execute('CREATE SEQUENCE public.fixture_sequence')
                db.execute('GRANT USAGE ON SEQUENCE public.fixture_sequence TO PUBLIC')
                db.execute("""CREATE FUNCTION public.fixture_acl_fn() RETURNS int LANGUAGE sql
                              SECURITY DEFINER AS 'SELECT 1'""")
                issues=role_findings(db,'public',True)
                for prefix in ('external relation SELECT','external sequence USAGE','SECURITY DEFINER EXECUTE'):
                    assert any(issue.startswith(prefix) for issue in issues)
                try:
                    preflight(db)
                except PolicyBlocked:
                    pass
                else:
                    raise AssertionError('PUBLIC ACL not detected before DDL')
                db.execute('CREATE ROLE mm_stage_migrator LOGIN NOINHERIT')
                assert role_findings(db,MIG,True)==issues
            provision(db,{MIG:secret,ROLE:pw})
            with db.transaction():
                assert db.execute("""SELECT EXISTS (SELECT FROM pg_auth_members
                    WHERE roleid='mm_stage_migrator'::regrole AND member='postgres'::regrole
                      AND admin_option AND NOT inherit_option AND NOT set_option)""").fetchone()[0]
                assert not role_findings(db,MIG,True)
            print('PG17 creator membership and PUBLIC projection passed',flush=True)
        with connect(name) as conn:
            with conn.transaction(force_rollback=True):
                conn.execute('ALTER ROLE mm_stage_migrator NOLOGIN CREATEDB CREATEROLE REPLICATION BYPASSRLS')
                assert set(role_findings(conn,MIG,True))=={
                    'LOGIN missing','CREATEDB','CREATEROLE','REPLICATION','BYPASSRLS'}
            with conn.transaction(force_rollback=True):
                conn.execute('CREATE ROLE fixture_parent NOLOGIN')
                conn.execute('GRANT fixture_parent TO mm_stage_migrator WITH INHERIT FALSE, SET FALSE')
                assert any(x.startswith('membership in role oid=') for x in role_findings(conn,MIG,True))
            with conn.transaction(force_rollback=True):
                conn.execute('CREATE TEMP TABLE fixture_temp(id int)')
                findings=role_findings(conn,MIG,True)
                assert 'session already has a temporary namespace' in findings
                assert not any(x.startswith('schema CREATE') for x in findings)
            # Exercise each additional ACL inside an explicitly rolled-back local transaction.
            for statement in (
                'GRANT TEMP ON DATABASE postgres TO mm_stage_runtime',
                'GRANT CREATE ON DATABASE postgres TO mm_stage_runtime',
                'GRANT CREATE ON SCHEMA public TO mm_stage_runtime',
                """CREATE FUNCTION public.fixture_only() RETURNS int LANGUAGE sql
                   SECURITY DEFINER AS 'SELECT 1'""",
                'CREATE TABLE public.fixture_private(id int); GRANT SELECT ON public.fixture_private TO mm_stage_runtime',
            ):
                with conn.transaction(force_rollback=True):
                    conn.execute(statement)
                    assert not safe_role(conn,ROLE,True)
            assert safe_role(conn,ROLE,True)
        print('Direct TEMP, CREATE, security definer and unrelated access rejection passed',flush=True)
        print('Local provisioning with PUBLIC TEMP passed',flush=True)
        with connect(name) as conn:
            install(conn,data,stack)
        mg=create_engine(url(MIG,secret),hide_parameters=True)
        @event.listens_for(mg,'before_cursor_execute')
        def inspect_ddl(conn,cursor,statement,parameters,context,many):
            ddl=statement.strip().upper()
            if ddl.startswith(('CREATE TABLE ','ALTER TABLE ')):
                assert ddl.split()[2].startswith('MIGRAMIND_STAGE.')
            if ddl.startswith('CREATE INDEX '):
                assert ' ON MIGRAMIND_STAGE.' in ddl
            if ' REFERENCES ' in ddl:
                assert all(ref.startswith('MIGRAMIND_STAGE.') for ref in ddl.split(' REFERENCES ')[1:])
        with mg.begin() as c:
            c.exec_driver_sql('CREATE TEMP TABLE alembic_version (version_num text)')
        try:
            initialize(mg,allow_public_temp=True)
        except RuntimeError:
            pass
        else:
            raise AssertionError('Dirty migration session accepted')
        mg.dispose()
        with patch.object(stage_migrate,'SETUP',stage_migrate.SETUP+
                          'ALTER TABLE migramind_stage.users ENABLE ROW LEVEL SECURITY;'):
            try:
                initialize(mg,allow_public_temp=True)
            except RuntimeError:
                with mg.connect() as c:
                    assert c.exec_driver_sql("SELECT to_regclass('migramind_stage.users')").scalar_one() is None
            else:
                raise AssertionError('Unexpected RLS accepted')
        print('Unexpected staging RLS rollback passed',flush=True)
        initialize(mg,allow_public_temp=True)
        with mg.connect() as c:
            assert c.exec_driver_sql("""SELECT count(*),bool_or(relrowsecurity) FROM pg_class
                WHERE relnamespace='migramind_stage'::regnamespace AND relkind='r'""").one()==(18,False)
        engine=scoped(create_engine(url(ROLE,pw),hide_parameters=True,pool_size=1,max_overflow=0))
        temporary_ddl(engine)
        audit(engine)
        persistence(scoped(create_engine(url(ROLE,pw),hide_parameters=True,poolclass=NullPool)))
        def poison():
            with engine.begin() as c:
                plant(c)
        def plant(c):
            db=c.connection.driver_connection
            assert not safe_role(db,ROLE)
            assert safe_role(db,ROLE,True)
            for table in ('users','login_sessions','episodes','wellness','early_symptoms','stage_codes',
                          'stage_limits','stage_identity','alembic_version'):
                c.exec_driver_sql('CREATE TEMP TABLE '+table+' (trap integer)')
            c.exec_driver_sql('SET search_path = pg_temp, public')
        poison()
        try:
            audit(engine)
        except RuntimeError:
            pass
        else:
            raise AssertionError('Dirty runtime session accepted')
        engine.dispose()
        checked=create_engine(url(ROLE,pw),pool_size=1,max_overflow=0,hide_parameters=True)
        guard_pool(checked,checked.url,True)
        for attack in ('SET search_path=pg_temp,public','CREATE TEMP TABLE users (trap int)'):
            with checked.begin() as c:
                c.exec_driver_sql(attack)
            try:
                with checked.connect():
                    raise AssertionError('Reused dirty pooled session')
            except RuntimeError:
                pass
            with checked.connect() as c:
                assert c.exec_driver_sql('SELECT pg_my_temp_schema()').scalar_one()==0
        checked.dispose()
        print('Pooled connection path and temporary namespace rejection passed',flush=True)
        print('Migration and runtime shadow rejection, audit and persistence passed',flush=True)
        key=secrets.token_hex(32)
        inbox={}
        def deliver(email,purpose,code):
            inbox[email,purpose]=code
        origin="https://stage.example.test"
        app=application(engine,origin,key,deliver,allow_public_temp=True)
        # Stress the ORM and authentication SQL even after startup verification.
        poison()
        print("Verified PostgreSQL TLS, migrations and roles",flush=True)
        def client(service=app):
            c=TestClient(service,base_url=origin,client=('127.0.0.1',1234),
                         headers={'Origin':origin,'X-Stage-Key':key,'X-Stage-Client':'127.0.0.1',
                                  'Content-Type':'application/json'})
            r=c.get('/api/auth/session')
            assert r.status_code==200 and 'Secure' in r.headers['set-cookie']
            c.headers['X-CSRF-Token']=r.json()['csrf_token']
            return c
        def challenge(c,email,password,purpose='verify',expire=False):
            payload=dict(email=email,purpose=purpose)
            assert c.post('/api/auth/request',json=payload).status_code==202
            data=dict(**payload,password=password,code=inbox[email,purpose])
            if expire:
                with mg.begin() as conn:
                    conn.exec_driver_sql('UPDATE migramind_stage.stage_codes SET expires=now()')
            assert c.post('/api/auth/confirm',json=data).status_code==(400 if expire else 204)
            assert c.post('/api/auth/confirm',json=data).status_code==400
        def login(c,email,password):
            r=c.post('/api/auth/login',json=dict(email=email,password=password))
            assert r.status_code==200
            state=r.json()
            assert state['user']['display_name']=='Tester '+email[7:9] and state['idle_expires_at']
            c.headers['X-CSRF-Token']=state['csrf_token']
            return state['user']['id']
        a,b=client(),client()
        one,two='tester-01@example.test','tester-02@example.test'
        pa,pb=secrets.token_urlsafe(24),secrets.token_urlsafe(24)
        challenge(a,one,pa,expire=True)
        challenge(a,one,pa)
        challenge(b,two,pb)
        uid=login(a,one,pa)
        login(b,two,pb)
        path='/api/records'
        assert a.get(path).json()==[]
        assert a.get(path,headers={'X-Stage-Key':'bad'}).status_code==403
        assert a.get('/api/contacts').status_code==403
        assert a.post(path,json={},headers={'Origin':'https://other.test'}).status_code==403
        assert a.post(path,content=b'a'*2049).status_code==413
        for kind in ('episode','wellness','early'):
            preset=dict(kind=kind,variant='A')
            assert a.post(path,json=preset,headers={'X-CSRF-Token':'bad'}).status_code==403
            assert a.post(path,json=dict(**preset,notes='fiction')).status_code==422
            res=a.post(path,json=preset)
            assert res.status_code==201
            row=path+'/'+kind+'/'+str(res.json()['id'])
            assert b.get(path).json()==[] and b.delete(row).status_code==404
            assert b.put(row,json=preset).status_code==404
            preset['variant']='B'
            assert a.put(row,json=preset).status_code==204
            assert a.get(path).json()[0]['variant']=='B'
            assert a.delete(row).status_code==204
        assert a.post(path,json=preset).status_code==201
        reset=client()
        new=secrets.token_urlsafe(24)
        challenge(reset,one,new,'reset')
        assert a.get(path).status_code==401
        assert reset.post('/api/auth/login',json=dict(email=one,password=pa)).status_code==401
        login(reset,one,new)
        assert len(reset.get(path).json())==1
        assert b.post('/api/auth/logout',json={}).status_code==204
        assert b.get(path).status_code==401
        b=client()
        login(b,two,pb)
        with mg.begin() as conn:
            conn.exec_driver_sql('UPDATE migramind_stage.login_sessions SET last_activity_at_ms=1 WHERE user_id<>%s',(uid,))
        assert b.get(path).status_code==401
        print('Two-account CSRF, CRUD, isolation, expiry, recovery, replay, logout passed',flush=True)
        def archive(tool,database,*args,content=None):
            r=subprocess.run([str(tools/(tool+'.exe')),'-h','127.0.0.1','-p',str(port),'-U',
                              'fixture_owner','-w','-d',database,*args],input=content,capture_output=True,
                              timeout=30,env=dict(os.environ,PGPASSWORD=secret,PGSSLMODE='verify-full',
                                                  PGSSLROOTCERT=str(root/'server.crt')))
            assert r.returncode==0
            return r.stdout
        backup_key=secrets.token_bytes(32)
        encrypted=seal(archive('pg_dump',name,'-Fc','--no-acl','--no-owner','-n','migramind_stage',
                               *('--exclude-table-data=migramind_stage.'+t for t in EXCLUDE)),backup_key)
        try:
            unseal(encrypted[:-1]+bytes([encrypted[-1]^1]),backup_key)
            raise AssertionError()
        except InvalidTag:
            pass
        assert reset.request('DELETE','/api/account',json=dict(password=new,confirmation='DELETE')).status_code==204
        assert reset.get(path).status_code==401
        restored='restore_'+name
        with connect('postgres') as conn:
            conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(restored)))
        archive('pg_restore',restored,'--no-acl','--no-owner','--single-transaction',content=unseal(encrypted,backup_key))
        with connect(restored) as conn:
            conn.execute('SET search_path=pg_catalog,migramind_stage,pg_temp')
            for table in EXCLUDE:
                assert not conn.execute('SELECT count(*) FROM migramind_stage.'+table).fetchone()[0]
            assert conn.execute('SELECT count(*) FROM migramind_stage.early_symptoms').fetchone()[0]==1
            with conn.transaction():
                conn.execute('DELETE FROM migramind_stage.early_symptoms WHERE owner_id=%s',(uid,))
                conn.execute('DELETE FROM migramind_stage.users WHERE id=%s',(uid,))
            assert conn.execute('SELECT email FROM migramind_stage.users').fetchall()==[(two,)]
        print('Deletion, tamper rejection, encrypted restore and deletion replay passed',flush=True)
        with engine.begin() as c:
            assert c.exec_driver_sql("SHOW search_path").scalar_one()=='pg_catalog, migramind_stage, pg_temp'
            assert c.exec_driver_sql('SELECT count(*) FROM pg_temp.users').scalar_one()==0
        engine.dispose()
        print('Authentication and CRUD with nine temporary shadows passed',flush=True)
        x,y=client(),client(application(engine,origin,key,deliver,allow_public_temp=True))
        for i in range(16):
            assert (x if i%2 else y).post('/api/auth/request',json=dict(
                email='tester-99@example.test',purpose='reset')).status_code==(429 if i==15 else 202)
        print('Shared PostgreSQL quota passed',flush=True)
        import threading, time, uvicorn
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            address='https://127.0.0.1:'+str(sock.getsockname()[1])
            service=application(engine,address,key,deliver,allow_public_temp=True)
            server=uvicorn.Server(uvicorn.Config(service,proxy_headers=False,access_log=False,
                log_level='critical',ssl_keyfile=str(data/'server.key'),ssl_certfile=str(data/'server.crt')))
            thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
            thread.start()
            for _ in range(100):
                if server.started:break
                time.sleep(.05)
            assert server.started
            with subprocess.Popen(['node','../frontend/personal-stage/check.mjs',address],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,
                                  stderr=subprocess.DEVNULL) as child:
                timer=threading.Timer(90,child.kill)
                timer.start()
                try:
                    print(key,file=child.stdin,flush=True)
                    for line in child.stdout:
                        if line.startswith('Failed at '):
                            print(line.strip())
                            break
                        _,number,purpose=line.split()
                        assert number in ('11','12')
                        print(inbox['tester-'+number+'@example.test',purpose],file=child.stdin,flush=True)
                    assert child.wait(timeout=5)==0
                finally:
                    timer.cancel()
                    if child.poll() is None:child.kill()
                    server.should_exit=True
                    thread.join(timeout=5)
        print('Chrome HTTPS integration passed')
        engine.dispose()
        mg.dispose()
    except Exception as exc:
        print('failure',type(exc).__name__,getattr(getattr(exc,'orig',None),'sqlstate',None))
        print([(Path(t.filename).name,t.lineno,t.name) for t in traceback.extract_tb(exc.__traceback__) if 'stage' in t.filename or 'versions' in t.filename])
        sys.exit(1)
    finally:
        if (data/'postmaster.pid').exists():stop()
