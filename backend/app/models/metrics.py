"""Append-only host resource samples."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from ..database.base import Base


class ResourceMetric(Base):
    __tablename__ = "resource_metrics"
    __table_args__ = (
        CheckConstraint("cpu_pct IS NULL OR cpu_pct BETWEEN 0 AND 100", name="ck_resource_metrics_cpu_range"),
        CheckConstraint("ram_pct IS NULL OR ram_pct BETWEEN 0 AND 100", name="ck_resource_metrics_ram_range"),
        CheckConstraint("disk_pct IS NULL OR disk_pct BETWEEN 0 AND 100", name="ck_resource_metrics_disk_range"),
        Index("ix_resource_metrics_sampled_at", "sampled_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sampled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    cpu_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    ram_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    disk_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    disk_path: Mapped[str | None] = mapped_column(String(260), nullable=True)
