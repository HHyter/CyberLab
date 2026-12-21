"""Bounded opt-in host resource history sampler."""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy.orm import Session, sessionmaker

from ..services.monitoring import windows_host_metrics
from ..services.monitoring_history import record_host_sample

logger = logging.getLogger(__name__)


class ResourceMetricsWorker:
    def __init__(self, session_factory: sessionmaker[Session], *, interval_seconds: int = 300) -> None:
        if not 60 <= interval_seconds <= 3600:
            raise ValueError("Resource metric interval must be between 60 and 3600 seconds.")
        self.session_factory = session_factory
        self.interval_seconds = interval_seconds

    async def run_once(self) -> None:
        metrics = await asyncio.to_thread(windows_host_metrics)
        with self.session_factory() as session:
            record_host_sample(session, metrics)

    async def serve(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            try:
                await self.run_once()
            except Exception:
                logger.warning("Host resource sample could not be persisted.")
            try:
                await asyncio.wait_for(stop.wait(), timeout=self.interval_seconds)
            except TimeoutError:
                pass
