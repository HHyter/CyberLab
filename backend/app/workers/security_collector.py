"""Single-process, bounded Wazuh collector with a durable PostgreSQL cursor."""

from __future__ import annotations

import asyncio
import logging
import os
import random
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from ..integrations.wazuh import (
    MAX_ALERT_LINE_BYTES,
    AgentObservation,
    ReadOnlyAlertSource,
    WazuhManagerAPI,
    WazuhSettings,
    WazuhSFTPAlertSource,
    WazuhSourceError,
    parse_json_lines,
)
from ..models.security import SecurityCheckpoint
from ..repositories import security as repository
from ..services.security import (
    persist_collector_batch,
    persist_initial_checkpoint,
    persist_source_generation_gap,
    sync_agents,
)

logger = logging.getLogger("cyberlab.security_collector")
ADVISORY_LOCK_KEY = 773043850035


class AgentStatusAPI(Protocol):
    def list_agents(self) -> list[AgentObservation]: ...


class _CheckpointSnapshot:
    def __init__(self, checkpoint: SecurityCheckpoint | None) -> None:
        self.generation = checkpoint.source_generation if checkpoint else None
        self.offset = checkpoint.byte_offset if checkpoint else 0
        self.source_status = checkpoint.source_status if checkpoint else "unknown"
        self.gap_detected = checkpoint.gap_detected if checkpoint else False
        self.discard_until_newline = checkpoint.discard_until_newline if checkpoint else False
        self.pending_line_start = checkpoint.pending_line_start if checkpoint else None
        self.pending_line_bytes = checkpoint.pending_line_bytes if checkpoint else 0
        self.pending_line_digest = checkpoint.pending_line_digest if checkpoint else None


class UnresolvedSourceGap(WazuhSourceError):
    """Raised while collection is paused pending an explicit source rebaseline."""


class SecurityCollectorWorker:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        settings_factory: Callable[[], WazuhSettings] = WazuhSettings.from_env,
        source_factory: Callable[[WazuhSettings], ReadOnlyAlertSource] = WazuhSFTPAlertSource,
        api_factory: Callable[[WazuhSettings], AgentStatusAPI] = WazuhManagerAPI,
        interval_seconds: int | None = None,
        agent_sync_seconds: int = 60,
    ) -> None:
        configured_interval = interval_seconds
        if configured_interval is None:
            raw_interval = os.environ.get("WAZUH_POLL_SECONDS", "3").strip()
            try:
                configured_interval = int(raw_interval)
            except ValueError as exc:
                raise RuntimeError("WAZUH_POLL_SECONDS must be an integer between 2 and 5.") from exc
        if not 2 <= configured_interval <= 5:
            raise RuntimeError("WAZUH_POLL_SECONDS must be an integer between 2 and 5.")
        if agent_sync_seconds < 10:
            raise ValueError("agent_sync_seconds must be at least 10 seconds")
        self.session_factory = session_factory
        self.settings_factory = settings_factory
        self.source_factory = source_factory
        self.api_factory = api_factory
        self.interval_seconds = configured_interval
        self.agent_sync_seconds = agent_sync_seconds
        self._last_agent_sync = 0.0
        self._source: ReadOnlyAlertSource | None = None
        self._source_identity: tuple[object, ...] | None = None

    def _engine(self) -> Engine:
        engine = self.session_factory.kw.get("bind")
        if not isinstance(engine, Engine):
            raise RuntimeError("The security collector requires the configured PostgreSQL engine.")
        return engine

    def _acquire_singleton_lock(self):
        connection = self._engine().connect()
        acquired = bool(
            connection.execute(
                text("SELECT pg_try_advisory_lock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY}
            ).scalar_one()
        )
        connection.commit()
        if not acquired:
            connection.close()
            return None
        return connection

    @staticmethod
    def _release_singleton_lock(connection) -> None:
        if connection is None:
            return
        try:
            connection.execute(text("SELECT pg_advisory_unlock(:lock_key)"), {"lock_key": ADVISORY_LOCK_KEY})
            connection.commit()
        finally:
            connection.close()

    async def serve(self, stop: asyncio.Event) -> None:
        lock_connection = self._acquire_singleton_lock()
        if lock_connection is None:
            logger.warning("collector_not_started reason=another_instance_holds_lock")
            return
        failure_count = 0
        try:
            while not stop.is_set():
                try:
                    await asyncio.to_thread(self.run_once)
                    failure_count = 0
                    delay = self.interval_seconds + random.uniform(0, 0.25)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:  # logged only by safe, local category
                    failure_count += 1
                    if isinstance(exc, WazuhSourceError) and not isinstance(exc, UnresolvedSourceGap):
                        try:
                            settings = self.settings_factory()
                            self._record_source_failure(settings.manager_key, "source_unavailable")
                        except Exception:
                            logger.warning("source_health_update_failed reason=configuration_unavailable")
                    if isinstance(exc, UnresolvedSourceGap):
                        reason = "source_gap_requires_rebaseline"
                    else:
                        reason = "source_error" if isinstance(exc, WazuhSourceError) else "collector_error"
                    logger.warning("collector_iteration_failed reason=%s consecutive=%s", reason, failure_count)
                    delay = min(30.0, self.interval_seconds * (2 ** min(failure_count, 4)))
                try:
                    await asyncio.wait_for(stop.wait(), timeout=delay)
                except TimeoutError:
                    continue
        finally:
            self.close()
            self._release_singleton_lock(lock_connection)

    @staticmethod
    def _source_identity_for(settings: WazuhSettings) -> tuple[object, ...]:
        return (
            settings.manager_key,
            settings.status,
            settings.ssh_host,
            settings.ssh_port,
            settings.ssh_username,
            str(settings.ssh_key_file) if settings.ssh_key_file else None,
            str(settings.ssh_known_hosts) if settings.ssh_known_hosts else None,
            settings.alerts_file,
        )

    def _close_source(self) -> None:
        source, self._source = self._source, None
        self._source_identity = None
        close = getattr(source, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                logger.warning("collector_source_close_failed reason=transport_cleanup")

    def close(self) -> None:
        """Release persistent integration connections owned by the worker."""
        self._close_source()

    def _get_source(self, settings: WazuhSettings) -> ReadOnlyAlertSource:
        identity = self._source_identity_for(settings)
        if self._source is None or self._source_identity != identity:
            self._close_source()
            self._source = self.source_factory(settings)
            self._source_identity = identity
        return self._source

    def run_once(self) -> dict[str, int]:
        settings = self.settings_factory()
        if settings.status != "configured_unverified":
            self._close_source()
            self._record_source_failure(settings.manager_key, "incomplete_configuration")
            raise WazuhSourceError("Wazuh source configuration is incomplete.")

        snapshot: _CheckpointSnapshot
        with self.session_factory() as db:
            snapshot = _CheckpointSnapshot(repository.checkpoint_by_manager(db, settings.manager_key))

        if snapshot.gap_detected or snapshot.source_status == "gap":
            self._close_source()
            raise UnresolvedSourceGap("The Wazuh source checkpoint requires operator review.")

        source = self._get_source(settings)
        try:
            source_read = source.read(snapshot.generation, snapshot.offset)
        except WazuhSourceError:
            self._close_source()
            self._record_source_failure(settings.manager_key, "source_unavailable")
            raise
        if source_read.gap_detected:
            self._close_source()
            if snapshot.generation is None:
                raise UnresolvedSourceGap("The Wazuh source generation is not continuous.")
            with self.session_factory() as db:
                persist_source_generation_gap(
                    db,
                    manager_key=settings.manager_key,
                    expected_generation=snapshot.generation,
                    expected_offset=snapshot.offset,
                    observed_file_size=source_read.file_size,
                )
            raise UnresolvedSourceGap("The Wazuh source generation changed; ingestion is paused for review.")
        if snapshot.generation is None:
            with self.session_factory() as db:
                persist_initial_checkpoint(
                    db,
                    settings.manager_key,
                    source_read.source_generation,
                    source_read.start_offset,
                    source_read.file_size,
                    source_read.initial_history_skipped,
                )
            return {"alerts": 0, "quarantined": 0, "incidents": 0, "initialized": 1}

        carry_pending = source_read.source_generation == snapshot.generation and not source_read.gap_detected
        parse_result = parse_json_lines(
            source_read.data,
            start_offset=source_read.start_offset,
            discard_until_newline=snapshot.discard_until_newline if carry_pending else False,
            pending_line_start=snapshot.pending_line_start if carry_pending else None,
            pending_line_bytes=snapshot.pending_line_bytes if carry_pending else 0,
            pending_line_digest=snapshot.pending_line_digest if carry_pending else None,
            finalized=source_read.finalized,
            max_line_bytes=MAX_ALERT_LINE_BYTES,
        )
        with self.session_factory() as db:
            results = persist_collector_batch(
                db,
                manager_key=settings.manager_key,
                expected_generation=snapshot.generation,
                expected_offset=snapshot.offset,
                source_generation=source_read.source_generation,
                file_size=source_read.file_size,
                parse_result=parse_result,
                gap_detected=source_read.gap_detected,
            )

        now = time.monotonic()
        if now - self._last_agent_sync >= self.agent_sync_seconds:
            try:
                observations = self.api_factory(settings).list_agents()
                with self.session_factory() as db:
                    sync_agents(db, settings.manager_key, observations)
                self._last_agent_sync = now
            except Exception:
                self._record_source_failure(settings.manager_key, "agent_status_unavailable")
                logger.warning("agent_status_refresh_failed reason=api_unavailable")
        return results

    def _record_source_failure(self, manager_key: str, error_code: str) -> None:
        try:
            with self.session_factory() as db:
                checkpoint = repository.checkpoint_by_manager(db, manager_key)
                if checkpoint is None:
                    checkpoint = SecurityCheckpoint(manager_key=manager_key)
                    db.add(checkpoint)
                checkpoint.source_status = "degraded"
                checkpoint.error_code = error_code
                checkpoint.updated_at = datetime.now(UTC)
                db.commit()
        except Exception:
            logger.warning("source_health_update_failed reason=database_unavailable")
