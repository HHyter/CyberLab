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
from ..integrations.wazuh import ReadOnlyAlertSource, WazuhSettings, WazuhSFTPAlertSource
from ..services.security import (
    initialize_checkpoint_skipping_existing_history,
    is_empty_missing_source_checkpoint,
    rebaseline_gap_checkpoint_at_eof,
    rebaseline_unavailable_checkpoint_at_eof,
)
from ..workers.security_collector import ADVISORY_LOCK_KEY

MANAGER_KEY = "cyberlab-wazuh"


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize the production Wazuh cursor after skipping existing history."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--skip-existing-history",
        action="store_true",
        help="Confirm that existing Manager history is intentionally skipped on an empty initial state.",
    )
    mode.add_argument(
        "--rebaseline-after-gap",
        action="store_true",
        help="Prepare a separate EOF rebaseline that preserves existing alerts and quarantine rows.",
    )
    mode.add_argument(
        "--rebaseline-after-source-unavailable",
        action="store_true",
        help="Skip history accumulated during a source outage while preserving existing alerts and quarantine rows.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the guarded one-time checkpoint baseline; default is read-only preflight.",
    )
    args = parser.parse_args(argv)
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
        if not is_empty_missing_source_checkpoint(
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
        ):
            raise RuntimeError("checkpoint_state_guard_failed")
        return int(observed_size), str(role)


def _guard_gap_database(engine) -> tuple[str, int, int, int]:
    """Allow only a non-empty, explicitly history-skipped gap checkpoint."""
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
                "SELECT source_generation, byte_offset, source_status, gap_detected, initial_history_skipped, "
                "discard_until_newline, pending_line_start, pending_line_bytes, pending_line_digest "
                "FROM security_source_checkpoints WHERE manager_key = :manager_key"
            ),
            {"manager_key": MANAGER_KEY},
        ).one_or_none()
        if row is None:
            raise RuntimeError("gap_checkpoint_guard_failed")
        generation, offset, status, gap, history_skipped, discard, pending_start, pending_bytes, pending_digest = row
        if (
            generation in {None, ""}
            or int(offset) < 0
            or status != "gap"
            or not gap
            or not history_skipped
            or discard
            or pending_start is not None
            or int(pending_bytes) != 0
            or pending_digest is not None
        ):
            raise RuntimeError("gap_checkpoint_guard_failed")
        alerts = int(
            connection.execute(
                text("SELECT count(*) FROM security_alerts WHERE manager_key = :manager_key"),
                {"manager_key": MANAGER_KEY},
            ).scalar_one()
        )
        quarantine = int(
            connection.execute(
                text("SELECT count(*) FROM security_quarantine WHERE manager_key = :manager_key"),
                {"manager_key": MANAGER_KEY},
            ).scalar_one()
        )
        return str(generation), int(offset), alerts, quarantine


def _guard_unavailable_database(engine) -> tuple[str, int, int, int, int]:
    """Accept only a clean degraded checkpoint caused by source unavailability."""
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
        if row is None:
            raise RuntimeError("source_unavailable_checkpoint_guard_failed")
        (
            generation,
            offset,
            observed_size,
            status,
            error,
            gap,
            skipped,
            discard,
            pending_start,
            pending_bytes,
            digest,
        ) = row
        if (
            generation in {None, ""}
            or int(offset) < 0
            or observed_size is None
            or int(observed_size) < int(offset)
            or status != "degraded"
            or error != "source_unavailable"
            or gap
            or not skipped
            or discard
            or pending_start is not None
            or int(pending_bytes) != 0
            or digest is not None
        ):
            raise RuntimeError("source_unavailable_checkpoint_guard_failed")
        alerts = int(
            connection.execute(
                text("SELECT count(*) FROM security_alerts WHERE manager_key = :manager_key"),
                {"manager_key": MANAGER_KEY},
            ).scalar_one()
        )
        quarantine = int(
            connection.execute(
                text("SELECT count(*) FROM security_quarantine WHERE manager_key = :manager_key"),
                {"manager_key": MANAGER_KEY},
            ).scalar_one()
        )
        return str(generation), int(offset), int(observed_size), alerts, quarantine


def _read_stable_eof(source: ReadOnlyAlertSource):
    """Require two matching metadata-only reads before an EOF rebaseline."""
    first = source.read(None, 0)
    second = source.read(None, 0)
    generation_prefix = "sftp-v3:first-line-sha256:"
    for item in (first, second):
        digest = item.source_generation.removeprefix(generation_prefix)
        if (
            item.data
            or item.gap_detected
            or item.file_size <= 0
            or item.start_offset != item.file_size
            or not item.initial_history_skipped
            or not item.source_generation.startswith(generation_prefix)
            or len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest)
        ):
            raise RuntimeError("source_metadata_guard_failed")
    if first.source_generation != second.source_generation or first.file_size != second.file_size:
        raise RuntimeError("source_not_stable")
    return second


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
        connection.execute(text("SELECT pg_advisory_unlock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY})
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
        if args.apply or args.rebaseline_after_source_unavailable:
            lock_connection = acquire_collector_lock(engine)
            if lock_connection is None:
                print("WAZUH_CURSOR_BASELINE=BLOCKED reason=collector_lock_held", file=sys.stderr)
                return 5
        settings = WazuhSettings.from_env()
        if settings.manager_key != MANAGER_KEY or settings.status != "configured_unverified":
            raise RuntimeError("wazuh_configuration_guard_failed")
        source = WazuhSFTPAlertSource(settings)

        if args.rebaseline_after_gap:
            expected_generation, expected_offset, alert_count, quarantine_count = _guard_gap_database(engine)
            source_read = _read_stable_eof(source)
            if not args.apply:
                print(
                    "WAZUH_CURSOR_GAP_REBASELINE=READY database=cyberlab/public runtime=cyberlab_app "
                    f"alerts_preserved={alert_count} quarantine_preserved={quarantine_count} "
                    f"bytes_skipped_to_eof={source_read.file_size} apply=false"
                )
                return 0

            factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
            with factory() as session:
                applied = rebaseline_gap_checkpoint_at_eof(
                    session,
                    manager_key=MANAGER_KEY,
                    expected_generation=expected_generation,
                    expected_offset=expected_offset,
                    source_generation=source_read.source_generation,
                    file_size=source_read.file_size,
                )
            if not applied:
                print("WAZUH_CURSOR_GAP_REBASELINE=BLOCKED reason=checkpoint_changed_or_guard_failed", file=sys.stderr)
                return 3
            print(
                "WAZUH_CURSOR_GAP_REBASELINE=APPLIED database=cyberlab/public runtime=cyberlab_app "
                f"alerts_preserved={alert_count} quarantine_preserved={quarantine_count} "
                f"bytes_skipped_to_eof={source_read.file_size}"
            )
            return 0

        if args.rebaseline_after_source_unavailable:
            (
                expected_generation,
                expected_offset,
                expected_observed_size,
                alert_count,
                quarantine_count,
            ) = _guard_unavailable_database(engine)
            source_read = _read_stable_eof(source)
            if not args.apply:
                print(
                    "WAZUH_CURSOR_UNAVAILABLE_REBASELINE=READY database=cyberlab/public runtime=cyberlab_app "
                    f"alerts_preserved={alert_count} quarantine_preserved={quarantine_count} "
                    f"bytes_skipped_to_eof={source_read.file_size} advisory_lock=acquired apply=false"
                )
                return 0

            factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
            with factory() as session:
                applied = rebaseline_unavailable_checkpoint_at_eof(
                    session,
                    manager_key=MANAGER_KEY,
                    expected_generation=expected_generation,
                    expected_offset=expected_offset,
                    expected_observed_file_size=expected_observed_size,
                    expected_alert_count=alert_count,
                    expected_quarantine_count=quarantine_count,
                    source_generation=source_read.source_generation,
                    file_size=source_read.file_size,
                )
            if not applied:
                print(
                    "WAZUH_CURSOR_UNAVAILABLE_REBASELINE=BLOCKED reason=checkpoint_or_data_changed_or_guard_failed",
                    file=sys.stderr,
                )
                return 3
            print(
                "WAZUH_CURSOR_UNAVAILABLE_REBASELINE=APPLIED database=cyberlab/public runtime=cyberlab_app "
                f"alerts_preserved={alert_count} quarantine_preserved={quarantine_count} "
                f"bytes_skipped_to_eof={source_read.file_size}"
            )
            return 0

        _guard_database(engine)
        source_read = source.read(None, 0)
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
