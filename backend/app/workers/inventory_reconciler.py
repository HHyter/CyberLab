"""Optional bounded read-only inventory reconciliation worker."""

from __future__ import annotations

import asyncio
from uuid import uuid4

from sqlalchemy.orm import Session, sessionmaker

from ..services.hypervisors import HypervisorDiscovery, HypervisorService
from ..services.inventory import synchronize_inventory


class InventoryReconciler:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        hypervisors: HypervisorService,
        *,
        interval_seconds: int,
    ) -> None:
        if not 15 <= interval_seconds <= 300:
            raise ValueError("Inventory reconciliation interval must be between 15 and 300 seconds.")
        self.session_factory = session_factory
        self.hypervisors = hypervisors
        self.interval_seconds = interval_seconds
        self._failures = 0

    async def run_once(self) -> bool:
        discovery: HypervisorDiscovery = await self.hypervisors.discover()
        request_id = f"inventory-worker-{uuid4()}"
        with self.session_factory() as session:
            synchronize_inventory(session, discovery, None, request_id)
        complete = all(snapshot.complete for snapshot in discovery.snapshots)
        self._failures = 0 if complete else self._failures + 1
        return complete

    def next_delay(self, complete: bool) -> int:
        if complete:
            return self.interval_seconds
        exponent = min(self._failures, 4)
        return min(300, self.interval_seconds * (2**exponent))

    async def serve(self, stop: asyncio.Event) -> None:
        while not stop.is_set():
            try:
                complete = await self.run_once()
                delay = self.next_delay(complete)
            except Exception:
                self._failures += 1
                delay = min(300, self.interval_seconds * (2 ** min(self._failures, 4)))
            try:
                await asyncio.wait_for(stop.wait(), timeout=delay)
            except TimeoutError:
                pass
