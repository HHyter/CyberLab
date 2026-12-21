"""PostgreSQL-backed provider inventory, managed assets and durable jobs."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy import text as sql_text
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class Hypervisor(Base):
    __tablename__ = "hypervisors"
    __table_args__ = (
        UniqueConstraint("name", name="uq_hypervisors_name"),
        UniqueConstraint("kind", name="uq_hypervisors_kind"),
        CheckConstraint("kind IN ('vmware', 'virtualbox')", name="hypervisor_kind_supported"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    executable_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    capabilities_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list, server_default="[]")
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )


class AssetGroup(Base):
    __tablename__ = "asset_groups"
    __table_args__ = (
        UniqueConstraint("name", name="uq_asset_groups_name"),
        CheckConstraint("length(name) BETWEEN 1 AND 120", name="asset_group_name_length"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    assets: Mapped[list[Asset]] = relationship(back_populates="group")


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint("length(name) BETWEEN 1 AND 160", name="asset_name_length"),
        UniqueConstraint("hostname_normalized", name="uq_assets_hostname_normalized"),
        CheckConstraint(
            "asset_type IN ('server', 'workstation', 'network_device', 'security_appliance', 'other')",
            name="asset_type_supported",
        ),
        CheckConstraint("criticality IN ('unknown', 'low', 'medium', 'high', 'critical')", name="asset_criticality"),
        CheckConstraint(
            "hostname IS NOT NULL OR ip_address IS NOT NULL OR registration_source = 'virtual_machine'",
            name="asset_network_identity_or_vm_source",
        ),
        CheckConstraint("registration_source IN ('manual', 'virtual_machine')", name="asset_registration_source"),
        Index("uq_assets_ip_address", "ip_address", unique=True, postgresql_where=sql_text("ip_address IS NOT NULL")),
        Index("ix_assets_type_archived", "asset_type", "archived_at"),
        Index("ix_assets_owner_id", "owner_id"),
        Index("ix_assets_group_id", "group_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(253), nullable=True)
    hostname_normalized: Mapped[str | None] = mapped_column(String(253), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    registration_source: Mapped[str] = mapped_column(String(24), nullable=False, default="manual", server_default="manual")
    asset_type: Mapped[str] = mapped_column(String(32), nullable=False)
    criticality: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown", server_default="unknown")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("asset_groups.id", ondelete="RESTRICT"), nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    owner = relationship("User", lazy="joined")
    group: Mapped[AssetGroup | None] = relationship(back_populates="assets", lazy="joined")
    tags: Mapped[list[AssetTag]] = relationship(
        secondary="asset_tag_links", back_populates="assets", lazy="selectin", order_by="AssetTag.name"
    )
    vm_link: Mapped[VirtualMachineAsset | None] = relationship(back_populates="asset", uselist=False)


class AssetTag(Base):
    __tablename__ = "asset_tags"
    __table_args__ = (
        UniqueConstraint("name", name="uq_asset_tags_name"),
        CheckConstraint("length(name) BETWEEN 1 AND 64", name="asset_tag_name_length"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    assets: Mapped[list[Asset]] = relationship(secondary="asset_tag_links", back_populates="tags")


class AssetTagLink(Base):
    __tablename__ = "asset_tag_links"
    __table_args__ = (Index("ix_asset_tag_links_tag_id", "tag_id"),)

    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="RESTRICT"), primary_key=True)
    tag_id: Mapped[int] = mapped_column(ForeignKey("asset_tags.id", ondelete="RESTRICT"), primary_key=True)


class VirtualMachine(Base):
    __tablename__ = "virtual_machines"
    __table_args__ = (
        UniqueConstraint("hypervisor_id", "identifier", name="uq_virtual_machines_provider_identity"),
        CheckConstraint(
            "observed_status IN ('running', 'stopped', 'paused', 'suspended', 'transitioning', 'unknown', 'unavailable')",
            name="vm_observed_status_supported",
        ),
        CheckConstraint("criticality IN ('unknown', 'low', 'medium', 'high', 'critical')", name="vm_criticality"),
        CheckConstraint("length(name) BETWEEN 1 AND 200", name="vm_name_length"),
        CheckConstraint("cpu_cores IS NULL OR cpu_cores BETWEEN 1 AND 512", name="vm_cpu_cores_range"),
        CheckConstraint("ram_mb IS NULL OR ram_mb BETWEEN 1 AND 4194304", name="vm_ram_mb_range"),
        CheckConstraint("disk_gb IS NULL OR disk_gb BETWEEN 1 AND 1048576", name="vm_disk_gb_range"),
        Index("ix_virtual_machines_provider_state", "hypervisor_id", "observed_status"),
        Index("ix_virtual_machines_last_seen", "last_seen_at"),
        Index("ix_virtual_machines_archived", "archived_at"),
        Index("ix_virtual_machines_owner", "owner_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hypervisor_id: Mapped[int] = mapped_column(ForeignKey("hypervisors.id", ondelete="RESTRICT"), nullable=False)
    identifier: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    observed_status: Mapped[str] = mapped_column(String(24), nullable=False, default="unknown", server_default="unknown")
    raw_state: Mapped[str | None] = mapped_column(String(120), nullable=True)
    capabilities_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list, server_default="[]")
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    os_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    criticality: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown", server_default="unknown")
    cpu_cores: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ram_mb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    disk_gb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    owner = relationship("User", lazy="joined")
    hypervisor: Mapped[Hypervisor] = relationship(lazy="joined")
    asset_link: Mapped[VirtualMachineAsset | None] = relationship(back_populates="vm", uselist=False)


class VirtualMachineAsset(Base):
    """Explicit one-to-one link; unlinking preserves both source rows."""

    __tablename__ = "vm_assets"
    __table_args__ = (
        UniqueConstraint("asset_id", name="uq_vm_assets_asset_id"),
    )

    vm_id: Mapped[int] = mapped_column(ForeignKey("virtual_machines.id", ondelete="RESTRICT"), primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False)
    linked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    vm: Mapped[VirtualMachine] = relationship(back_populates="asset_link", lazy="joined")
    asset: Mapped[Asset] = relationship(back_populates="vm_link", lazy="joined")
    actor = relationship("User", lazy="joined")


class InventorySyncRun(Base):
    __tablename__ = "inventory_sync_runs"
    __table_args__ = (
        CheckConstraint("provider IN ('vmware', 'virtualbox')", name="sync_provider_supported"),
        CheckConstraint("status IN ('running', 'succeeded', 'partial', 'failed')", name="sync_status_supported"),
        Index("ix_inventory_sync_runs_provider_started", "provider", "started_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    observed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VMJob(Base):
    __tablename__ = "vm_jobs"
    __table_args__ = (
        CheckConstraint("action IN ('start', 'graceful_shutdown', 'suspend', 'resume', 'restart')", name="vm_job_action_supported"),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled', 'uncertain')",
            name="vm_job_status_supported",
        ),
        CheckConstraint("attempt_count BETWEEN 0 AND 1", name="vm_job_attempt_count_once"),
        Index("ix_vm_jobs_status_created", "status", "created_at"),
        Index(
            "uq_vm_jobs_active_target",
            "vm_id",
            unique=True,
            postgresql_where=sql_text("status IN ('queued', 'running', 'uncertain')"),
        ),
        Index(
            "uq_vm_jobs_idempotency_key",
            "idempotency_key",
            unique=True,
            postgresql_where=sql_text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    vm_id: Mapped[int] = mapped_column(ForeignKey("virtual_machines.id", ondelete="RESTRICT"), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="queued", server_default="queued")
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    state_before: Mapped[str | None] = mapped_column(String(24), nullable=True)
    state_after: Mapped[str | None] = mapped_column(String(24), nullable=True)
    result_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    claim_token: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=utc_now
    )
    vm: Mapped[VirtualMachine] = relationship(lazy="joined")
    actor = relationship("User", lazy="joined")
