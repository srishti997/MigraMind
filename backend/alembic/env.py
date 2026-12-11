from alembic import context

def migrate(connection, metadata):
    sqlite = connection.dialect.name == 'sqlite'
    if sqlite:
        # Batch copies rebuild referenced tables. Validate references afterward.
        connection.exec_driver_sql('PRAGMA foreign_keys=OFF')
        connection.commit()
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction(): context.run_migrations()
    if sqlite:
        if connection.exec_driver_sql('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Foreign-key validation failed; review the private database backup')
        connection.commit()
        connection.exec_driver_sql('PRAGMA foreign_keys=ON')

external = context.config.attributes.get('connection')
if external is not None:
    metadata = context.config.attributes.get('target_metadata')
    if metadata is None: raise RuntimeError('Explicit migration metadata required')
    migrate(external, metadata)
else:
    from app.main import Base, engine
    with engine.connect() as connection:
        migrate(connection, Base.metadata)
