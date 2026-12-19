"""One-time setup for an empty, independently provisioned fictional database."""
import os
from copy import copy
from alembic.ddl.base import AlterTable
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, text
from .models import Base
from .personal_stage import config, require
from .stage_policy import MIG, SCHEMA, scoped, safe_role

SETUP = """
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
"""


def initialize(engine, *, allow_public_temp=False):
    with scoped(engine).begin() as c:
        require(safe_role(c.connection.driver_connection, MIG, allow_public_temp))
        require(c.scalar(text("""
            SELECT current_user='mm_stage_migrator' AND session_user=current_user
              AND current_schema()='pg_catalog' AND pg_my_temp_schema()=0
              AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
              AND NOT EXISTS (SELECT FROM pg_class WHERE relnamespace='migramind_stage'::regnamespace)
              AND pg_get_userbyid(nspowner)=current_user
            FROM pg_roles, pg_namespace WHERE rolname=current_user AND nspname='migramind_stage'
        """)))
        # Alembic column operations use plain names outside SQLAlchemy's schema map.
        @event.listens_for(c, "before_execute", retval=True)
        def qualify(conn, statement, multiparams, params, execution_options):
            if isinstance(statement, AlterTable):
                require(statement.schema in (None, SCHEMA))
                statement = copy(statement)
                statement.schema = SCHEMA
            return statement, multiparams, params

        cfg = Config("alembic.ini")
        cfg.attributes.update(connection=c, target_metadata=Base.metadata)
        command.upgrade(cfg,"010")
        c.exec_driver_sql(SETUP)
        # Staging has no row policies. Unexpected automatic RLS would make a
        # successful owner migration look like an empty database to runtime.
        require(c.scalar(text("""
            SELECT NOT EXISTS (SELECT FROM pg_catalog.pg_class
              WHERE relnamespace='migramind_stage'::regnamespace
                AND relkind IN ('r','p') AND (relrowsecurity OR relforcerowsecurity))
        """)))


if __name__ == "__main__":
    try:
        _, _, url = config(os.environ, migration=True)
        engine = create_engine(url, hide_parameters=True, connect_args={"prepare_threshold":None})
        initialize(engine)
    except Exception:
        raise SystemExit("Staging initialization failed. Verify the target and privileges privately.") from None
