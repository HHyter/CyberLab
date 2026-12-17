"""Validate and apply reviewed Alembic revisions to named local databases."""

import argparse
import os
from uuid import uuid4

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from alembic.script.revision import RevisionError
from alembic.util.exc import CommandError
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError

from ..core.config import BACKEND, load_dotenv
from ..database.engine import (
    DatabaseConfigurationError,
    create_engine_for_url,
    validate_database_url,
)

REQUIRED_TABLES = {"alembic_version", "users", "roles", "audit_logs"}


def create_alembic_config() -> Config:
    migration_dir = BACKEND / "migrations"
    config = Config(str(migration_dir / "alembic.ini"))
    config.set_main_option("script_location", str(migration_dir))
    return config


def get_supported_head(script: ScriptDirectory) -> str:
    """Return the sole supported head, refusing branch/merge graphs."""
    try:
        heads = script.get_heads()
        revisions = list(script.walk_revisions())
    except (CommandError, RevisionError) as exc:
        raise DatabaseConfigurationError("The Alembic revision graph is incomplete or invalid.") from exc

    if len(heads) != 1:
        raise DatabaseConfigurationError("The Alembic revision graph has unsupported multiple heads.")
    for revision in revisions:
        parents = revision.down_revision
        if isinstance(parents, tuple) or revision.dependencies or revision.branch_labels:
            raise DatabaseConfigurationError("The Alembic revision graph contains an unsupported branch or merge.")
    return heads[0]


def validate_revision_path(script: ScriptDirectory, current_revision: str) -> str:
    """Validate that a known database revision has a linear path to the sole head."""
    head = get_supported_head(script)
    try:
        known_revision = script.get_revision(current_revision)
        if known_revision is None:
            raise RevisionError(f"Unknown revision: {current_revision}")
        # iterate_revisions raises RangeNotAncestorError for a known revision
        # that is not an ancestor of the supported head.
        list(script.revision_map.iterate_revisions(head, current_revision))
    except (CommandError, RevisionError) as exc:
        raise DatabaseConfigurationError(
            "The database has an unknown revision or no supported upgrade path to the current Alembic head."
        ) from exc
    return head


def _schema_objects(connection: Connection, schema: str) -> list[str]:
    return list(
        connection.execute(
            text(
                "SELECT relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = :schema AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S')"
            ),
            {"schema": schema},
        ).scalars()
    )


def validate_existing_schema(connection: Connection, script: ScriptDirectory, schema: str = "public") -> str | None:
    """Return its current revision, None for an empty schema, or reject unsafe state."""
    objects = _schema_objects(connection, schema)
    if not objects:
        return None

    table_names = set(inspect(connection).get_table_names(schema=schema))
    if not REQUIRED_TABLES <= table_names:
        raise DatabaseConfigurationError(
            "The database contains an unrecognized or incompatible schema; no migration was applied to protect existing data."
        )

    preparer = connection.dialect.identifier_preparer
    qualified_version = f"{preparer.quote_schema(schema)}.{preparer.quote('alembic_version')}"
    revisions = list(connection.execute(text(f"SELECT version_num FROM {qualified_version}")).scalars())
    if len(revisions) != 1 or not revisions[0]:
        raise DatabaseConfigurationError("The database has an invalid or ambiguous Alembic version table.")
    validate_revision_path(script, revisions[0])
    return revisions[0]


def validate_runtime_role(
    connection: Connection,
    runtime_role: str,
    *,
    schema: str,
    check_database_owner: bool = False,
) -> None:
    """Reject runtime roles with elevated, inherited, or ownership-derived access."""
    role = connection.execute(
        text(
            "SELECT oid, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname = :role"
        ),
        {"role": runtime_role},
    ).one_or_none()
    if role is None:
        raise DatabaseConfigurationError("The configured PostgreSQL runtime role does not exist.")
    if any(role[index] for index in range(1, 6)):
        raise DatabaseConfigurationError("The PostgreSQL runtime role has elevated role attributes.")

    memberships = connection.execute(
        text("SELECT count(*) FROM pg_auth_members WHERE member = :role_oid"), {"role_oid": role.oid}
    ).scalar_one()
    if memberships:
        raise DatabaseConfigurationError("The PostgreSQL runtime role inherits or can assume another role.")

    schema_owner = connection.execute(
        text("SELECT nspowner FROM pg_namespace n WHERE n.nspname = :schema"), {"schema": schema}
    ).scalar_one_or_none()
    if schema_owner is None or schema_owner == role.oid:
        raise DatabaseConfigurationError("The runtime role owns the application schema or the schema is missing.")
    runtime_owned_objects = connection.execute(
        text(
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = :schema AND c.relkind IN ('r', 'p', 'v', 'm', 'f', 'S') AND c.relowner = :role_oid"
        ),
        {"schema": schema, "role_oid": role.oid},
    ).scalar_one()
    if runtime_owned_objects:
        raise DatabaseConfigurationError("The runtime role owns database objects in the application schema.")
    if connection.execute(
        text("SELECT has_schema_privilege(:role, :schema, 'CREATE')"),
        {"role": runtime_role, "schema": schema},
    ).scalar_one():
        raise DatabaseConfigurationError("The runtime role can create objects in the application schema.")

    if check_database_owner:
        database_owner, create_database, temporary = connection.execute(
            text(
                "SELECT d.datdba, has_database_privilege(:role, current_database(), 'CREATE'), "
                "has_database_privilege(:role, current_database(), 'TEMP') "
                "FROM pg_database d WHERE d.datname = current_database()"
            ),
            {"role": runtime_role},
        ).one()
        if database_owner == role.oid or create_database or temporary:
            raise DatabaseConfigurationError("The runtime role owns the database or has database DDL privileges.")


def verify_schema_head(engine: Engine, script: ScriptDirectory, head: str, schema: str = "public") -> None:
    with engine.connect() as connection:
        current = validate_existing_schema(connection, script, schema)
        if current != head:
            raise DatabaseConfigurationError("Alembic did not upgrade the database schema to its supported head.")


def upgrade_schema(engine: Engine, config: Config, script: ScriptDirectory, schema: str = "public") -> str:
    """Validate an existing schema, upgrade it to graph head, then verify the result."""
    head = get_supported_head(script)
    with engine.connect() as connection:
        validate_existing_schema(connection, script, schema)
    command.upgrade(config, "head")
    verify_schema_head(engine, script, head, schema)
    return head


def _restore_environment(previous: dict[str, str | None]) -> None:
    for name, value in previous.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


def migrate(target: str) -> str:
    load_dotenv()
    runtime_variable = "DATABASE_URL" if target == "app" else "TEST_DATABASE_URL"
    migration_variable = "MIGRATION_DATABASE_URL" if target == "app" else "TEST_MIGRATION_DATABASE_URL"
    runtime_database_url = os.environ.get(runtime_variable, "").strip()
    runtime_url = validate_database_url(runtime_database_url)
    expected_database = "cyberlab" if target == "app" else "cyberlab_test"
    if runtime_url.database != expected_database:
        raise DatabaseConfigurationError(
            f"{runtime_variable} must target the explicitly named {expected_database} database."
        )

    migration_database_url = os.environ.get(migration_variable, "").strip()
    if not migration_database_url:
        raise DatabaseConfigurationError(f"{migration_variable} is required for schema changes.")
    migration_url = validate_database_url(migration_database_url)
    if migration_url.database != expected_database:
        raise DatabaseConfigurationError(
            f"{migration_variable} must target the explicitly named {expected_database} database."
        )
    if not migration_url.username or migration_url.username == runtime_url.username:
        raise DatabaseConfigurationError("Database migrations require a role separate from the application runtime role.")

    previous = {
        name: os.environ.get(name)
        for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")
    }
    os.environ["MIGRATION_DATABASE_URL"] = migration_database_url
    os.environ["CYBERLAB_RUNTIME_ROLE"] = runtime_url.username or ""
    os.environ.pop("MIGRATION_SCHEMA", None)
    config = create_alembic_config()
    script = ScriptDirectory.from_config(config)
    engine = create_engine_for_url(migration_database_url, application_name=f"cyberlab-{target}-migration")
    try:
        if target == "app":
            with engine.connect() as connection:
                validate_runtime_role(connection, runtime_url.username or "", schema="public", check_database_owner=True)
                validate_existing_schema(connection, script, "public")
            return upgrade_schema(engine, config, script, "public")

        schema = f"m03_migration_{uuid4().hex}"
        with engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
        os.environ["MIGRATION_SCHEMA"] = schema
        try:
            return upgrade_schema(engine, config, script, schema)
        finally:
            with engine.begin() as connection:
                connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
    finally:
        engine.dispose()
        _restore_environment(previous)


def validate_revision_only(revision: str) -> str:
    """Check an existing revision against the local Alembic graph without connecting."""
    script = ScriptDirectory.from_config(create_alembic_config())
    return validate_revision_path(script, revision)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("app", "test"))
    parser.add_argument("--check-revision", metavar="REVISION", help="validate a revision against Alembic graph only")
    parser.add_argument("--verify-head", action="store_true", help="verify the application database is at Alembic head")
    args = parser.parse_args()
    try:
        if args.check_revision:
            if args.target or args.verify_head:
                parser.error("--check-revision cannot be combined with --target or --verify-head")
            head = validate_revision_only(args.check_revision)
            print(f"Revision has a supported path to Alembic head {head}.")
            return 0
        if args.verify_head:
            if args.target not in {None, "app"}:
                parser.error("--verify-head applies only to the application database")
            load_dotenv()
            migration_url = os.environ.get("MIGRATION_DATABASE_URL", "").strip()
            url = validate_database_url(migration_url)
            if url.database != "cyberlab":
                raise DatabaseConfigurationError("MIGRATION_DATABASE_URL must target cyberlab.")
            script = ScriptDirectory.from_config(create_alembic_config())
            head = get_supported_head(script)
            engine = create_engine_for_url(migration_url, application_name="cyberlab-migration-verify")
            try:
                verify_schema_head(engine, script, head)
            finally:
                engine.dispose()
            print(f"The cyberlab database is at the supported Alembic head {head}.")
            return 0
        if args.target not in {"app", "test"}:
            parser.error("--target app or --target test is required")
        head = migrate(args.target)
    except (CommandError, DatabaseConfigurationError, SQLAlchemyError, OSError, RevisionError, RuntimeError) as exc:
        print(f"Migration stopped: {exc}")
        return 1
    if args.target == "test":
        print(f"Alembic migration passed at head {head} in an isolated schema inside cyberlab_test; existing data was preserved.")
    else:
        print(f"Alembic schema validation/migration passed for cyberlab at head {head}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
