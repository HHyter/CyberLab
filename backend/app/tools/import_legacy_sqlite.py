"""Explicit, read-only SQLite to PostgreSQL importer for legacy MVP records."""

import argparse
import hashlib
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from ..core.config import load_dotenv
from ..database.engine import create_engine_for_url
from ..models.legacy import LegacyAlert, LegacyAuditLog, LegacyImportBatch, LegacyVM

EXPECTED_COLUMNS = {
    "vms": {
        "id", "name", "hypervisor", "os", "role", "state", "cpu", "memory_gb",
        "ip_address", "ref", "network", "updated_at",
    },
    "alerts": {
        "id", "source_key", "source", "agent", "rule_id", "level", "description",
        "source_ip", "created_at", "status",
    },
    "audit_logs": {"id", "actor", "action", "target", "detail", "created_at"},
}
IMPORT_TARGETS = {"legacy_vms", "legacy_alerts", "legacy_audit_logs"}


class LegacyImportError(ValueError):
    """Raised when a legacy source cannot be imported without data loss."""


def _parse_timestamp(value: object, table: str, column: str) -> None:
    if not isinstance(value, str):
        raise LegacyImportError(f"{table}.{column} contains a non-text timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise LegacyImportError(f"{table}.{column} contains an unsupported timestamp.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise LegacyImportError(f"{table}.{column} must include a timezone offset.")


def read_legacy_source(path: Path) -> tuple[str, dict[str, list[dict]], dict[str, int]]:
    """Open the source in SQLite read-only mode and preserve mapped values exactly."""
    resolved = path.resolve(strict=True)
    if not resolved.is_file():
        raise LegacyImportError("The source must be a regular SQLite file.")
    with resolved.open("rb") as source_file:
        digest = hashlib.file_digest(source_file, "sha256").hexdigest()
    uri = resolved.as_uri() + "?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = ON")
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        missing_tables = set(EXPECTED_COLUMNS) - names
        if missing_tables:
            raise LegacyImportError("The source is missing one or more required legacy tables.")

        records: dict[str, list[dict]] = {}
        counts: dict[str, int] = {}
        for table, expected_columns in EXPECTED_COLUMNS.items():
            actual_columns = {row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')}
            if actual_columns != expected_columns:
                raise LegacyImportError(f"The {table} schema differs from the reviewed legacy layout.")
            rows = [dict(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY id')]
            for row in rows:
                time_columns = ["updated_at"] if table == "vms" else ["created_at"]
                for column in time_columns:
                    _parse_timestamp(row[column], table, column)
            records[table] = rows
            counts[table] = len(rows)
        foreign_keys = sum(
            len(list(connection.execute(f'PRAGMA foreign_key_list("{table}")')))
            for table in EXPECTED_COLUMNS
        )
        if foreign_keys:
            raise LegacyImportError("The source has unexpected foreign keys; migration mapping needs review.")
        return digest, records, counts
    except sqlite3.Error as exc:
        raise LegacyImportError("The SQLite source could not be read safely.") from exc
    finally:
        if "connection" in locals():
            connection.close()


def import_to_test_database(source: Path, database_url: str) -> dict[str, int]:
    """Import once into an explicitly named PostgreSQL test database."""
    url = make_url(database_url)
    if url.drivername != "postgresql+psycopg" or url.database != "cyberlab_test":
        raise LegacyImportError("Import writes are restricted to the dedicated cyberlab_test database.")

    source_hash, records, counts = read_legacy_source(source)
    engine = create_engine_for_url(database_url, application_name="cyberlab-legacy-import-test")
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        inspector = inspect(engine)
        if not inspector.has_table("legacy_import_batches"):
            raise LegacyImportError("Apply Alembic migrations to the PostgreSQL test database first.")
        with factory.begin() as db:
            previous = db.query(LegacyImportBatch).filter_by(source_sha256=source_hash).one_or_none()
            if previous is not None:
                raise LegacyImportError("This SQLite source fingerprint was already imported.")
            if any(db.query(model).limit(1).first() for model in (LegacyVM, LegacyAlert, LegacyAuditLog)):
                raise LegacyImportError("Legacy target tables are not empty; refusing to combine datasets.")

            db.bulk_insert_mappings(LegacyVM, records["vms"])
            db.bulk_insert_mappings(LegacyAlert, records["alerts"])
            db.bulk_insert_mappings(LegacyAuditLog, records["audit_logs"])
            for table in ("legacy_alerts", "legacy_audit_logs"):
                db.execute(
                    text(
                        "SELECT setval(pg_get_serial_sequence(:table_name, 'id'), "
                        "COALESCE((SELECT MAX(id) FROM " + table + "), 1), "
                        "EXISTS (SELECT 1 FROM " + table + "))"
                    ),
                    {"table_name": table},
                )
            db.add(LegacyImportBatch(source_sha256=source_hash, row_counts=counts))
        return counts
    except SQLAlchemyError as exc:
        raise LegacyImportError("The PostgreSQL test import failed and was rolled back.") from exc
    finally:
        engine.dispose()


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="SQLite file to inspect; opened read-only")
    parser.add_argument("--apply", action="store_true", help="write to a PostgreSQL database ending in _test")
    args = parser.parse_args()
    try:
        digest, _records, counts = read_legacy_source(args.source)
        if args.apply:
            target = os.environ.get("TEST_DATABASE_URL", "").strip()
            if not target:
                raise LegacyImportError("Set TEST_DATABASE_URL to the dedicated PostgreSQL test database.")
            counts = import_to_test_database(args.source, target)
            print("Test import completed. Counts:", json.dumps(counts, sort_keys=True))
        else:
            print("Dry run only. Counts:", json.dumps(counts, sort_keys=True))
            print("Source fingerprint:", digest)
            print("No database was changed. Use --apply only with a copied source and *_test database.")
        return 0
    except (OSError, LegacyImportError) as exc:
        print(f"Import stopped: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
