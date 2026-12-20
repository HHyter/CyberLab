"""Alembic environment using an explicitly configured local PostgreSQL URL."""

import os
import re
from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401 - register all model tables on metadata
from app.database.base import Base
from app.database.engine import create_engine_for_url

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def database_url() -> str:
    value = os.environ.get("MIGRATION_DATABASE_URL", "").strip()
    if not value:
        raise RuntimeError("Set MIGRATION_DATABASE_URL explicitly before running Alembic.")
    return value


def run_migrations_offline() -> None:
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection_engine = create_engine_for_url(database_url(), application_name="cyberlab-migrations")
    try:
        with connection_engine.connect() as connection:
            schema = os.environ.get("MIGRATION_SCHEMA", "").strip()
            if schema:
                if not re.fullmatch(r"m(?:03|05|06|07|08|09|10|11|12|13|14)_(?:migration|test)_[0-9a-f]{32}", schema):
                    raise RuntimeError("MIGRATION_SCHEMA is not an approved isolated milestone schema name.")
                connection.exec_driver_sql(f'SET search_path TO "{schema}"')
                if connection.exec_driver_sql("SELECT current_schema()").scalar_one() != schema:
                    raise RuntimeError("The requested isolated migration schema does not exist.")
                # SET starts a SQLAlchemy transaction; finish it so Alembic can
                # own and commit its transactional DDL normally.
                connection.commit()
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
                transaction_per_migration=True,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        connection_engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
