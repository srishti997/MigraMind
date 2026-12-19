"""Only the fictional staging entry points use this policy."""
import hashlib
from pathlib import Path
from sqlalchemy import event

REF = 'zjyosulvhwfdtxvwnjqw'
HOST = 'aws-1-ap-south-1.pooler.supabase.com'
CA_HASH = '700723581420dd1ac98fd7e9ac529f0ef210eadcaf87fc868a3ad7d114c2f3b7'
SCHEMA = 'migramind_stage'
ROLE = 'mm_stage_runtime'
MIG = 'mm_stage_migrator'
PATH = 'pg_catalog, migramind_stage, pg_temp'
# Exact UTF-8 prosrc between the dollar delimiters, including both newlines.
# Only the reconstructed OID lookup / %I.%I implementation in stage_event_check.
RLS_BODY_SHA256 = '325ae266d9b166715ef5230ceaf7ff9d523e483cf5610dfb9779ab3f183f4af9'
RLS_FUNCTION = 17273
RLS_EVENT = 17274


def project_session(db):
    info = db.info
    if not (info.host == HOST and info.port == 5432 and info.dbname == 'postgres'
            and info.user in {r+'.'+REF for r in ('postgres',MIG,ROLE)}
            and info.server_version // 10000 == 17 and db.pgconn.ssl_in_use):
        return False
    params = info.get_parameters()
    ca = params.get('sslrootcert')
    return bool(params.get('sslmode') == 'verify-full' and ca and Path(ca).is_file()
                and hashlib.sha256(Path(ca).read_bytes()).hexdigest() == CA_HASH)


def designated(url):
    return (url.host == HOST and url.port == 5432 and url.database == 'postgres'
            and url.username in (ROLE+'.'+REF, MIG+'.'+REF)
            and url.query.get('sslmode') == 'verify-full'
            and hashlib.sha256(Path(url.query['sslrootcert']).read_bytes()).hexdigest() == CA_HASH)


def scoped(engine):
    # Keep shared Base metadata unchanged. Apply to ORM-generated statements only here.
    if engine.get_execution_options().get('schema_translate_map') == {None: SCHEMA}:
        return engine
    stage = engine.execution_options(schema_translate_map={None: SCHEMA})

    @event.listens_for(stage, 'begin')
    def pin(conn):
        conn.exec_driver_sql('SET LOCAL search_path = ' + PATH)

    return stage


# PUBLIC (OID zero) models grants present before the staging roles exist.
# Emit fixed labels and catalog OIDs only. Never emit arbitrary identifiers,
# definitions, ACL text, password verifiers, column contents or routine output.
BOUNDARY = """
WITH subject AS (
    SELECT %s::text AS target, %s::boolean AS allow_temp, %s::boolean AS pinned_project
), approved_event AS MATERIALIZED (
    SELECT p.oid
    FROM pg_catalog.pg_proc p
    JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
    JOIN pg_catalog.pg_language l ON l.oid=p.prolang
    JOIN pg_catalog.pg_roles owner_role ON owner_role.oid=p.proowner
    JOIN pg_catalog.pg_event_trigger e ON e.evtfoid=p.oid
    WHERE (SELECT pinned_project FROM subject)
      AND current_database()='postgres' AND session_user=current_user
      AND current_user IN ('postgres','mm_stage_migrator','mm_stage_runtime')
      AND p.oid=%s AND n.oid=2200 AND n.nspname='public'
      AND p.proname='rls_auto_enable' AND p.prokind='f' AND p.pronargs=0
      AND p.proargmodes IS NULL AND p.proallargtypes IS NULL AND p.pronargdefaults=0
      AND NOT p.proretset AND p.prorettype='pg_catalog.event_trigger'::regtype
      AND p.prosecdef AND p.provolatile='v' AND NOT p.proisstrict AND NOT p.proleakproof
      AND p.proparallel='u' AND p.prosupport=0 AND p.prosqlbody IS NULL
      AND l.lanname='plpgsql' AND owner_role.rolname='postgres' AND NOT owner_role.rolsuper
      AND p.proconfig=ARRAY['search_path=pg_catalog']::text[]
      AND pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(p.prosrc,'UTF8')),'hex')=%s
      AND has_schema_privilege('public',n.oid,'USAGE')
      AND has_function_privilege('public',p.oid,'EXECUTE')
      AND e.oid=%s AND e.evtevent='ddl_command_end' AND e.evtenabled='O'
      AND e.evtname='ensure_rls' AND e.evtowner=p.proowner
      AND cardinality(e.evttags)=3
      AND e.evttags @> ARRAY['CREATE TABLE','CREATE TABLE AS','SELECT INTO']::text[]
      AND NOT EXISTS (SELECT FROM pg_catalog.pg_event_trigger other
                      WHERE other.evtfoid=p.oid AND other.oid<>e.oid)
), principal AS (
    SELECT s.*, CASE WHEN target='public' THEN 0::oid ELSE r.oid END AS uid,
           r.rolsuper, r.rolinherit, r.rolcreatedb, r.rolcreaterole, r.rolreplication,
           r.rolbypassrls, r.rolcanlogin
    FROM subject s LEFT JOIN pg_catalog.pg_roles r ON r.rolname=s.target
), findings AS (
    SELECT reason
    FROM principal r CROSS JOIN LATERAL (VALUES
        ('role missing', uid IS NULL),
        ('SUPERUSER', rolsuper), ('INHERIT', rolinherit),
        ('CREATEDB', rolcreatedb), ('CREATEROLE', rolcreaterole),
        ('REPLICATION', rolreplication), ('BYPASSRLS', rolbypassrls),
        ('LOGIN missing', NOT rolcanlogin),
        ('database CREATE', has_database_privilege(uid,current_database(),'CREATE')),
        ('TEMP outside PUBLIC exception', has_database_privilege(uid,current_database(),'TEMP')
             AND NOT (allow_temp AND has_database_privilege('public',current_database(),'TEMP'))),
        ('explicit TEMP grant', target<>'public' AND EXISTS (
            SELECT FROM pg_catalog.pg_database d CROSS JOIN LATERAL aclexplode(d.datacl) a
            WHERE d.datname=current_database() AND a.grantee=uid AND a.privilege_type='TEMPORARY'))
    ) AS flags(reason,failed) WHERE failed
    UNION ALL
    SELECT 'membership in role oid='||m.roleid||' admin='||m.admin_option||
           ' inherit='||m.inherit_option||' set='||m.set_option
    FROM principal r JOIN pg_catalog.pg_auth_members m ON m.member=r.uid
    UNION ALL
    SELECT 'schema CREATE oid='||n.oid FROM principal r CROSS JOIN pg_catalog.pg_namespace n
    WHERE (r.target<>'mm_stage_migrator' OR n.nspname<>'migramind_stage')
      AND n.oid<>pg_my_temp_schema() AND has_schema_privilege(r.uid,n.oid,'CREATE')
    UNION ALL
    SELECT 'session already has a temporary namespace'
    WHERE pg_my_temp_schema()<>0
    UNION ALL
    SELECT 'external '||CASE WHEN c.relkind='S' THEN 'sequence' ELSE 'relation' END||
           ' '||p.priv||' schema_oid='||n.oid||' object_oid='||c.oid
    FROM principal r CROSS JOIN pg_catalog.pg_class c
    JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    CROSS JOIN LATERAL unnest(CASE WHEN c.relkind='S' THEN ARRAY['USAGE','SELECT','UPDATE']
        ELSE ARRAY['SELECT','INSERT','UPDATE','REFERENCES','DELETE','TRUNCATE','TRIGGER','MAINTAIN']
        END) p(priv)
    WHERE n.nspname NOT IN ('pg_catalog','information_schema','migramind_stage')
      AND n.oid<>pg_my_temp_schema() AND c.relkind IN ('r','p','f','v','m','S')
      AND has_schema_privilege(r.uid,n.oid,'USAGE')
      AND CASE WHEN c.relkind='S' THEN has_sequence_privilege(r.uid,c.oid,p.priv)
          WHEN p.priv IN ('SELECT','INSERT','UPDATE','REFERENCES')
              THEN has_any_column_privilege(r.uid,c.oid,p.priv)
          ELSE has_table_privilege(r.uid,c.oid,p.priv) END
    UNION ALL
    SELECT 'SECURITY DEFINER EXECUTE schema_oid='||n.oid||' routine_oid='||p.oid
    FROM principal r CROSS JOIN pg_catalog.pg_proc p
    JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
    WHERE p.prosecdef AND n.nspname NOT IN ('pg_catalog','information_schema')
      AND has_schema_privilege(r.uid,n.oid,'USAGE') AND has_function_privilege(r.uid,p.oid,'EXECUTE')
      AND NOT EXISTS (SELECT FROM approved_event a WHERE a.oid=p.oid)
    UNION ALL
    SELECT 'required automatic RLS routine or event binding missing or changed'
    FROM subject WHERE pinned_project AND NOT EXISTS (SELECT FROM approved_event)
)
SELECT reason FROM findings ORDER BY reason LIMIT 51
"""


def role_findings(db, role, allow_public_temp=False):
    if role not in (MIG, ROLE, 'public'):
        raise ValueError('Unexpected ACL subject')
    pinned = allow_public_temp and project_session(db)
    if allow_public_temp and db.info.host == HOST and not pinned:
        return ['unverified staging pooler session']
    rows = db.execute(BOUNDARY, (role, allow_public_temp, pinned, RLS_FUNCTION,
                                 RLS_BODY_SHA256, RLS_EVENT)).fetchall()
    findings = [reason for reason, in rows[:50]]
    if len(rows)>50:
        findings.append('additional findings omitted')
    return findings


def safe_role(db, role, allow_public_temp=False):
    return not role_findings(db, role, allow_public_temp)
