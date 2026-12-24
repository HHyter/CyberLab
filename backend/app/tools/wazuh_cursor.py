"""Guarded one-time Wazuh cursor initialization that skips existing history."""

from __future__ import annotations

import argparse
import os
import sys

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import sessionmaker

from ..core.config import load_dotenv
from ..database.engine import create_engine_for_url, validate_database_url
from ..integrations.wazuh import WazuhSettings, WazuhSFTPAlertSource
from ..services.security import (
    initialize_checkpoint_skipping_existing_history,
    is_empty_missing_source_checkpoint,
)
from ..workers.security_collector import ADVISORY_LOCK_KEY

MANAGER_KEY = "cyberlab-wazuh"


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize the production Wazuh cursor after skipping existing history.")
    parser.add_argument("--skip-existing-history", action="store_true", help="Confirm that existing Manager history is intentionally skipped.")
    parser.add_argument("--apply", action="store_true", help="Write the guarded one-time checkpoint baseline; default is read-only preflight.")
    args = parser.parse_args(argv)
    if not args.skip_existing_history:
        parser.error("--skip-existing-history is required to acknowledge the data-handling effect.")
    return args


def _guard_database(engine) -> tuple[int, str]:
    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        database, role, address, schema = connection.execute(
            text("SELECT current_database(), current_user, inet_server_addr()::text, current_schema()")
        ).one()
        if (
            database != "cyberlab"
            or role != "cyberlab_app"
            or schema != "public"
            or not (address.startswith("127.0.0.1") or address.startswith("::1"))
        ):
            raise RuntimeError("database_target_guard_failed")
        row = connection.execute(
            text(
                "SELECT source_generation, byte_offset, observed_file_size, source_status, error_code, "
                "gap_detected, initial_history_skipped, discard_until_newline, pending_line_start, "
                "pending_line_bytes, pending_line_digest FROM security_source_checkpoints "
                "WHERE manager_key = :manager_key"
            ),
            {"manager_key": MANAGER_KEY},
        ).one_or_none()
        alert_exists = connection.execute(
            text("SELECT EXISTS(SELECT 1 FROM security_alerts WHERE manager_key = :manager_key)"),
            {"manager_key": MANAGER_KEY},
        ).scalar_one()
        quarantine_exists = connection.execute(
            text("SELECT EXISTS(SELECT 1 FROM security_quarantine WHERE manager_key = :manager_key)"),
            {"manager_key": MANAGER_KEY},
        ).scalar_one()
        if row is None or alert_exists or quarantine_exists:
            raise RuntimeError("checkpoint_state_guard_failed")
        (
            generation,
            offset,
            observed_size,
            status,
            error,
            gap,
            history_skipped,
            discard_pending,
            pending_start,
            pending_bytes,
            pending_digest,
        ) = row
        if (
            not is_empty_missing_source_checkpoint(
                source_generation=generation,
                byte_offset=offset,
                observed_file_size=observed_size,
                source_status=status,
                error_code=error,
                gap_detected=gap,
                initial_history_skipped=history_skipped,
                discard_until_newline=discard_pending,
                pending_line_start=pending_start,
                pending_line_bytes=pending_bytes,
                pending_line_digest=pending_digest,
            )
        ):
            raise RuntimeError("checkpoint_state_guard_failed")
        return int(observed_size), str(role)


def acquire_collector_lock(engine: Engine) -> Connection | None:
    """Prevent the live Collector from racing the initial cursor baseline."""
    connection = engine.connect()
    try:
        acquired = bool(
            connection.execute(
                text("SELECT pg_try_advisory_lock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY}
            ).scalar_one()
        )
        connection.commit()
    except Exception:
        connection.close()
        raise
    if not acquired:
        connection.close()
        return None
    return connection


def release_collector_lock(connection: Connection) -> None:
    try:
        connection.execute(
            text("SELECT pg_advisory_unlock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY}
        )
        connection.commit()
    finally:
        connection.close()


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    load_dotenv()
    database_url = os.environ.get("DATABASE_URL", "").strip()
    try:
        url = validate_database_url(database_url)
        if url.database != "cyberlab" or url.username != "cyberlab_app":
            raise RuntimeError("database_url_guard_failed")
        engine = create_engine_for_url(database_url, application_name="cyberlab-wazuh-cursor-preflight")
    except Exception:
        print("WAZUH_CURSOR_BASELINE=BLOCKED reason=database_configuration", file=sys.stderr)
        return 2

    lock_connection = None
    try:
        if args.apply:
            lock_connection = acquire_collector_lock(engine)
            if lock_connection is None:
                print("WAZUH_CURSOR_BASELINE=BLOCKED reason=collector_lock_held", file=sys.stderr)
                return 5
        _guard_database(engine)
        settings = WazuhSettings.from_env()
        if settings.manager_key != MANAGER_KEY or settings.status != "configured_unverified":
            raise RuntimeError("wazuh_configuration_guard_failed")
        source_read = WazuhSFTPAlertSource(settings).read(None, 0)
        if (
            source_read.data
            or source_read.file_size <= 0
            or source_read.start_offset != source_read.file_size
            or not source_read.initial_history_skipped
            or source_read.source_generation.startswith("sftp-v3:source-not-created")
        ):
            raise RuntimeError("source_metadata_guard_failed")

        if not args.apply:
            print(
                "WAZUH_CURSOR_BASELINE=READY database=cyberlab/public runtime=cyberlab_app "
                f"existing_bytes_to_skip={source_read.file_size} apply=false"
            )
            return 0

        factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        with factory() as session:
            applied = initialize_checkpoint_skipping_existing_history(
                session,
                manager_key=MANAGER_KEY,
                source_generation=source_read.source_generation,
                file_size=source_read.file_size,
            )
        if not applied:
            print("WAZUH_CURSOR_BASELINE=BLOCKED reason=checkpoint_changed_or_not_empty", file=sys.stderr)
            return 3
        print(
            "WAZUH_CURSOR_BASELINE=APPLIED database=cyberlab/public runtime=cyberlab_app "
            f"existing_bytes_skipped={source_read.file_size} initial_history_skipped=true"
        )
        return 0
    except Exception:
        print("WAZUH_CURSOR_BASELINE=BLOCKED reason=source_or_state_guard_failed", file=sys.stderr)
        return 4
    finally:
        if lock_connection is not None:
            release_collector_lock(lock_connection)
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
