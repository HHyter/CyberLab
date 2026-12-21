"""Safe API schemas for persisted host resource samples."""

from datetime import datetime

from pydantic import BaseModel


class ResourceMetricRead(BaseModel):
    sampled_at: datetime
    cpu_pct: float | None
    ram_pct: float | None
    disk_pct: float | None
    disk_path: str | None


class ResourceMetricHistoryRead(BaseModel):
    hours: int
    total: int
    items: list[ResourceMetricRead]
