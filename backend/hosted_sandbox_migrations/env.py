"""Separate synthetic-only migration context, requiring an injected connection."""
from alembic import context
from app.hosted_sandbox import metadata, assert_synthetic_target, assert_no_personal_tables

connection = context.config.attributes.get('connection')
if connection is None:
    raise RuntimeError('Explicit independently verified synthetic connection required')
assert_synthetic_target(connection.engine)
assert_no_personal_tables(connection.engine)
context.configure(connection=connection, target_metadata=metadata, version_table='hosted_sandbox_alembic_version')
with context.begin_transaction():
    context.run_migrations()
