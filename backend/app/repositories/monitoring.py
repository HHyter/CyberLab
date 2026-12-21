"""Read persisted, bounded host metric history."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.metrics import ResourceMetric


def metrics_history(
    session: Session, *, from_at: datetime, to_at: datetime, limit: int
) -> tuple[list[ResourceMetric], int]:
    filters = (ResourceMetric.sampled_at >= from_at, ResourceMetric.sampled_at <= to_at)
    total = int(session.scalar(select(func.count()).select_from(ResourceMetric).where(*filters)) or 0)
    rows = session.scalars(
        select(ResourceMetric)
        .where(*filters)
        .order_by(ResourceMetric.sampled_at.desc(), ResourceMetric.id.desc())
        .limit(limit)
    ).all()
    return list(reversed(rows)), total
