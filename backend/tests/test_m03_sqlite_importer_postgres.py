"""Legacy SQLite import regression checks in disposable cyberlab_test schemas."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, text
from sqlalchemy.engine import make_url

from app.core.config import load_dotenv
from app.database.engine import create_engine_for_url
from app.tools.import_legacy_sqlite import LegacyImportError, import_to_test_database, read_legacy_source

load_dotenv()
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "").strip()
TEST_MIGRATION_DATABASE_URL = os.environ.get("TEST_MIGRATION_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL or not TEST_MIGRATION_DATABASE_URL:
    pytest.fail("TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are required; SQLite import tests must not be skipped.")
TEST_URL = make_url(TEST_DATABASE_URL)
MIGRATION_URL = make_url(TEST_MIGRATION_DATABASE_URL)
if TEST_URL.database != "cyberlab_test" or MIGRATION_URL.database != "cyberlab_test":
    pytest.fail("SQLite import tests may write only to the dedicated cyberlab_test database.")
if TEST_URL.username == MIGRATION_URL.username:
    pytest.fail("SQLite import tests require separate runtime and migration roles.")

TIMESTAMP = "2026-12-18T10:00:00+07:00"


@pytest.fixture
def import_schema(monkeypatch: pytest.MonkeyPatch) -> Generator[str, None, None]:
    backend = Path(__file__).resolve().parents[1]
    schema = f"m03_test_{uuid4().hex}"
    migration_engine = create_engine_for_url(TEST_MIGRATION_DATABASE_URL, application_name="cyberlab-m03-import-test-migration")
    with migration_engine.connect() as connection:
        database, is_superuser = connection.execute(
            text("SELECT current_database(), rolsuper FROM pg_roles WHERE rolname = current_user")
        ).one()
        if database != "cyberlab_test" or is_superuser:
            pytest.fail("SQLite import tests require the dedicated non-superuser migration role.")
    with migration_engine.begin() as connection:
        connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')

    monkeypatch.setenv("MIGRATION_DATABASE_URL", TEST_MIGRATION_DATABASE_URL)
    monkeypatch.setenv("MIGRATION_SCHEMA", schema)
    monkeypatch.setenv("CYBERLAB_RUNTIME_ROLE", TEST_URL.username or "")
    config = Config(str(backend / "migrations" / "alembic.ini"))
    config.set_main_option("script_location", str(backend / "migrations"))
    try:
        command.upgrade(config, "head")
        yield schema
    finally:
        with migration_engine.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        migration_engine.dispose()


def schema_engine(schema: str):
    engine = create_engine_for_url(TEST_DATABASE_URL, application_name="cyberlab-m03-import-test-readback")

    @event.listens_for(engine, "connect")
    def set_test_schema(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute(f'SET search_path TO "{schema}"')
            dbapi_connection.commit()
        finally:
            cursor.close()

    return engine


def create_source(
    path: Path,
    *,
    vms: tuple[tuple[object, ...], ...] = (),
    alerts: tuple[tuple[object, ...], ...] = (),
    audits: tuple[tuple[object, ...], ...] = (),
    constraints: bool = True,
) -> None:
    primary = " PRIMARY KEY" if constraints else ""
    source_key_unique = " UNIQUE" if constraints else ""
    with sqlite3.connect(path) as connection:
        connection.executescript(
            f"""
            CREATE TABLE vms (
                id TEXT NOT NULL{primary}, name TEXT NOT NULL, hypervisor TEXT NOT NULL,
                os TEXT NOT NULL, role TEXT NOT NULL, state TEXT NOT NULL, cpu INTEGER NOT NULL,
                memory_gb INTEGER NOT NULL, ip_address TEXT NOT NULL, ref TEXT NOT NULL,
                network TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE alerts (
                id INTEGER NOT NULL{primary}, source_key TEXT{source_key_unique}, source TEXT NOT NULL,
                agent TEXT NOT NULL, rule_id TEXT NOT NULL, level INTEGER NOT NULL,
                description TEXT NOT NULL, source_ip TEXT NOT NULL, created_at TEXT NOT NULL,
                status TEXT NOT NULL
            );
            CREATE TABLE audit_logs (
                id INTEGER NOT NULL{primary}, actor TEXT NOT NULL, action TEXT NOT NULL,
                target TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL
            );
            """
        )
        connection.executemany("INSERT INTO vms VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", vms)
        connection.executemany("INSERT INTO alerts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", alerts)
        connection.executemany("INSERT INTO audit_logs VALUES (?, ?, ?, ?, ?, ?)", audits)


def vm_record(vm_id: str = "vm-copy-1", updated_at: str = TIMESTAMP) -> tuple[object, ...]:
    return (vm_id, "Copied legacy VM", "VMware", "Linux", "test", "unknown", 2, 4, "", "", "", updated_at)


def alert_record(alert_id: int = 11, source_key: str | None = "alert-copy-1") -> tuple[object, ...]:
    return (alert_id, source_key, "Wazuh", "agent-1", "5710", 7, "Copied alert", "192.0.2.10", TIMESTAMP, "open")


def audit_record(audit_id: int = 21) -> tuple[object, ...]:
    return (audit_id, "admin", "users.update", "user-2", "Copied audit detail", TIMESTAMP)


def table_counts(engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {
            table: connection.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one()
            for table in ("legacy_vms", "legacy_alerts", "legacy_audit_logs", "legacy_import_batches")
        }


def test_import_preserves_all_records_and_timestamp_values(
    tmp_path: Path, import_schema: str
) -> None:
    source = tmp_path / "copied-legacy.sqlite3"
    create_source(
        source,
        vms=(vm_record(),),
        alerts=(alert_record(),),
        audits=(audit_record(),),
    )
    source_before = source.read_bytes()
    engine = schema_engine(import_schema)
    try:
        counts = import_to_test_database(source, TEST_MIGRATION_DATABASE_URL, target_schema=import_schema)
        assert counts == {"vms": 1, "alerts": 1, "audit_logs": 1}
        with engine.connect() as connection:
            vm = connection.execute(text("SELECT id, name, state, updated_at FROM legacy_vms")).one()
            alert = connection.execute(text("SELECT id, source_key, description, created_at FROM legacy_alerts")).one()
            audit = connection.execute(text("SELECT id, actor, action, detail, created_at FROM legacy_audit_logs")).one()
            batch = connection.execute(text("SELECT row_counts FROM legacy_import_batches")).scalar_one()
        assert vm == ("vm-copy-1", "Copied legacy VM", "unknown", TIMESTAMP)
        assert alert == (11, "alert-copy-1", "Copied alert", TIMESTAMP)
        assert audit == (21, "admin", "users.update", "Copied audit detail", TIMESTAMP)
        assert batch == {"vms": 1, "alerts": 1, "audit_logs": 1}
        assert source.read_bytes() == source_before

        with pytest.raises(LegacyImportError, match="already imported"):
            import_to_test_database(source, TEST_MIGRATION_DATABASE_URL, target_schema=import_schema)
        assert table_counts(engine) == {
            "legacy_vms": 1,
            "legacy_alerts": 1,
            "legacy_audit_logs": 1,
            "legacy_import_batches": 1,
        }
    finally:
        engine.dispose()


def test_duplicate_records_roll_back_every_target_table(tmp_path: Path, import_schema: str) -> None:
    source = tmp_path / "duplicate-legacy.sqlite3"
    create_source(
        source,
        vms=(vm_record(),),
        alerts=(alert_record(12, None), alert_record(12, None)),
        audits=(audit_record(),),
        constraints=False,
    )
    engine = schema_engine(import_schema)
    try:
        with pytest.raises(LegacyImportError, match="rolled back"):
            import_to_test_database(source, TEST_MIGRATION_DATABASE_URL, target_schema=import_schema)
        assert table_counts(engine) == {
            "legacy_vms": 0,
            "legacy_alerts": 0,
            "legacy_audit_logs": 0,
            "legacy_import_batches": 0,
        }
    finally:
        engine.dispose()


def test_malformed_timestamp_is_rejected_before_any_target_write(tmp_path: Path, import_schema: str) -> None:
    source = tmp_path / "malformed-timestamp.sqlite3"
    create_source(source, vms=(vm_record(updated_at="2026-12-18 10:00:00"),))
    source_before = source.read_bytes()
    engine = schema_engine(import_schema)
    try:
        with pytest.raises(LegacyImportError, match="timezone offset"):
            import_to_test_database(source, TEST_MIGRATION_DATABASE_URL, target_schema=import_schema)
        assert table_counts(engine) == {
            "legacy_vms": 0,
            "legacy_alerts": 0,
            "legacy_audit_logs": 0,
            "legacy_import_batches": 0,
        }
        assert source.read_bytes() == source_before
    finally:
        engine.dispose()


def test_unrecognized_source_schema_and_foreign_keys_are_rejected(tmp_path: Path) -> None:
    extra_column_source = tmp_path / "extra-column.sqlite3"
    create_source(extra_column_source)
    with sqlite3.connect(extra_column_source) as connection:
        connection.execute("ALTER TABLE vms ADD COLUMN unexpected TEXT")
    with pytest.raises(LegacyImportError, match="schema differs"):
        read_legacy_source(extra_column_source)

    foreign_key_source = tmp_path / "foreign-key.sqlite3"
    with sqlite3.connect(foreign_key_source) as connection:
        connection.executescript(
            """
            CREATE TABLE parent (id INTEGER PRIMARY KEY);
            CREATE TABLE vms (id TEXT NOT NULL, name TEXT NOT NULL, hypervisor TEXT NOT NULL,
                os TEXT NOT NULL, role TEXT NOT NULL, state TEXT NOT NULL, cpu INTEGER NOT NULL,
                memory_gb INTEGER NOT NULL, ip_address TEXT NOT NULL, ref TEXT NOT NULL,
                network TEXT NOT NULL, updated_at TEXT NOT NULL, parent_id INTEGER REFERENCES parent(id));
            CREATE TABLE alerts (id INTEGER PRIMARY KEY, source_key TEXT, source TEXT NOT NULL,
                agent TEXT NOT NULL, rule_id TEXT NOT NULL, level INTEGER NOT NULL,
                description TEXT NOT NULL, source_ip TEXT NOT NULL, created_at TEXT NOT NULL,
                status TEXT NOT NULL);
            CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL,
                target TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL);
            """
        )
    with pytest.raises(LegacyImportError, match="schema differs"):
        read_legacy_source(foreign_key_source)


def test_import_rejects_non_isolated_schema_name(tmp_path: Path) -> None:
    source = tmp_path / "safe-copy.sqlite3"
    create_source(source)
    with pytest.raises(LegacyImportError, match="isolated test schema"):
        import_to_test_database(source, TEST_MIGRATION_DATABASE_URL, target_schema='public"; DROP SCHEMA public CASCADE; --')
