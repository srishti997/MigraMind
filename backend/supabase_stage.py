"""One project only. Plan is offline. No dotenv, application startup or generic SQL runner."""
import getpass
import hashlib
import logging
import os
from pathlib import Path
import secrets
import sys
import warnings

import psycopg
from psycopg import sql
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from app.stage_migrate import initialize, SETUP
from app.personal_stage import verify, SCHEMA, ROLE
from app.models import Base, User, Episode
from app.auth import now, hasher

from app.stage_policy import REF, HOST, CA_HASH, MIG, PATH, scoped, role_findings
from stage_routine import inspect_17273

DDL = """
SET LOCAL createrole_self_grant = 'set';
CREATE ROLE mm_stage_migrator LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 2 PASSWORD {migrator_scram};
SET LOCAL createrole_self_grant = '';
CREATE ROLE mm_stage_runtime LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 6 PASSWORD {runtime_scram};
GRANT CONNECT ON DATABASE postgres TO mm_stage_migrator, mm_stage_runtime;
CREATE SCHEMA migramind_stage AUTHORIZATION mm_stage_migrator;
SET LOCAL ROLE mm_stage_migrator;
REVOKE ALL ON SCHEMA migramind_stage FROM PUBLIC;
GRANT USAGE ON SCHEMA migramind_stage TO mm_stage_runtime;
RESET ROLE;
REVOKE mm_stage_migrator FROM postgres GRANTED BY postgres;
ALTER ROLE mm_stage_migrator SET search_path = pg_catalog, migramind_stage, pg_temp;
ALTER ROLE mm_stage_runtime SET search_path = pg_catalog, migramind_stage, pg_temp;
"""
PREFLIGHT = """
SELECT has_database_privilege('public',current_database(),'TEMP'),
       has_database_privilege('public',current_database(),'CREATE'),
       EXISTS (SELECT FROM pg_namespace WHERE oid<>pg_my_temp_schema()
               AND has_schema_privilege('public',oid,'CREATE')),
       EXISTS (SELECT FROM pg_roles WHERE rolname IN ('mm_stage_runtime','mm_stage_migrator')),
       EXISTS (SELECT FROM pg_namespace WHERE nspname='migramind_stage'),
       NOT (rolcreaterole AND has_database_privilege(current_database(),'CREATE')
            AND has_database_privilege(current_database(),'CONNECT WITH GRANT OPTION'))
FROM pg_roles WHERE rolname=current_user
"""
BLOCKS = ('PUBLIC TEMP','PUBLIC database CREATE','PUBLIC schema CREATE',
          'existing role','existing schema','insufficient administrator privileges')

# A privilege count is not evidence that services depend on TEMP.
TEMP_REVIEW = """
SELECT count(*) FILTER (WHERE rolcanlogin), count(*) FILTER (WHERE NOT rolcanlogin)
FROM pg_roles
WHERE NOT rolsuper AND has_database_privilege(oid,current_database(),'TEMP')
"""

class PolicyBlocked(SystemExit):
    """A completed check with findings, distinct from a failed connection."""


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def hidden(label):
    require(sys.stdin.isatty() and sys.stderr.isatty(), 'Interactive terminal required.')
    warnings.simplefilter('error', getpass.GetPassWarning)
    value = getpass.getpass(label + ' (hidden): ')
    require(value, 'Empty password refused.')
    return value


def administrator_password():
    phase('administrator password entry')
    label = 'postgres.' + REF
    password = hidden(label)
    # Preserve literal spaces and Unicode. Reject control keys and incomplete
    # Windows console surrogate sequences before they reach libpq.
    require(not any(ord(c)<32 or ord(c)==127 for c in password),
            'Control character in hidden input. Re-enter in a local terminal.')
    try:
        password.encode('utf-8')
    except UnicodeEncodeError:
        raise SystemExit('Invalid console encoding. Re-enter in a Unicode terminal.') from None
    if password != password.strip():
        require(hidden('Confirm exact password including edge whitespace')==password,
                'Whitespace confirmation mismatch. No login attempted.')
    return password


def connect(role, password, ca):
    require(role in ('postgres', MIG, ROLE), 'Unexpected role.')
    user = role + '.' + REF
    db = psycopg.connect(host=HOST, port=5432, dbname='postgres', user=user,
                         password=password, sslmode='verify-full', sslrootcert=str(ca),
                         gssencmode='disable', connect_timeout=8, prepare_threshold=None)
    try:
        require(db.pgconn.ssl_in_use and db.info.host == HOST and db.info.user == user
                and db.info.port == 5432 and db.info.server_version // 10000 == 17,
                'Unexpected endpoint, TLS or server major version.')
        if role == 'postgres':
            phase('administrator session initialization after verified TLS login')
            db.execute("SET search_path = pg_catalog, pg_temp")
        db.execute("SET statement_timeout='20s'")
        db.execute("SET lock_timeout='4s'")
        db.execute("SET idle_in_transaction_session_timeout='30s'")
        if role == 'postgres':
            phase('administrator database and SQL identity verification')
        identity = db.execute('SELECT current_database(), current_user, session_user, current_schemas(false)').fetchone()
        require(identity[:3] == ('postgres',role,role), 'SQL identity mismatch.')
        if role != 'postgres':
            require(db.execute("SHOW search_path").fetchone() == (PATH,) and
                    identity[3][:2] == ['pg_catalog',SCHEMA], 'Unexpected pooler search path.')
            boundary(db, role)
        db.commit()
        return db
    except BaseException:
        db.close()
        raise


def boundary(db, *roles):
    blocked = False
    for role in roles:
        for finding in role_findings(db, role, allow_public_temp=True):
            print('[BLOCK]', role, finding)
            blocked = True
    if blocked:
        raise PolicyBlocked('ACL checks failed. Stop for review.')


def check_schema(db):
    result = db.execute("""
        SELECT pg_get_userbyid(nspowner)='mm_stage_migrator',
               has_schema_privilege('mm_stage_migrator',oid,'USAGE'),
               has_schema_privilege('mm_stage_migrator',oid,'CREATE'),
               has_schema_privilege('mm_stage_runtime',oid,'USAGE'),
               NOT has_schema_privilege('mm_stage_runtime',oid,'CREATE'),
               NOT has_schema_privilege('public',oid,'CREATE,USAGE')
        FROM pg_catalog.pg_namespace WHERE nspname='migramind_stage'
    """).fetchone()
    labels = ('owner is not migrator','migrator lacks USAGE','migrator lacks CREATE',
              'runtime lacks USAGE','runtime has CREATE','PUBLIC has CREATE or USAGE')
    require(result and len(result)==len(labels),'Staging schema missing or unknown.')
    failed = [label for label,ok in zip(labels,result) if ok is not True]
    if failed:
        raise PolicyBlocked('Staging schema: '+', '.join(failed))


def preflight(db, review=False):
    flags = db.execute(PREFLIGHT).fetchone()
    require(flags and len(flags) == len(BLOCKS), 'Unknown administrator state.')
    blocked = [name for name,flag in zip(BLOCKS,flags) if name != 'PUBLIC TEMP' and flag is not False]
    require(isinstance(flags[0],bool), 'Unknown TEMP state.')
    if review:
        for name,flag in zip(BLOCKS[1:],flags[1:]):
            print('[PASS] No ' + name if flag is False else '[BLOCK] ' + name)
        if flags[0]:
            print('[EXCEPTION] PUBLIC TEMP permitted only for this fictional project.')
            login,other = db.execute(TEMP_REVIEW).fetchone()
            print(f'Non-superusers with TEMP: {login} login, {other} non-login. Actual use unknown.')
    if blocked:
        raise PolicyBlocked('Blocked before DDL: ' + ', '.join(blocked))
    # Predict the ambient ACL of a new login without creating a probe role.
    boundary(db,'public')
    if review:
        print('[PASS] PUBLIC external object and routine checks')


def provision(db, passwords):
    def verifier(role):
        raw = db.pgconn.encrypt_password(passwords[role].encode(),role.encode(),b'scram-sha-256')
        require(raw.startswith(b'SCRAM-SHA-256$'), 'SCRAM verification failed.')
        return sql.Literal(raw.decode('ascii'))
    with db.transaction():
        preflight(db)
        phase('transactional role and schema creation')
        db.execute(sql.SQL(DDL).format(migrator_scram=verifier(MIG),runtime_scram=verifier(ROLE)))
        phase('pre-commit privilege and ownership audit')
        boundary(db,MIG,ROLE)
        check_schema(db)


def audit(engine):
    with engine.connect() as c:
        c.exec_driver_sql('SET TRANSACTION READ ONLY')
        verify(c, allow_public_temp=True)
        expected = EXPECTED
        rows = c.exec_driver_sql("""
            SELECT relname, ARRAY(SELECT p FROM unnest(ARRAY['SELECT','INSERT','UPDATE','DELETE',
              'TRUNCATE','TRIGGER','REFERENCES','MAINTAIN']) p WHERE has_table_privilege(c.oid,p))
            FROM pg_class c WHERE relnamespace='migramind_stage'::regnamespace AND relkind='r'
        """).all()
        require({name for name,_ in rows} == expected, 'Table inventory mismatch.')
        for name,grants in rows:
            want = ['SELECT','DELETE']
            if name in ('users','login_sessions','episodes','wellness','early_symptoms','stage_codes'):
                want = ['SELECT','INSERT','UPDATE','DELETE']
            elif name == 'stage_limits':
                want = ['SELECT','INSERT','UPDATE']
            elif name in ('stage_identity','alembic_version'):
                want = ['SELECT']
            elif name == 'demo_deployments':
                want = []
            require(grants == want, 'Unexpected runtime ACL on '+name)
        require(c.exec_driver_sql("""
            SELECT count(*)=5 AND bool_and(has_sequence_privilege(oid,'USAGE'))
            FROM pg_class WHERE relnamespace='migramind_stage'::regnamespace AND relkind='S'
              AND relname IN ('users_id_seq','login_sessions_id_seq','episodes_id_seq',
                              'wellness_id_seq','early_symptoms_id_seq')
        """).scalar_one(), 'Missing sequence access.')


def persistence(engine):
    # One account and one episode. No real credentials, mail or application sessions.
    address = 'tester-98@example.test'
    encoded = hasher.hash(secrets.token_urlsafe(32))
    with Session(engine) as s, s.begin():
        require(s.query(User.id).first() is None, 'Expected an empty installation.')
        user = User(email=address, display_name='Tester 98', password_hash=encoded, created_at=now().isoformat())
        s.add(user)
        s.flush()
        uid = user.id
        row = Episode(owner_id=uid,date=now().date().isoformat(),severity=3,trigger='Unknown',notes='Fictional A')
        s.add(row)
        s.flush()
        eid = row.id
    print('Fixture committed. Cleanup pending for tester-98.')
    try:
        with Session(engine) as s:
            require(s.query(Episode.id).join(User,User.id==Episode.owner_id).filter(
                User.id==uid,User.email==address,Episode.id==eid,Episode.notes=='Fictional A').scalar()==eid,
                'Reconnect read failed.')
    finally:
        with Session(engine) as s, s.begin():
            require(s.query(Episode).filter_by(id=eid,owner_id=uid,notes='Fictional A').delete()==1
                    and s.query(User).filter_by(id=uid,email=address,password_hash=encoded).delete()==1,
                    'Cleanup mismatch. Stop for review.')
    with Session(engine) as s:
        require(s.get(User,uid) is None and s.get(Episode,eid) is None, 'Cleanup verification failed.')


EXPECTED = set(Base.metadata.tables) | {'stage_identity','stage_codes','stage_limits','alembic_version'}
PHASE = 'startup'


def phase(label):
    global PHASE
    PHASE = label
    print('[phase]', label, flush=True)


def reconcile(db):
    """Catalog metadata only. No queries against potential user tables or views."""
    with db.transaction():
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        require(db.execute("SHOW transaction_read_only").fetchone()==('on',), 'Read-only guard failed.')
        roles = dict(db.execute("""
            SELECT rolname, rolconnlimit=CASE rolname WHEN 'mm_stage_runtime' THEN 6 ELSE 2 END
                AND has_database_privilege(oid,current_database(),'CONNECT')
                AND rolconfig=ARRAY['search_path=pg_catalog, migramind_stage, pg_temp']::text[]
            FROM pg_catalog.pg_roles WHERE rolname IN ('mm_stage_migrator','mm_stage_runtime')
        """).fetchall())
        schema = db.execute("""
            SELECT pg_get_userbyid(n.nspowner)='mm_stage_migrator',
                   NOT EXISTS (
                       SELECT FROM aclexplode(coalesce(n.nspacl,acldefault('n',n.nspowner))) a
                       WHERE a.grantee<>n.nspowner AND
                           (pg_get_userbyid(a.grantee)<>'mm_stage_runtime'
                            OR a.privilege_type<>'USAGE' OR a.is_grantable)),
                   NOT EXISTS (SELECT FROM pg_catalog.pg_proc WHERE pronamespace=n.oid),
                   NOT EXISTS (SELECT FROM pg_catalog.pg_type WHERE typnamespace=n.oid)
            FROM pg_catalog.pg_namespace n WHERE nspname='migramind_stage'
        """).fetchone()
        objects = db.execute("""
            SELECT c.relname,c.relkind,pg_get_userbyid(c.relowner)='mm_stage_migrator'
            FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON c.relnamespace=n.oid
            WHERE n.nspname='migramind_stage'
        """).fetchall()
        tables = {name for name,kind,_ in objects if kind=='r'}
        app = set(Base.metadata.tables)
        print('Restricted roles:', ', '.join(role+'='+('present' if role in roles else 'absent')
                                           for role in (MIG,ROLE)))
        print('Schema:', 'present' if schema else 'absent',
              '| Alembic history table:', 'present' if 'alembic_version' in tables else 'absent')
        print('Application tables:',len(app & tables),'of',len(app),
              '| Staging tables:',len((EXPECTED-app-{'alembic_version'}) & tables),'of 3')
        if tables & app:
            print('Present application tables:',', '.join(sorted(tables & app)))
        if roles:
            boundary(db,*sorted(roles))
        if set(roles)=={ROLE,MIG} and schema:
            check_schema(db)
        state = 'REVIEW'
        if not roles and not schema and not objects:
            state = 'EMPTY'
        elif set(roles)=={ROLE,MIG} and schema and all(schema[:3]) and all(roles.values()):
            if not objects and schema[3]:
                state = 'PROVISIONED'
            elif (tables==EXPECTED and all(owned and kind in ('r','i','S')
                                            for _,kind,owned in objects)):
                state = 'AUDIT_ONLY'
        print('State:',state)
        if state=='AUDIT_ONLY':
            print('Inventory present. Revision and grants require runtime verification.')
        if state=='REVIEW':
            raise PolicyBlocked('Incomplete or unexpected inventory or permissions. No automatic repair.')
        return state


def confirm(action):
    print('Type '+action+' '+REF+' to continue:',flush=True)
    require(input()==action+' '+REF,'Confirmation did not match. Cancelled.')


def role_engine(role, password, ca):
    return scoped(create_engine('postgresql+psycopg://',creator=lambda:connect(role,password,ca),
                                poolclass=NullPool,hide_parameters=True))


def finish(state, passwords, ca):
    require(state in ('PROVISIONED','AUDIT_ONLY'), 'Unsupported recovery state.')
    runtime = role_engine(ROLE,passwords[ROLE],ca)
    if state=='PROVISIONED':
        phase('runtime authentication and search path')
        with connect(ROLE,passwords[ROLE],ca):
            print('Runtime identity verified.')
        phase('migrator authentication and search path')
        with connect(MIG,passwords[MIG],ca):
            print('Migrator identity verified.')
        phase('migration 001 through 010 and staging grants')
        initialize(role_engine(MIG,passwords[MIG],ca),allow_public_temp=True)
        print('Migration committed through 010 with staging grants.')
    phase('read-only runtime audit')
    audit(runtime)
    print('Runtime identity, TLS, revision 010, schema and permissions passed.')
    if state=='PROVISIONED':
        phase('fictional persistence and cleanup')
        persistence(runtime)
        print('Persistence and cleanup passed.')
    else:
        print('Already installed. Skipped provisioning, migration and fixture writes.')


def administrator(password,ca):
    phase('administrator pooler connection and verify-full login')
    return connect('postgres',password,ca)


def inspect_admin(mode,admin,ca):
    """Only read-only work here, including the initial checks for provisioning."""
    with administrator(admin,ca) as db:
        state = None
        if mode=='Reconcile':
            phase('read-only catalog inspection for routine 17273')
            inspect_17273(db)
        if mode in ('Reconcile','Resume'):
            phase('read-only catalog reconciliation')
            state = reconcile(db)
            if mode=='Resume':
                require(state!='EMPTY','No existing installation to resume.')
                return state
            if state!='EMPTY':
                return state
        phase('read-only administrator preflight')
        with db.transaction():
            db.execute('SET TRANSACTION READ ONLY')
            preflight(db, review=mode in ('Check','Reconcile'))
        print('Administrator preflight passed.')
        return state


def main(mode, path):
    require(mode in ('Plan','Check','Apply','Reconcile','Resume'), 'Invalid mode.')
    if mode == 'Plan':
        print(DDL, '\nAlembic 001 through 010, followed by:', SETUP)
        return
    for k in list(os.environ):
        if k.startswith(('PG','DATABASE_')) or k=='SSLKEYLOGFILE':
            del os.environ[k]
    phase('pinned CA verification')
    ca = Path(path).resolve(strict=True)
    require(hashlib.sha256(ca.read_bytes()).hexdigest()==CA_HASH, 'Unexpected CA file.')
    admin = administrator_password()
    state = inspect_admin(mode,admin,ca)
    if mode in ('Check','Reconcile'):
        return
    # Never keep a pooler session open while waiting for human input.
    phase('operator confirmation')
    confirm(mode.upper())
    passwords = {}
    if mode=='Resume':
        for role in ((ROLE,) if state=='AUDIT_ONLY' else (MIG,ROLE)):
            phase('existing password entry for '+role)
            passwords[role] = hidden(role)
        phase('recheck existing installation')
        with administrator(admin,ca) as db:
            require(reconcile(db)==state,'Installation changed during confirmation.')
    else:
        require(mode=='Apply','Unsupported operation.')
        for role in (MIG,ROLE):
            phase('new password entry for '+role)
            value = hidden(role)
            require(24 <= len(value) <= 128 and value.isascii() and value.isprintable(),
                    'Use 24-128 printable ASCII characters.')
            require(value != admin and value not in passwords.values(),'Passwords must be distinct.')
            require(value == hidden('Confirm '+role),'Password confirmation mismatch.')
            passwords[role] = value
        phase('administrator reconnection')
        with administrator(admin,ca) as db:
            phase('role and schema transaction')
            provision(db,passwords)
        print('Roles and schema committed.')
        state = 'PROVISIONED'
    finish(state,passwords,ca)


def database_diagnostic(error):
    # libpq frequently supplies no SQLSTATE during connection startup.
    # Match known signatures in memory, never echo driver text or SQL parameters.
    cause = getattr(error,'orig',error)
    state = getattr(cause,'sqlstate',None)
    detail = str(cause).casefold()
    if state=='42501':
        return 'Database permission denied (SQLSTATE 42501).'
    if state in ('53300','57P03') or any(x in detail for x in (
            'tenant or user not found','maxclients','max client','pool_size','pool size',
            'supavisor','circuit breaker','too many connections','pool checkout','pool timeout')):
        return 'Pooler routing, availability or capacity failure. Check project, tenant and session limits.'
    if state=='28P01' or 'password authentication failed' in detail or 'invalid password' in detail:
        return 'Password authentication rejected. Verify the database role and password.'
    if state=='28000' or 'authentication failed' in detail:
        return 'Login rejected by the server or authentication policy.'
    if any(x in detail for x in ('certificate','ssl error','ssl handshake','tls handshake',
                                  'ssl is not enabled','does not support ssl','root.crt')):
        return 'TLS negotiation or certificate validation failed. Check the pinned CA and hostname.'
    if any(x in detail for x in ('getaddrinfo','resolve host','translate host','name resolution',
                                  'no such host','nodename nor servname')):
        return 'DNS resolution failed for the session pooler.'
    if state=='57014':
        return 'Database statement cancelled or timed out (SQLSTATE 57014).'
    if 'timeout' in detail or 'timed out' in detail:
        return 'Connection or login timed out. Credential validity is unknown.'
    if any(x in detail for x in ('refused','unreachable','network is down','connection reset',
                                  'closed the connection','ssl syscall','10013','10060','10061')):
        return 'Network connection refused, blocked or interrupted on the pooler path.'
    if state and len(state)==5 and state.isascii() and state.isalnum():
        return 'PostgreSQL rejected the operation. SQLSTATE '+state
    return 'Pooler connection failed without a recognised cause. No credential conclusion.'


def cli(mode, path):
    try:
        main(mode, path)
        return 0
    except PolicyBlocked as error:
        print(error.code)
        return 3
    except SystemExit as error:
        # require() uses controlled, local messages only.
        print(error.code)
    except (KeyboardInterrupt, EOFError, getpass.GetPassWarning):
        print('Cancelled or hidden input unavailable. Use an interactive console.')
    except (psycopg.Error,DBAPIError) as error:
        print(database_diagnostic(error))
    except Exception as error:
        print('Staging failed during the last reported step.',type(error).__name__)
    print("Stopped during:", PHASE)
    return 1


if __name__ == '__main__':
    logging.disable(logging.CRITICAL)
    raise SystemExit(cli(*sys.argv[1:]))
