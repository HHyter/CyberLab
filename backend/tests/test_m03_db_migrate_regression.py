"""Regression coverage for graph-based PostgreSQL hardening migrations."""

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import uuid4

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text
from sqlalchemy.engine import make_url

from app.core.config import load_dotenv
from app.database.engine import DatabaseConfigurationError, create_engine_for_url
from app.tools.db_migrate import (
    create_alembic_config,
    get_supported_head,
    upgrade_schema,
    validate_existing_schema,
    validate_revision_path,
    validate_runtime_role,
)

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL or not TEST_MIGRATION_DATABASE_URL:
    raise RuntimeError("Both PostgreSQL test URLs are required; regression tests must not be skipped.")
RUNTIME_URL = make_url(TEST_DATABASE_URL)
MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if RUNTIME_URL.database != "cyberlab_test" or MIGRATION_URL.database != "cyberlab_test":
    raise RuntimeError("Migration regression tests may only connect to cyberlab_test.")
if not RUNTIME_URL.username or MIGRATION_URL.username == RUNTIME_URL.username:
    raise RuntimeError("Migration regression tests require distinct runtime and migration roles.")


@contextmanager
def isolated_schema(engine: Engine) -> Iterator[str]:
    schema = f"m03_test_{uuid4().hex}"
    previous = {
        name: os.environ.get(name)
        for name in ("MIGRATION_DATABASE_URL", "MIGRATION_SCHEMA", "CYBERLAB_RUNTIME_ROLE")
    }
    with engine.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
    os.environ["MIGRATION_DATABASE_URL"] = TEST_MIGRATION_DATABASE_URL
    os.environ["MIGRATION_SCHEMA"] = schema
    os.environ["CYBERLAB_RUNTIME_ROLE"] = RUNTIME_URL.username or ""
    try:
        yield schema
    finally:
        with engine.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


@pytest.fixture(scope="module")
def migration_engine() -> Iterator[Engine]:
    engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m03-regression")
    with engine.connect() as connection:
        database, is_superuser = connection.execute(
            text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")
        ).one()
    if database != "cyberlab_test" or is_superuser:
        engine.dispose()
        raise AssertionError("Regression tests require the non-superuser migration role on cyberlab_test.")
    yield engine
    engine.dispose()


@pytest.fixture(scope="module")
def script() -> ScriptDirectory:
    return ScriptDirectory.from_config(create_alembic_config())


def _revision(engine: Engine, schema: str) -> list[str]:
    with engine.connect() as connection:
        return list(connection.execute(text(f'SELECT version_num FROM "{schema}".alembic_version')).scalars())


def test_empty_schema_initializes_to_graph_head(migration_engine: Engine, script: ScriptDirectory) -> None:
    with isolated_schema(migration_engine) as schema:
        with migration_engine.connect() as connection:
            assert validate_existing_schema(connection, script, schema) is None
        head = upgrade_schema(migration_engine, create_alembic_config(), script, schema)
        assert _revision(migration_engine, schema) == [head]


def test_revision_20261217_01_upgrades_to_head_and_preserves_data(
    migration_engine: Engine, script: ScriptDirectory
) -> None:
    with isolated_schema(migration_engine) as schema:
        config = create_alembic_config()
        command.upgrade(config, "20261217_01")
        with migration_engine.begin() as connection:
            connection.execute(
                text(
                    f'INSERT INTO "{schema}".legacy_vms '
                    "(id, name, hypervisor, os, role, state, updated_at) "
                    "VALUES ('preserve-me', 'preserved', 'test', 'test', 'test', 'unknown', '2026-12-17T00:00:00Z')"
                )
            )
            assert validate_existing_schema(connection, script, schema) == "20261217_01"

        head = upgrade_schema(migration_engine, config, script, schema)
        with migration_engine.connect() as connection:
            preserved = connection.execute(
                text(f'SELECT name FROM "{schema}".legacy_vms WHERE id = :id'), {"id": "preserve-me"}
            ).scalar_one()
        assert preserved == "preserved"
        assert _revision(migration_engine, schema) == [head]


def test_existing_head_is_idempotent(migration_engine: Engine, script: ScriptDirectory) -> None:
    with isolated_schema(migration_engine) as schema:
        config = create_alembic_config()
        head = upgrade_schema(migration_engine, config, script, schema)
        before = _revision(migration_engine, schema)
        assert upgrade_schema(migration_engine, config, script, schema) == head
        assert _revision(migration_engine, schema) == before == [head]


def test_unknown_revision_is_rejected(migration_engine: Engine, script: ScriptDirectory) -> None:
    with isolated_schema(migration_engine) as schema:
        upgrade_schema(migration_engine, create_alembic_config(), script, schema)
        with migration_engine.begin() as connection:
            connection.execute(text(f'UPDATE "{schema}".alembic_version SET version_num = :revision'), {"revision": "unknown_999"})
            with pytest.raises(DatabaseConfigurationError, match="unknown revision"):
                validate_existing_schema(connection, script, schema)


def test_unrecognized_schema_is_rejected(migration_engine: Engine, script: ScriptDirectory) -> None:
    with isolated_schema(migration_engine) as schema:
        with migration_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE TABLE "{schema}".unrelated_records (id integer primary key)')
            with pytest.raises(DatabaseConfigurationError, match="unrecognized or incompatible schema"):
                validate_existing_schema(connection, script, schema)


def test_missing_runtime_role_rejects_privilege_revision_without_advancing(
    migration_engine: Engine,
) -> None:
    with isolated_schema(migration_engine) as schema:
        config = create_alembic_config()
        command.upgrade(config, "20261217_01")
        os.environ["CYBERLAB_RUNTIME_ROLE"] = f"missing_{uuid4().hex}"
        with pytest.raises(RuntimeError, match="does not exist"):
            command.upgrade(config, "head")
        assert _revision(migration_engine, schema) == ["20261217_01"]


def test_runtime_effective_privileges_are_least_privilege(migration_engine: Engine, script: ScriptDirectory) -> None:
    with isolated_schema(migration_engine) as schema:
        head = upgrade_schema(migration_engine, create_alembic_config(), script, schema)
        with migration_engine.connect() as connection:
            validate_runtime_role(connection, RUNTIME_URL.username or "", schema=schema)
            schema_state = connection.execute(
                text(
                    "SELECT has_schema_privilege(:role, :schema, 'USAGE'), "
                    "has_schema_privilege(:role, :schema, 'CREATE'), "
                    "has_table_privilege(:role, :audit_table, 'SELECT'), "
                    "has_table_privilege(:role, :audit_table, 'INSERT'), "
                    "has_table_privilege(:role, :audit_table, 'UPDATE'), "
                    "has_table_privilege(:role, :audit_table, 'DELETE'), "
                    "has_table_privilege(:role, :version_table, 'SELECT'), "
                    "has_table_privilege(:role, :version_table, 'UPDATE')"
                ),
                {
                    "role": RUNTIME_URL.username,
                    "schema": schema,
                    "audit_table": f"{schema}.audit_logs",
                    "version_table": f"{schema}.alembic_version",
                },
            ).one()
            owner = connection.execute(
                text("SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = :schema"),
                {"schema": schema},
            ).scalar_one()
            version_owner = connection.execute(
                text(
                    "SELECT pg_get_userbyid(relowner) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                    "WHERE n.nspname=:schema AND c.relname='alembic_version'"
                ),
                {"schema": schema},
            ).scalar_one()
        assert schema_state == (True, False, True, True, False, False, False, False)
        assert owner == MIGRATION_URL.username
        assert version_owner == MIGRATION_URL.username
        assert _revision(migration_engine, schema) == [head]

        expected = {
            "roles": {"SELECT"},
            "permissions": {"SELECT"},
            "role_permissions": {"SELECT", "INSERT", "DELETE"},
            "users": {"SELECT", "INSERT", "UPDATE"},
            "sessions": {"SELECT", "INSERT", "UPDATE", "DELETE"},
            "audit_logs": {"SELECT", "INSERT"},
            "legacy_vms": {"SELECT", "UPDATE"},
            "legacy_alerts": {"SELECT", "INSERT", "UPDATE"},
            "legacy_audit_logs": {"SELECT", "INSERT"},
            "legacy_import_batches": {"SELECT", "INSERT"},
            "alembic_version": set(),
        }
        with migration_engine.connect() as connection:
            for table, allowed in expected.items():
                for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"):
                    effective = connection.execute(
                        text("SELECT has_table_privilege(:role, :relation, :privilege)"),
                        {
                            "role": RUNTIME_URL.username,
                            "relation": f"{schema}.{table}",
                            "privilege": privilege,
                        },
                    ).scalar_one()
                    assert effective is (privilege in allowed), f"unexpected {privilege} on {table}"

            sequence = connection.execute(
                text(
                    "SELECT n.nspname || '.' || c.relname FROM pg_class c "
                    "JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = :schema AND c.relkind = 'S' LIMIT 1"
                ),
                {"schema": schema},
            ).scalar_one()
            sequence_rights = tuple(
                connection.execute(
                    text("SELECT has_sequence_privilege(:role, :sequence, :privilege)"),
                    {"role": RUNTIME_URL.username, "sequence": sequence, "privilege": privilege},
                ).scalar_one()
                for privilege in ("USAGE", "SELECT", "UPDATE")
            )
            inherited_defaults = connection.execute(
                text(
                    "SELECT count(*) FROM pg_default_acl d "
                    "JOIN pg_roles owner ON owner.oid = d.defaclrole "
                    "CROSS JOIN LATERAL aclexplode(d.defaclacl) acl "
                    "LEFT JOIN pg_roles grantee ON grantee.oid = acl.grantee "
                    "WHERE owner.rolname = current_user AND (acl.grantee = 0 OR grantee.rolname = :runtime_role)"
                ),
                {"runtime_role": RUNTIME_URL.username},
            ).scalar_one()
        assert sequence_rights == (True, False, False)
        assert inherited_defaults == 0


def test_unsupported_branch_graph_is_rejected(tmp_path: Path) -> None:
    versions = tmp_path / "versions"
    versions.mkdir()
    revisions = {"root": None, "left": "root", "right": "root"}
    for name, parent in revisions.items():
        (versions / f"{name}.py").write_text(
            f"revision = {name!r}\ndown_revision = {parent!r}\nbranch_labels = None\ndepends_on = None\n"
            "def upgrade(): pass\ndef downgrade(): pass\n",
            encoding="utf-8",
        )
    branched = ScriptDirectory(dir=str(tmp_path))
    with pytest.raises(DatabaseConfigurationError, match="multiple heads"):
        get_supported_head(branched)


def test_unknown_revision_path_is_rejected(script: ScriptDirectory) -> None:
    with pytest.raises(DatabaseConfigurationError, match="unknown revision"):
        validate_revision_path(script, "not_a_revision")
