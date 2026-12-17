"""Persistence queries for the current MVP's compatibility tables."""

from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from ..models.legacy import LegacyAlert, LegacyAuditLog, LegacyVM


def _model_dict(row) -> dict:
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def list_vms(session: Session) -> list[dict]:
    rows = session.scalars(select(LegacyVM).order_by(LegacyVM.hypervisor, LegacyVM.name)).all()
    return [_model_dict(row) for row in rows]


def update_vm_state(session: Session, vm_id: str, state: str) -> bool:
    result = cast(CursorResult[Any], session.execute(
        update(LegacyVM)
        .where(LegacyVM.id == vm_id)
        .values(state=state, updated_at=datetime.now(UTC).isoformat())
    ))
    return result.rowcount > 0


def list_alerts(session: Session, status: str = "all", limit: int = 300) -> list[dict]:
    statement = select(LegacyAlert)
    if status != "all":
        statement = statement.where(LegacyAlert.status == status)
    rows = session.scalars(statement.order_by(LegacyAlert.created_at.desc()).limit(limit)).all()
    return [_model_dict(row) for row in rows]


def alert_counts(session: Session) -> tuple[int, int]:
    open_count = session.scalar(
        select(func.count()).select_from(LegacyAlert).where(LegacyAlert.status == "open")
    ) or 0
    total_count = session.scalar(select(func.count()).select_from(LegacyAlert)) or 0
    return int(open_count), int(total_count)


def recent_alerts(session: Session, limit: int = 5) -> list[dict]:
    rows = session.scalars(
        select(LegacyAlert).order_by(LegacyAlert.created_at.desc()).limit(limit)
    ).all()
    return [_model_dict(row) for row in rows]


def has_alert(session: Session, alert_id: int) -> bool:
    return session.scalar(select(LegacyAlert.id).where(LegacyAlert.id == alert_id)) is not None


def acknowledge_alert(session: Session, alert_id: int) -> bool:
    result = cast(CursorResult[Any], session.execute(
        update(LegacyAlert)
        .where(LegacyAlert.id == alert_id, LegacyAlert.status == "open")
        .values(status="acknowledged")
    ))
    return result.rowcount > 0


def insert_alert_if_new(session: Session, values: dict) -> tuple[bool, int | None]:
    statement = (
        insert(LegacyAlert)
        .values(**values)
        .on_conflict_do_nothing(index_elements=[LegacyAlert.source_key])
        .returning(LegacyAlert.id)
    )
    inserted_id = session.scalar(statement)
    if inserted_id is not None:
        return True, int(inserted_id)
    existing_id = session.scalar(
        select(LegacyAlert.id).where(LegacyAlert.source_key == values["source_key"])
    )
    return False, int(existing_id) if existing_id is not None else None


def write_legacy_audit(
    session: Session, actor: str, action: str, target: str, detail: str
) -> None:
    session.add(
        LegacyAuditLog(
            actor=actor,
            action=action,
            target=target,
            detail=detail,
            created_at=datetime.now(UTC).isoformat(),
        )
    )


def list_legacy_audit(session: Session, limit: int = 300) -> list[dict]:
    rows = session.scalars(
        select(LegacyAuditLog).order_by(LegacyAuditLog.created_at.desc()).limit(limit)
    ).all()
    return [_model_dict(row) for row in rows]
