"""Disposable PG17 fixture only. Called after stage_check verifies its fresh cluster."""
from hashlib import sha256
from unittest.mock import patch
import psycopg
from psycopg import sql
from sqlalchemy.exc import DBAPIError
from app import stage_policy as policy

# Exact reviewed pg_proc.prosrc, including leading and trailing LF.
BODY = """
DECLARE
  cmd record;
  tbl name;
BEGIN
  FOR cmd IN
    SELECT *
    FROM pg_event_trigger_ddl_commands()
    WHERE command_tag IN ('CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO')
      AND object_type IN ('table','partitioned table')
  LOOP
     IF cmd.schema_name IS NOT NULL AND cmd.schema_name IN ('public') AND cmd.schema_name NOT IN ('pg_catalog','information_schema') AND cmd.schema_name NOT LIKE 'pg_toast%' AND cmd.schema_name NOT LIKE 'pg_temp%' THEN
      BEGIN
        SELECT c.relname INTO tbl FROM pg_catalog.pg_class c WHERE c.oid = cmd.objid;
        EXECUTE format('alter table if exists %I.%I enable row level security', cmd.schema_name, tbl);
        RAISE LOG 'rls_auto_enable: enabled RLS on %', cmd.object_identity;
      EXCEPTION
        WHEN OTHERS THEN
          RAISE LOG 'rls_auto_enable: failed to enable RLS on %', cmd.object_identity;
      END;
     ELSE
        RAISE LOG 'rls_auto_enable: skip % (either system schema or not in enforced list: %.)', cmd.object_identity, cmd.schema_name;
     END IF;
  END LOOP;
END;
"""

def install(conn, data, stack):
    assert conn.info.host=='127.0.0.1' and conn.info.user=='fixture_owner'
    assert data.resolve()==type(data)(conn.execute('SHOW data_directory').fetchone()[0]).resolve()
    with conn.transaction():
        # Vanilla PG17 requires a superuser to create event triggers. This role
        # elevation is undone before commit and never visible to other sessions.
        conn.execute('ALTER ROLE postgres SUPERUSER')
        conn.execute('SET LOCAL ROLE postgres')
        conn.execute(sql.SQL("""CREATE FUNCTION public.rls_auto_enable() RETURNS event_trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS {}""").format(sql.Literal(BODY)))
        conn.execute("""CREATE EVENT TRIGGER ensure_rls ON ddl_command_end
            WHEN TAG IN ('CREATE TABLE','SELECT INTO','CREATE TABLE AS')
            EXECUTE FUNCTION public.rls_auto_enable()""")
        conn.execute('RESET ROLE')
        conn.execute('ALTER ROLE postgres NOSUPERUSER')
    event,func=conn.execute("SELECT oid,evtfoid FROM pg_event_trigger WHERE evtname='ensure_rls'").fetchone()
    assert conn.info.server_version//10000==17
    assert conn.execute("SELECT prosrc FROM pg_catalog.pg_proc WHERE oid=%s",(func,)).fetchone()==(BODY,)
    assert sha256(BODY.encode()).hexdigest()==policy.RLS_BODY_SHA256
    with conn.transaction(force_rollback=True):
        # Definer cannot ALTER a fixture_owner table. Creation still succeeds.
        conn.execute('CREATE TABLE public.denied(id int)')
        assert conn.execute("SELECT relrowsecurity FROM pg_class WHERE oid='public.denied'::regclass").fetchone()==(False,)
        conn.execute('SET LOCAL SESSION AUTHORIZATION postgres')
        conn.execute('CREATE SCHEMA other_fixture')
        conn.execute('CREATE TABLE other_fixture.sentinel(id int)')
        conn.execute('CREATE TEMP TABLE pg_class(oid oid, relname name)')
        conn.execute('CREATE TEMP TABLE probe(id int)')
        conn.execute('CREATE TABLE public.probe(id int)')
        conn.execute('CREATE TABLE public.probe_as AS SELECT 1 AS id')
        conn.execute('SELECT 2 AS id INTO public.probe_into')
        conn.execute('CREATE TABLE public.parts(id int) PARTITION BY LIST(id)')
        conn.execute('CREATE TABLE other_fixture.child PARTITION OF public.parts FOR VALUES IN (1)')
        assert conn.execute("""SELECT count(*),bool_and(relrowsecurity) FROM pg_catalog.pg_class
            WHERE relnamespace='public'::regnamespace AND relname IN ('probe','probe_as','probe_into','parts')""").fetchone()==(4,True)
        assert conn.execute("""SELECT count(*),bool_or(relrowsecurity) FROM pg_catalog.pg_class
            WHERE relnamespace IN ('other_fixture'::regnamespace,pg_my_temp_schema())
              AND relkind='r'""").fetchone()==(4,False)
    print('Exact PG17 body, suppressed ownership failure, public DDL and schema isolation passed',flush=True)
    port=conn.info.port
    # Substitute local identities only. Exercise the real body pin.
    stack.enter_context(patch.multiple(policy, RLS_FUNCTION=func, RLS_EVENT=event,
        project_session=lambda db:db.info.host=='127.0.0.1' and db.info.port==port
            and db.info.dbname=='postgres' and bool(db.pgconn.ssl_in_use)))
    with conn.transaction():
        conn.execute('SET LOCAL SESSION AUTHORIZATION postgres')
        assert not policy.role_findings(conn,'public',True)
        assert policy.role_findings(conn,'public',False)
        quoted='mixed " Sample; --'
        conn.execute(sql.SQL('CREATE TABLE public.{} (id int)').format(sql.Identifier(quoted)))
        assert conn.execute("""SELECT relrowsecurity FROM pg_class WHERE relname=%s
                       AND relnamespace='public'::regnamespace""",(quoted,)).fetchone()==(True,)
    for change in [
        sql.SQL("""CREATE OR REPLACE FUNCTION public.rls_auto_enable() RETURNS event_trigger
            LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS {}""").format(
            sql.Literal(BODY.replace('%I.%I','%s.%s'))).as_string(conn),
        """CREATE OR REPLACE FUNCTION public.rls_auto_enable() RETURNS event_trigger
           LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS 'BEGIN RETURN; END;'""",
        'ALTER FUNCTION public.rls_auto_enable() SET search_path=public',
        'ALTER FUNCTION public.rls_auto_enable() OWNER TO fixture_owner',
        'ALTER EVENT TRIGGER ensure_rls DISABLE',
        'ALTER EVENT TRIGGER ensure_rls RENAME TO different_event',
        """CREATE EVENT TRIGGER extra_rls ON ddl_command_end
           EXECUTE FUNCTION public.rls_auto_enable()""",
        """CREATE FUNCTION public.ordinary() RETURNS integer LANGUAGE sql SECURITY DEFINER AS 'SELECT 1'""",
    ]:
        with conn.transaction(force_rollback=True):
            conn.execute(change)
            conn.execute('SET LOCAL SESSION AUTHORIZATION postgres')
            issues=policy.role_findings(conn,'public',True)
            assert issues
            if 'ordinary' in change:
                assert any('SECURITY DEFINER EXECUTE' in issue for issue in issues)
            else:
                assert any('binding missing or changed' in issue for issue in issues)
    with conn.transaction(force_rollback=True):
        conn.execute('DROP EVENT TRIGGER ensure_rls')
        conn.execute('ALTER ROLE postgres SUPERUSER')
        conn.execute('SET LOCAL ROLE postgres')
        conn.execute("""CREATE EVENT TRIGGER ensure_rls ON ddl_command_end
                        WHEN TAG IN ('CREATE TABLE') EXECUTE FUNCTION public.rls_auto_enable()""")
        conn.execute('RESET ROLE')
        conn.execute('ALTER ROLE postgres NOSUPERUSER')
        other=conn.execute("SELECT oid FROM pg_event_trigger WHERE evtname='ensure_rls'").fetchone()[0]
        conn.execute('SET LOCAL SESSION AUTHORIZATION postgres')
        # Isolate the tag mismatch independently of the changed trigger OID.
        with patch.object(policy,'RLS_EVENT',other):
            assert any('binding missing or changed' in issue
                       for issue in policy.role_findings(conn,'public',True))
    print('Event pin, quoted public identifier, RLS and fail-closed changes passed',flush=True)


def temporary_ddl(engine):
    with engine.begin() as c:
        c.exec_driver_sql('CREATE TEMP TABLE "Trap""Name" (id int)')
        c.exec_driver_sql('CREATE TEMP TABLE probe_as AS SELECT 2 AS id')
        c.exec_driver_sql('SELECT 3 AS id INTO TEMP probe_into')
        assert c.exec_driver_sql("""SELECT count(*),bool_or(relrowsecurity) FROM pg_class
            WHERE relnamespace=pg_my_temp_schema() AND relkind='r'""").one()==(3,False)
    engine.dispose()
    try:
        with engine.connect() as c:
            c.exec_driver_sql('SELECT public.rls_auto_enable()')
    except DBAPIError as exc:
        assert isinstance(exc.orig,psycopg.Error) and exc.orig.sqlstate=='0A000'
    else:
        raise AssertionError('Direct event trigger invocation unexpectedly allowed')
    print('Direct call refused; all three runtime temporary DDL paths excluded from RLS',flush=True)
