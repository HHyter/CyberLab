"""M03 schema lifecycle checks on an isolated schema in cyberlab_test."""

import os
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import event, text
from sqlalchemy.engine import make_url

from app.core.config import load_dotenv
from app.database.engine import create_engine_for_url

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is required; migration validation must not be skipped.")
TEST_URL = make_url(TEST_DATABASE_URL)
if TEST_URL.database != "cyberlab_test":
    raise RuntimeError("Migration validation may only use the dedicated cyberlab_test database.")
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_MIGRATION_DATABASE_URL:
    raise RuntimeError("TEST_MIGRATION_DATABASE_URL is required; migration role separation must not be skipped.")
TEST_MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if TEST_MIGRATION_URL.database != "cyberlab_test" or TEST_MIGRATION_URL.username == TEST_URL.username:
    raise RuntimeError("Migrations must use a distinct role in the dedicated cyberlab_test database.")


def test_m03_upgrade_downgrade_upgrade_cycle() -> None:
    backend = Path(__file__).resolve().parents[1]
    schema = f"m03_migration_{uuid4().hex}"
    migration_url = TEST_MIGRATION_DATABASE_URL
    runtime_role = TEST_URL.username or ""
    previous = {
        name: os.environ.get(name)
        for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")
    }
    os.environ["MIGRATION_DATABASE_URL"] = migration_url
    os.environ["MIGRATION_SCHEMA"] = schema
    os.environ["CYBERLAB_RUNTIME_ROLE"] = runtime_role
    engine = create_engine_for_url(migration_url, application_name="cyberlab-m03-migration-cycle")

    try:
        with engine.connect() as connection:
            database, is_superuser = connection.execute(
                text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")
            ).one()
            if database != "cyberlab_test" or is_superuser:
                raise AssertionError("Migration lifecycle tests require the non-superuser cyberlab_test role.")
        with engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        engine.dispose()

        @event.listens_for(engine, "connect")
        def set_isolated_schema(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            try:
                cursor.execute(f'SET search_path TO "{schema}"')
            finally:
                cursor.close()

        config = Config(str(backend / "migrations" / "alembic.ini"))
        config.set_main_option("script_location", str(backend / "migrations"))
        # Keep this regression test pinned to the accepted M03 baseline while
        # later additive milestones advance the repository's overall Alembic head.
        expected_head = "20261218_01"
        command.upgrade(config, expected_head)
        command.upgrade(config, expected_head)
        with engine.connect() as connection:
            table_count = connection.execute(
                text(
                    "SELECT count(*) FROM information_schema.tables "
                    "WHERE table_schema = :schema AND table_type = 'BASE TABLE'"
                ),
                {"schema": schema},
            ).scalar_one()
            revision = connection.execute(text(f'SELECT version_num FROM "{schema}".alembic_version')).scalar_one()
            checks = connection.execute(
                text(
                    "SELECT count(*) FROM information_schema.table_constraints "
                    "WHERE constraint_schema = :schema AND constraint_type IN ('CHECK', 'FOREIGN KEY', 'UNIQUE')"
                ),
                {"schema": schema},
            ).scalar_one()
            indexes = connection.execute(
                text("SELECT count(*) FROM pg_indexes WHERE schemaname = :schema"), {"schema": schema}
            ).scalar_one()
            jsonb_type = connection.execute(
                text(
                    "SELECT udt_name FROM information_schema.columns "
                    "WHERE table_schema = :schema AND table_name = 'audit_logs' AND column_name = 'details_json'"
                ),
                {"schema": schema},
            ).scalar_one()
            timestamp_type = connection.execute(
                text(
                    "SELECT data_type FROM information_schema.columns "
                    "WHERE table_schema = :schema AND table_name = 'audit_logs' AND column_name = 'created_at'"
                ),
                {"schema": schema},
            ).scalar_one()
        assert table_count == 17
        assert revision == expected_head
        assert checks >= 30
        assert indexes >= 35
        assert jsonb_type == "jsonb"
        assert timestamp_type == "timestamp with time zone"

        command.downgrade(config, "base")
        with engine.connect() as connection:
            remaining = connection.execute(
                text(
                    "SELECT count(*) FROM information_schema.tables "
                    "WHERE table_schema = :schema AND table_name <> 'alembic_version'"
                ),
                {"schema": schema},
            ).scalar_one()
        assert remaining == 0

        command.upgrade(config, expected_head)
        with engine.connect() as connection:
            revision = connection.execute(text(f'SELECT version_num FROM "{schema}".alembic_version')).scalar_one()
        assert revision == expected_head
    finally:
        try:
            with engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        finally:
            engine.dispose()
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
