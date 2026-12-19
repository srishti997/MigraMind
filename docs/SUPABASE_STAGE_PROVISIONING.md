# Supabase staging provisioning review

**Existing installation complete.** The operator confirmed both restricted roles, the dedicated schema, revision 010, grants, TLS and the persistence and cleanup test. The procedures below are historical setup and recovery references. Do not rerun Apply or Resume to investigate the [Chrome connection failure](PRIVATE_STAGE_HOSTING.md).

Phase 19C permits existing PUBLIC TEMP only for the dedicated fictional staging project. Keep both public demos and personal databases separate.

## Phase 19I automatic RLS verification

Run `.\scripts\Prepare-SupabaseStage.ps1 -Mode Reconcile` from the repository root. This is the only next command before authorizing any provisioning. It requires the existing administrator password in the hidden prompt. The helper compares the complete function body locally without printing it. The independent ACL query verifies the same SHA-256 inside PostgreSQL along with the binding. Neither check calls the live function. A successful empty-installation check requires EMPTY, an exact body match and a passing preflight. Stop on any discrepancy. Do not adopt a new digest from the live database, bypass the check, disable RLS or modify provider objects.

The [Supabase example](https://supabase.com/docs/guides/database/postgres/event-triggers) is a diagnostic reference only. Its mismatch is expected. Require the reviewed staging body match and the independent ACL check. The exact 1,055-byte reconstruction is in backend/stage_event_check.py. The pinned SHA-256 of the exact UTF-8 function body between the dollar delimiters including its leading and trailing LF is `325ae266d9b166715ef5230ceaf7ff9d523e483cf5610dfb9779ab3f183f4af9`. Formatting differences also fail. Static keywords, the older whitespace-folded fingerprint and presumed platform ownership cannot authorize the exception. Extension membership is unconfirmed.

Only a verified PostgreSQL 17 session for this project's exact pooler, qualified login, database and CA can use the rule. The expected PL/pgSQL function is public.rls_auto_enable() with OID 17273 in namespace 2200, owner postgres, SECURITY DEFINER, no parameters, event_trigger result, and only search_path=pg_catalog configured. The single expected binding is ensure_rls, OID 17274, owned by postgres, enabled O on ddl_command_end for exactly CREATE TABLE, CREATE TABLE AS and SELECT INTO. The trigger name and owner are strict expectations to confirm locally. The ACL query fails closed on disappearance or mismatch and still rejects other accessible privileged routines.

PostgreSQL 17 rejects direct PL/pgSQL event-trigger calls. Permitted table DDL still invokes the trigger with owner privileges. The reviewed body filters to public tables before enabling RLS. For table commands it resolves cmd.objid in pg_catalog.pg_class and quotes schema and relation separately with %I.%I. Object identity is used only for logging. The exception handler logs ordinary failures and allows creation to continue. Public tables may lack RLS even after successful creation. Never rely on this trigger for isolation. There is no application-supplied SQL fragment. The routine may log object identifiers. The restricted roles cannot create permanent public tables. Staging migrations and temporary tables are outside the public filter. Unexpected RLS in the staging schema causes migration rollback or runtime refusal. The staging role still relies on application-level account isolation. This policy does not cover personal health records.

## After an interrupted run

From the repository root run `.\scripts\Prepare-SupabaseStage.ps1 -Mode Reconcile` first. Enter only the administrator password at the hidden prompt. The catalog check uses a repeatable-read, read-only transaction. It checks table existence without inspecting application records. Exit 1 means an execution failure. Exit 3 means a policy stop. Neither exit code alone identifies the last committed operation.

| Result | Interpretation and next action |
|---|---|
| EMPTY | Neither role nor the schema is present. A failed or rolled back attempt cannot be distinguished from an earlier stop. Follow the fresh installation procedure only after authorization. |
| PROVISIONED | Both restricted roles and an empty, owned schema passed the checks. After authorization use `-Mode Resume` with the existing passwords. It rechecks inventory, verifies both logins and performs migration, audit and the bounded fictional test. |
| AUDIT_ONLY | Expected tables exist. After authorization `-Mode Resume` uses the existing runtime login to verify the revision, marker and permissions read-only. No fixture is created or removed. A previous fixture cleanup cannot be inferred from the inventory. |
| REVIEW | Partial or unexpected state. Stop for manual review. No automated repair, password reset or replacement. |

Only resume an installation known to belong to this project. Keep the last phase and sanitized error code for diagnosis. Never share passwords, connection strings or raw SQL errors.

## Phase 19F privilege investigation

Use Reconcile once after the pre-commit migrator failure. It inspects existing roles if present. For EMPTY it also runs the administrator preflight and evaluates effective PUBLIC permissions using the same PostgreSQL catalog functions as the restricted-role checks. No probe role is created. This can find ambient grants even after a rollback. It cannot reconstruct role attributes or grants that existed only in an aborted transaction.

The old combined failure covered all the following conditions. The new checks report the failing subject and assertions separately. OIDs are database-local catalog identifiers. The helper does not print arbitrary object names, ACLs, routine bodies or personal records. Results are capped at 50 findings per subject with an explicit overflow indicator.

| Assertion | Interpretation |
|---|---|
| Role missing or LOGIN missing | No matching role or login disabled |
| SUPERUSER, INHERIT, CREATEDB, CREATEROLE, REPLICATION, BYPASSRLS | Any enabled attribute blocks provisioning |
| Membership | Any membership held by the staging role blocks, including a grant with SET and INHERIT disabled. The reverse administrator grant is separate. |
| Database CREATE or TEMP | CREATE blocks. TEMP must come solely from PUBLIC in this fictional project. Direct TEMP grants block. |
| Schema CREATE | Only the migrator may create in migramind_stage. Other effective CREATE rights block. A pre-existing session temp namespace independently blocks connection reuse. |
| External object access | Outside pg_catalog, information_schema and migramind_stage, schema USAGE plus any table or column SELECT, INSERT, UPDATE or REFERENCES, table DELETE, TRUNCATE, TRIGGER or MAINTAIN, or sequence USAGE, SELECT or UPDATE blocks. Tables, partitions, views, materialized views and foreign tables are checked. |
| SECURITY DEFINER EXECUTE | A definer routine with effective EXECUTE in an accessible schema outside pg_catalog and information_schema blocks unless the exact Phase 19I binding passes. The audit never invokes the routine. |

The original error preceded the separate schema-owner check. That check now also verifies migrator USAGE and CREATE, runtime USAGE without CREATE, and absence of PUBLIC schema privileges. These assertions run inside the role-creation transaction. A failed check propagates out of the transaction before commit. Migration cannot start on that path.

If PUBLIC findings appear, review the reported object OIDs and their ownership with the provider using metadata only. Do not revoke shared grants or exempt managed schemas wholesale. If a temporary namespace is reported, use a clean session and repeat only the read-only check. If EMPTY and the projection passes, the original cause remains unresolved. Review available provider-side event metadata for role creation defaults or project-specific grants before authorizing further writes. Never repost raw logs or SCRAM verifiers.

References include [PostgreSQL 17 creator membership](https://www.postgresql.org/docs/17/role-attributes.html), [privilege defaults](https://www.postgresql.org/docs/17/ddl-priv.html), [Supabase role management](https://supabase.com/docs/guides/database/postgres/roles) and [function privileges](https://supabase.com/docs/guides/database/functions).

## Runbook

From the repository root use Windows PowerShell with the Phase 18 Python environment and Phase 19A CA. Override -Python or -CaFile with absolute paths if needed. The CA hash is pinned. No connection string, credential file or password argument is accepted.

1. `.\scripts\Prepare-SupabaseStage.ps1 -Mode Plan` prints the templates offline.
2. Run `.\scripts\Prepare-SupabaseStage.ps1 -Mode Check` with the hidden postgres password. Exit 0 means preflight passed, 3 means the read-only check completed with blockers, and 1 indicates an execution failure. Review the individual findings. PUBLIC TEMP alone is reported as an exception. The counts describe effective privilege, not service usage.
3. Verify the project is dedicated to fictional records and the private schema is excluded from the Data API. Do not change PUBLIC privileges. An explicit TEMP grant, extra role membership or unexpected privilege remains a blocker.
4. Only with successful Check, a dedicated empty project, private schema excluded from the Data API, and separate authorization run `.\scripts\Prepare-SupabaseStage.ps1 -Mode Apply`. Confirm the project reference interactively. Enter distinct high-entropy 24–128 character printable ASCII passwords twice for the two roles. Use a trusted interactive terminal without transcripts or debugging. No plaintext role password is put into SQL. The helper derives SCRAM verifiers with libpq. Treat verifiers and database logs as sensitive. No credentials are written to local files by the helper.
5. Verify the final persistence and cleanup message. Stop on any failure. Provisioning and migration require separate commits to allow independent role logins. A failure after a commit can leave roles, schema, migration state or a test row. Review the last completed phase and actual state privately before any retry. Never drop or overwrite an existing role or schema automatically. No deployment is included.

## Target and checks

Only aws-1-ap-south-1.pooler.supabase.com port 5432, database postgres, project zjyosulvhwfdtxvwnjqw. Use role.zjyosulvhwfdtxvwnjqw for each login. Each physical connection requires verify-full, PostgreSQL 17, the expected database, SQL current_user and session_user. The runtime and migrator must use `pg_catalog, migramind_stage, pg_temp`. Stop if the session pooler does not retain the role settings. Connection, statement and lock timeouts are 8, 20 and 4 seconds.

The admin transaction checks both roles before commit. SET access for schema creation is temporary. PostgreSQL may retain the creator's administrative membership in the newly created roles. Neither application role may belong to any other role. Both must lack database CREATE. Only the existing PUBLIC TEMP privilege may remain. The runtime exception requires the pinned CA file, exact session-pooler host, project-qualified role and database, verify-full and the private fictional staging launcher. The standalone migration command retains its strict TEMP default. Runtime must lack CREATE in all schemas. The catalog audit rejects accessible external non-system tables, views, column grants, sequences and executable security-definer routines. Recheck after permission changes. This snapshot cannot guarantee future grants, extension behavior or application-level row isolation.

The helper uses the existing backend/app/stage_migrate.py initializer with the explicit connection and backend/alembic/versions revisions 001 through 010. It checks runtime table grants, sequence access, owner, marker, revision and fictional constraint. The database-level test commits one tester-98@example.test account with a random discarded password and one fictional episode, reconnects, verifies the association, deletes only the matching rows and reconnects to confirm deletion. Sequence values advance. No existing account is reused. No mail or external communication.

## Session and object safety

The administrator uses pg_catalog and pg_temp. Both restricted roles have pg_catalog first and pg_temp explicitly last. The helper opens fresh physical client connections for migrations and persistence checks. Runtime checkout rejects an unexpected path, role, temporary namespace or TLS identity. Each staging SQLAlchemy transaction pins its path locally. A private schema translation map qualifies ORM objects without altering the shared models. Verification, codes, quotas and grants use explicit application schema names. The existing migrations run only on an empty owned schema without a temporary namespace. No security-definer routines are installed by the application.

Use a dedicated migration password kept out of the runtime service. An exposed runtime credential would still permit temporary disk use, changes to its own session state and access to all fictional records via granted operations. Limit access and monitor storage. The audit cannot establish provider-side session cleanup or future privilege changes. Do not reuse this exception for real data.

## SQL templates

Review only. The first block runs atomically as postgres with locally derived, quoted SCRAM verifiers substituted for the two placeholders. The second block runs as migrator in the same transaction as the existing Alembic chain. Plan is the current source of truth.

```sql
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

-- Alembic 001 through 010, followed by
-- Run after the personal Alembic chain, as mm_stage_migrator in a fresh dedicated schema.
DO $$
BEGIN
  IF current_user <> 'mm_stage_migrator' OR current_schema() <> 'pg_catalog'
     OR (SELECT version_num FROM migramind_stage.alembic_version) IS DISTINCT FROM '010'
     OR EXISTS (SELECT FROM migramind_stage.users)
  THEN RAISE EXCEPTION 'Unexpected staging database'; END IF;
END $$;
CREATE TABLE migramind_stage.stage_identity (id boolean PRIMARY KEY CHECK(id), marker text NOT NULL);
INSERT INTO migramind_stage.stage_identity VALUES (true, 'fictional-personal-v1');
CREATE TABLE migramind_stage.stage_limits (bucket varchar(64) PRIMARY KEY, period bigint NOT NULL, used bigint NOT NULL);
CREATE TABLE migramind_stage.stage_codes (
  address varchar(254) NOT NULL, purpose text NOT NULL CHECK(purpose IN ('verify','reset')),
  fingerprint varchar(64) NOT NULL, expires timestamptz NOT NULL,
  user_id integer REFERENCES migramind_stage.users(id) ON DELETE CASCADE, PRIMARY KEY(address,purpose)
);
ALTER TABLE migramind_stage.users ADD CONSTRAINT fictional_only CHECK
  (email ~ '^tester-[0-9]{2}@example[.]test$' AND display_name = 'Tester ' || substring(email from 8 for 2));
REVOKE ALL ON SCHEMA migramind_stage FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA migramind_stage FROM PUBLIC, mm_stage_runtime;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA migramind_stage FROM PUBLIC, mm_stage_runtime;
GRANT USAGE ON SCHEMA migramind_stage TO mm_stage_runtime;
GRANT SELECT ON migramind_stage.stage_identity, migramind_stage.alembic_version TO mm_stage_runtime;
GRANT SELECT,INSERT,UPDATE,DELETE ON migramind_stage.users,migramind_stage.login_sessions,migramind_stage.episodes,migramind_stage.wellness,migramind_stage.early_symptoms,migramind_stage.stage_codes TO mm_stage_runtime;
GRANT SELECT,INSERT,UPDATE ON migramind_stage.stage_limits TO mm_stage_runtime;
GRANT SELECT,DELETE ON migramind_stage.sharing_consents,migramind_stage.checkin_revisions,migramind_stage.daily_checkins,migramind_stage.support_feedback,
  migramind_stage.support_preferences,migramind_stage.profiles,migramind_stage.attack_sessions,migramind_stage.contacts TO mm_stage_runtime;
GRANT USAGE ON migramind_stage.users_id_seq,migramind_stage.login_sessions_id_seq,migramind_stage.episodes_id_seq,migramind_stage.wellness_id_seq,migramind_stage.early_symptoms_id_seq TO mm_stage_runtime;
```

References include [PostgreSQL privilege rules](https://www.postgresql.org/docs/17/sql-revoke.html), [role creation](https://www.postgresql.org/docs/17/sql-createrole.html) and [Supabase custom logins](https://supabase.com/docs/guides/database/connecting-to-postgres).
