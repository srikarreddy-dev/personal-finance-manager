import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.database import normalize_database_url
from app.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def migration_url():
    raw = os.getenv("MIGRATION_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not raw:
        raise RuntimeError("MIGRATION_DATABASE_URL or DATABASE_URL must be set.")
    return normalize_database_url(raw)


def run_migrations_offline():
    context.configure(
        url=migration_url(), target_metadata=target_metadata,
        literal_binds=True, dialect_opts={"paramstyle": "named"}, compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    supplied = config.attributes.get("connection")
    if supplied is not None:
        context.configure(
            connection=supplied, target_metadata=target_metadata, compare_type=True
        )
        with context.begin_transaction():
            context.run_migrations()
        return
    # Pass the URL object directly. str(URL) masks passwords and breaks authentication.
    connectable = create_engine(migration_url(), poolclass=pool.NullPool)
    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata, compare_type=True
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


run_migrations_offline() if context.is_offline_mode() else run_migrations_online()
