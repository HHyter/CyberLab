"""Persist real host samples and expose a bounded history window."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from ..models.metrics import ResourceMetric
from ..repositories import monitoring as repository


def record_host_sample(session: Session, metrics: dict[str, object]) -> ResourceMetric:
    captured_at = metrics.get("captured_at")
    if not isinstance(captured_at, datetime):
        captured_at = datetime.now(UTC)
    disk_total = metrics.get("storage_total_gb")
    disk_used = metrics.get("storage_used_gb")
    disk_percent = None
    if isinstance(disk_total, (int, float)) and disk_total > 0 and isinstance(disk_used, (int, float)):
        disk_percent = round(max(0.0, min(100.0, disk_used / disk_total * 100)), 1)
    drive = Path(__file__).resolve().parents[3].drive or None
    sample = ResourceMetric(
        sampled_at=captured_at,
        cpu_pct=_bounded_percent(metrics.get("cpu_percent")),
        ram_pct=_bounded_percent(metrics.get("memory_percent")),
        disk_pct=disk_percent,
        disk_path=drive,
    )
    session.add(sample)
    session.commit()
    session.refresh(sample)
    return sample


def read_host_history(session: Session, *, hours: int, limit: int = 1000) -> tuple[list[ResourceMetric], int]:
    now = datetime.now(UTC)
    return repository.metrics_history(
        session,
        from_at=now - timedelta(hours=hours),
        to_at=now,
        limit=limit,
    )


def _bounded_percent(value: object) -> float | None:
    if not isinstance(value, (int, float)):
        return None
    return round(max(0.0, min(100.0, float(value))), 1)
