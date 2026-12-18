"""PostgreSQL repositories for managed inventory, assets and durable jobs."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, joinedload

from ..models.inventory import Asset, Hypervisor, InventorySyncRun, VirtualMachine, VirtualMachineAsset, VMJob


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
    counts = {"total": 0, "running": 0, "stopped": 0, "unknown": 0, "stale": 0}
    for state, stale, amount in rows:
        counts["total"] += int(amount)
        if state == "running":
            counts["running"] += int(amount)
        if state == "stopped":
            counts["stopped"] += int(amount)
        if state in {"unknown", "unavailable"}:
            counts["unknown"] += int(amount)
        if stale:
            counts["stale"] += int(amount)
    return counts


def list_assets(
    session: Session, *, offset: int, limit: int, search: str | None, asset_type: str | None
) -> tuple[list[Asset], int]:
    statement = select(Asset).options(joinedload(Asset.owner)).where(Asset.archived_at.is_(None))
    if search:
        pattern = f"%{search}%"
        statement = statement.where(Asset.name.ilike(pattern) | Asset.hostname.ilike(pattern))
    if asset_type:
        statement = statement.where(Asset.asset_type == asset_type)
    total = int(session.scalar(select(func.count()).select_from(statement.subquery())) or 0)
    rows = session.execute(statement.order_by(Asset.name, Asset.id).offset(offset).limit(limit)).unique().scalars().all()
    return list(rows), total


def asset_by_id(session: Session, asset_id: int, *, lock: bool = False) -> Asset | None:
    statement = select(Asset).options(joinedload(Asset.owner)).where(
        Asset.id == asset_id, Asset.archived_at.is_(None)
    )
    if lock:
        statement = statement.with_for_update(of=Asset)
    return session.execute(statement).unique().scalar_one_or_none()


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


def list_jobs(session: Session, *, offset: int, limit: int, status: str | None) -> tuple[list[VMJob], int]:
    statement = select(VMJob).options(joinedload(VMJob.vm)).order_by(VMJob.created_at.desc(), VMJob.id.desc())
    if status:
        statement = statement.where(VMJob.status == status)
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
