"""PostgreSQL repositories for managed inventory, assets and durable jobs."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import String, case, cast, func, select, text
from sqlalchemy.orm import Session, joinedload, selectinload

from ..models.inventory import (
    Asset,
    AssetGroup,
    AssetTag,
    AssetTagLink,
    Hypervisor,
    InventorySyncRun,
    VirtualMachine,
    VirtualMachineAsset,
    VMJob,
)


def lock_inventory_sync(session: Session) -> None:
    """Serialize inventory writers across backend processes for one database."""
    session.execute(text("SELECT pg_advisory_xact_lock(1129070924, 5)"))


def hypervisor_by_kind(session: Session, kind: str, *, lock: bool = False) -> Hypervisor | None:
    statement = select(Hypervisor).where(Hypervisor.kind == kind)
    if lock:
        statement = statement.with_for_update(of=Hypervisor)
    return session.scalar(statement)


def vm_by_identity(session: Session, hypervisor_id: int, identifier: str, *, lock: bool = False) -> VirtualMachine | None:
    statement = select(VirtualMachine).where(
        VirtualMachine.hypervisor_id == hypervisor_id,
        VirtualMachine.identifier == identifier,
    )
    if lock:
        statement = statement.with_for_update(of=VirtualMachine)
    return session.scalar(statement)


def vm_by_id(session: Session, vm_id: int, *, lock: bool = False) -> VirtualMachine | None:
    statement = (
        select(VirtualMachine)
        .options(joinedload(VirtualMachine.hypervisor), joinedload(VirtualMachine.asset_link).joinedload(VirtualMachineAsset.asset))
        .where(VirtualMachine.id == vm_id, VirtualMachine.archived_at.is_(None))
    )
    if lock:
        statement = statement.with_for_update(of=VirtualMachine)
    return session.execute(statement).unique().scalar_one_or_none()


def list_vms(
    session: Session,
    *,
    offset: int,
    limit: int,
    search: str | None,
    provider: str | None,
    state: str | None,
    stale: bool | None,
    sort: str,
    descending: bool,
    unlinked_only: bool = False,
) -> tuple[list[VirtualMachine], int]:
    columns = {
        "name": VirtualMachine.name,
        "status": VirtualMachine.observed_status,
        "provider": Hypervisor.kind,
        "last_seen": VirtualMachine.last_seen_at,
        "created": VirtualMachine.created_at,
    }
    statement = (
        select(VirtualMachine)
        .join(Hypervisor)
        .options(joinedload(VirtualMachine.hypervisor), joinedload(VirtualMachine.asset_link).joinedload(VirtualMachineAsset.asset))
        .where(VirtualMachine.archived_at.is_(None))
    )
    if search:
        statement = statement.where(VirtualMachine.name.ilike(f"%{search}%"))
    if provider:
        statement = statement.where(Hypervisor.kind == provider)
    if state:
        statement = statement.where(VirtualMachine.observed_status == state)
    if stale is not None:
        statement = statement.where(VirtualMachine.stale.is_(stale))
    if unlinked_only:
        statement = statement.where(~VirtualMachine.asset_link.has())
    count_statement = select(func.count()).select_from(statement.subquery())
    total = int(session.scalar(count_statement) or 0)
    column = columns[sort]
    statement = statement.order_by(column.desc() if descending else column.asc(), VirtualMachine.id.asc())
    rows = session.execute(statement.offset(offset).limit(limit)).unique().scalars().all()
    return list(rows), total


def dashboard_vm_counts(session: Session) -> dict[str, int]:
    rows = session.execute(
        select(VirtualMachine.observed_status, VirtualMachine.stale, func.count())
        .where(VirtualMachine.archived_at.is_(None))
        .group_by(VirtualMachine.observed_status, VirtualMachine.stale)
    ).all()
    counts = {
        "total": 0,
        "running": 0,
        "stopped": 0,
        "paused": 0,
        "suspended": 0,
        "transitioning": 0,
        "unknown": 0,
        "unavailable": 0,
        "stale": 0,
    }
    for state, stale, amount in rows:
        counts["total"] += int(amount)
        if state in counts:
            counts[state] += int(amount)
        if stale:
            counts["stale"] += int(amount)
    counts["linked"] = int(
        session.scalar(
            select(func.count())
            .select_from(VirtualMachine)
            .where(VirtualMachine.archived_at.is_(None), VirtualMachine.asset_link.has())
        )
        or 0
    )
    counts["unlinked"] = counts["total"] - counts["linked"]
    return counts


def dashboard_asset_counts(session: Session) -> dict[str, int]:
    active_assets = Asset.archived_at.is_(None)
    total = int(session.scalar(select(func.count()).select_from(Asset).where(active_assets)) or 0)
    linked = int(
        session.scalar(
            select(func.count())
            .select_from(Asset)
            .where(active_assets, Asset.vm_link.has())
        )
        or 0
    )
    return {"total": total, "linked": linked, "unlinked": total - linked}


def dashboard_host_vm_resources(session: Session) -> dict[str, int | None]:
    active_vm = VirtualMachine.archived_at.is_(None)
    row = session.execute(
        select(
            func.count(VirtualMachine.id).label("total"),
            func.count(VirtualMachine.cpu_cores).label("vms_with_vcpu"),
            func.sum(VirtualMachine.cpu_cores).label("known_vcpu_total"),
            func.count(VirtualMachine.ram_mb).label("vms_with_ram"),
            func.sum(VirtualMachine.ram_mb).label("known_ram_total_mb"),
            func.count(VirtualMachine.disk_gb).label("vms_with_disk"),
            func.sum(VirtualMachine.disk_gb).label("known_disk_total_gb"),
            func.sum(case((VirtualMachine.observed_status == "running", 1), else_=0)).label("observed_running"),
            func.sum(
                case(
                    (VirtualMachine.observed_status == "running", 1),
                    else_=0,
                )
            ).filter(VirtualMachine.stale.is_(False)).label("fresh_running"),
            func.sum(
                case(
                    (VirtualMachine.observed_status == "running", VirtualMachine.cpu_cores),
                    else_=None,
                )
            ).filter(VirtualMachine.stale.is_(False)).label("running_known_vcpu_total"),
            func.sum(
                case(
                    (VirtualMachine.observed_status == "running", VirtualMachine.ram_mb),
                    else_=None,
                )
            ).filter(VirtualMachine.stale.is_(False)).label("running_known_ram_total_mb"),
        ).where(active_vm)
    ).one()
    return {
        "discovered_vms": int(row.total or 0),
        "vms_with_vcpu": int(row.vms_with_vcpu or 0),
        "known_vcpu_total": int(row.known_vcpu_total) if row.known_vcpu_total is not None else None,
        "vms_with_ram": int(row.vms_with_ram or 0),
        "known_ram_total_mb": int(row.known_ram_total_mb) if row.known_ram_total_mb is not None else None,
        "vms_with_disk": int(row.vms_with_disk or 0),
        "known_disk_total_gb": int(row.known_disk_total_gb) if row.known_disk_total_gb is not None else None,
        "observed_running": int(row.observed_running or 0),
        "fresh_running": int(row.fresh_running or 0),
        "running_known_vcpu_total": int(row.running_known_vcpu_total) if row.running_known_vcpu_total is not None else None,
        "running_known_ram_total_mb": int(row.running_known_ram_total_mb) if row.running_known_ram_total_mb is not None else None,
    }


def list_hypervisors(session: Session) -> list[Hypervisor]:
    return list(session.scalars(select(Hypervisor).order_by(Hypervisor.kind)).all())


def dashboard_job_counts(session: Session) -> dict[str, int]:
    rows = session.execute(select(VMJob.status, func.count()).group_by(VMJob.status)).all()
    counts = {"failed": 0, "uncertain": 0}
    for status, amount in rows:
        if status in counts:
            counts[status] = int(amount)
    return counts


def list_assets(
    session: Session, *, offset: int, limit: int, search: str | None, asset_type: str | None
) -> tuple[list[Asset], int]:
    statement = (
        select(Asset)
        .options(
            joinedload(Asset.owner),
            joinedload(Asset.group),
            selectinload(Asset.tags),
            joinedload(Asset.vm_link).joinedload(VirtualMachineAsset.vm).joinedload(VirtualMachine.hypervisor),
        )
        .where(Asset.archived_at.is_(None))
    )
    if search:
        pattern = f"%{search}%"
        statement = statement.where(
            Asset.name.ilike(pattern)
            | Asset.hostname.ilike(pattern)
            | cast(Asset.ip_address, String).ilike(pattern)
        )
    if asset_type:
        statement = statement.where(Asset.asset_type == asset_type)
    total = int(session.scalar(select(func.count()).select_from(statement.subquery())) or 0)
    rows = session.execute(statement.order_by(Asset.name, Asset.id).offset(offset).limit(limit)).unique().scalars().all()
    return list(rows), total


def asset_by_id(session: Session, asset_id: int, *, lock: bool = False) -> Asset | None:
    statement = select(Asset).options(
        joinedload(Asset.owner),
        joinedload(Asset.group),
        selectinload(Asset.tags),
        joinedload(Asset.vm_link).joinedload(VirtualMachineAsset.vm).joinedload(VirtualMachine.hypervisor),
    ).where(
        Asset.id == asset_id, Asset.archived_at.is_(None)
    )
    if lock:
        statement = statement.with_for_update(of=Asset)
    return session.execute(statement).unique().scalar_one_or_none()


def list_asset_groups(session: Session, *, limit: int = 200) -> list[AssetGroup]:
    return list(session.scalars(select(AssetGroup).order_by(AssetGroup.name, AssetGroup.id).limit(limit)).all())


def asset_group_by_id(session: Session, group_id: int, *, lock: bool = False) -> AssetGroup | None:
    statement = select(AssetGroup).where(AssetGroup.id == group_id)
    if lock:
        statement = statement.with_for_update(of=AssetGroup)
    return session.scalar(statement)


def asset_group_asset_count(session: Session, group_id: int) -> int:
    return int(session.scalar(select(func.count()).select_from(Asset).where(Asset.group_id == group_id)) or 0)


def list_asset_tags(session: Session, *, limit: int = 200) -> list[AssetTag]:
    return list(session.scalars(select(AssetTag).order_by(AssetTag.name, AssetTag.id).limit(limit)).all())


def asset_tag_by_id(session: Session, tag_id: int, *, lock: bool = False) -> AssetTag | None:
    statement = select(AssetTag).where(AssetTag.id == tag_id)
    if lock:
        statement = statement.with_for_update(of=AssetTag)
    return session.scalar(statement)


def asset_tags_by_ids(session: Session, tag_ids: Sequence[int], *, lock: bool = False) -> list[AssetTag]:
    if not tag_ids:
        return []
    statement = select(AssetTag).where(AssetTag.id.in_(tag_ids)).order_by(AssetTag.name, AssetTag.id)
    if lock:
        statement = statement.with_for_update(of=AssetTag)
    return list(session.scalars(statement).all())


def asset_tag_use_count(session: Session, tag_id: int) -> int:
    return int(session.scalar(select(func.count()).select_from(AssetTagLink).where(AssetTagLink.tag_id == tag_id)) or 0)


def vm_asset_link(session: Session, vm_id: int, *, lock: bool = False) -> VirtualMachineAsset | None:
    statement = select(VirtualMachineAsset).where(VirtualMachineAsset.vm_id == vm_id)
    if lock:
        statement = statement.with_for_update(of=VirtualMachineAsset)
    return session.scalar(statement)


def asset_link_for_asset(session: Session, asset_id: int, *, lock: bool = False) -> VirtualMachineAsset | None:
    statement = select(VirtualMachineAsset).where(VirtualMachineAsset.asset_id == asset_id)
    if lock:
        statement = statement.with_for_update(of=VirtualMachineAsset)
    return session.scalar(statement)


def sync_run(session: Session, run: InventorySyncRun) -> None:
    session.add(run)


def existing_active_job(session: Session, vm_id: int, *, lock: bool = False) -> VMJob | None:
    statement = select(VMJob).where(
        VMJob.vm_id == vm_id,
        VMJob.status.in_(("queued", "running", "uncertain")),
    ).order_by(VMJob.created_at.desc())
    if lock:
        statement = statement.with_for_update(of=VMJob)
    return session.scalar(statement)


def idempotent_job(session: Session, key: str, *, lock: bool = False) -> VMJob | None:
    statement = select(VMJob).where(VMJob.idempotency_key == key)
    if lock:
        statement = statement.with_for_update(of=VMJob)
    return session.scalar(statement)


def job_by_id(session: Session, job_id: UUID, *, lock: bool = False) -> VMJob | None:
    statement = select(VMJob).options(joinedload(VMJob.vm)).where(VMJob.id == job_id)
    if lock:
        statement = statement.with_for_update(of=VMJob, skip_locked=False)
    return session.execute(statement).unique().scalar_one_or_none()


def list_jobs(
    session: Session, *, offset: int, limit: int, status: str | None, vm_id: int | None = None
) -> tuple[list[VMJob], int]:
    statement = select(VMJob).options(joinedload(VMJob.vm)).order_by(VMJob.created_at.desc(), VMJob.id.desc())
    if status:
        statement = statement.where(VMJob.status == status)
    if vm_id is not None:
        statement = statement.where(VMJob.vm_id == vm_id)
    total = int(session.scalar(select(func.count()).select_from(statement.subquery())) or 0)
    rows = session.execute(statement.offset(offset).limit(limit)).unique().scalars().all()
    return list(rows), total


def claim_next_job(session: Session) -> VMJob | None:
    return session.execute(
        select(VMJob)
        .options(joinedload(VMJob.vm).joinedload(VirtualMachine.hypervisor))
        .where(VMJob.status == "queued")
        .order_by(VMJob.created_at, VMJob.id)
        .limit(1)
        .with_for_update(skip_locked=True, of=VMJob)
    ).unique().scalar_one_or_none()


def stale_vms_for_provider(session: Session, hypervisor_id: int, seen_identifiers: Sequence[str]) -> list[VirtualMachine]:
    statement = select(VirtualMachine).where(
        VirtualMachine.hypervisor_id == hypervisor_id,
        VirtualMachine.archived_at.is_(None),
    )
    if seen_identifiers:
        statement = statement.where(VirtualMachine.identifier.not_in(seen_identifiers))
    return list(session.scalars(statement.with_for_update(of=VirtualMachine)).all())


def recover_expired_jobs(session: Session, now: datetime) -> list[VMJob]:
    """Mark expired one-shot work uncertain, retaining an auditable outcome."""
    return list(
        session.execute(
            select(VMJob)
            .options(joinedload(VMJob.vm))
            .where(VMJob.status == "running", VMJob.lease_expires_at < now)
            .order_by(VMJob.lease_expires_at, VMJob.id)
            .with_for_update(skip_locked=True, of=VMJob)
        ).unique().scalars().all()
    )
