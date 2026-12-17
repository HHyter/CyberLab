"""Apply reviewed Alembic revisions to the explicitly selected local database."""

import argparse
import os
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from ..core.config import BACKEND, load_dotenv
from ..database.engine import (
    DatabaseConfigurationError,
    create_engine_for_url,
    validate_database_url,
)


def migrate(target: str) -> None:
    load_dotenv()
    variable = "DATABASE_URL" if target == "app" else "TEST_DATABASE_URL"
    database_url = os.environ.get(variable, "").strip()
    url = validate_database_url(database_url)
    expected = "cyberlab" if target == "app" else "cyberlab_test"
    if url.database != expected:
        raise DatabaseConfigurationError(f"{variable} must target the explicitly named {expected} database.")

    previous_url = os.environ.get("MIGRATION_DATABASE_URL")
    previous_schema = os.environ.get("MIGRATION_SCHEMA")
    os.environ["MIGRATION_DATABASE_URL"] = database_url
    os.environ.pop("MIGRATION_SCHEMA", None)
    migration_dir = BACKEND / "migrations"
    config = Config(str(migration_dir / "alembic.ini"))
    config.set_main_option("script_location", str(migration_dir))
    try:
        if target == "app":
            engine = create_engine_for_url(database_url, application_name="cyberlab-app-migration-check")
            try:
                with engine.connect() as connection:
                    table_names = set(inspect(connection).get_table_names())
                    if table_names:
                        required = {"alembic_version", "users", "roles", "audit_logs"}
                        if not required <= table_names:
                            raise DatabaseConfigurationError(
                                "The cyberlab database already has an unrecognized schema; no migration was applied to protect existing data."
                            )
                        revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
                        if revision != "20261217_01":
                            raise DatabaseConfigurationError(
                                "The cyberlab database has an unknown Alembic revision; no migration was applied."
                            )
                        return
            finally:
                engine.dispose()
            command.upgrade(config, "head")
            return

        schema = f"m03_migration_{uuid4().hex}"
        engine = create_engine_for_url(database_url, application_name="cyberlab-test-migration-check")
        try:
            with engine.begin() as connection:
                connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
            os.environ["MIGRATION_SCHEMA"] = schema
            command.upgrade(config, "head")
            with engine.connect() as connection:
                table_names = set(
                    connection.execute(
                        text("SELECT table_name FROM information_schema.tables WHERE table_schema = :schema AND table_type = 'BASE TABLE'"),
                        {"schema": schema},
                    ).scalars()
                )
                if not {"alembic_version", "users", "roles", "audit_logs"} <= table_names:
                    found = ", ".join(sorted(table_names)) or "none"
                    raise DatabaseConfigurationError(
                        f"The isolated PostgreSQL migration schema is incomplete (found: {found})."
                    )
                revision = connection.execute(text(f'SELECT version_num FROM "{schema}".alembic_version')).scalar_one()
                if not revision:
                    raise DatabaseConfigurationError("Alembic did not record a migration revision.")
        finally:
            try:
                with engine.begin() as connection:
                    connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            finally:
                engine.dispose()
    finally:
        if previous_schema is None:
            os.environ.pop("MIGRATION_SCHEMA", None)
        else:
            os.environ["MIGRATION_SCHEMA"] = previous_schema
        if previous_url is None:
            os.environ.pop("MIGRATION_DATABASE_URL", None)
        else:
            os.environ["MIGRATION_DATABASE_URL"] = previous_url


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("app", "test"), required=True)
    args = parser.parse_args()
    try:
        migrate(args.target)
    except (DatabaseConfigurationError, SQLAlchemyError, OSError) as exc:
        print(f"Migration stopped: {exc}")
        return 1
    if args.target == "test":
        print("Alembic migration passed in an isolated schema inside cyberlab_test; existing schemas and data were preserved.")
    else:
        print("Alembic migrations applied to the cyberlab application database.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
