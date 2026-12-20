"""Persistence queries for user-scoped notification data."""

from datetime import datetime
from typing import Any, cast

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from ..models.security import Notification, NotificationPreference


def list_for_user(session: Session, user_id: int, *, offset: int, limit: int, unread_only: bool):
    base = select(Notification).where(Notification.user_id == user_id)
    count = select(func.count()).select_from(Notification).where(Notification.user_id == user_id)
    if unread_only:
        base = base.where(Notification.read_at.is_(None))
        count = count.where(Notification.read_at.is_(None))
    rows = session.scalars(base.order_by(Notification.created_at.desc(), Notification.id.desc()).offset(offset).limit(limit)).all()
    total = int(session.scalar(count) or 0)
    unread = int(
        session.scalar(
            select(func.count()).select_from(Notification).where(
                Notification.user_id == user_id, Notification.read_at.is_(None)
            )
        )
        or 0
    )
    return list(rows), total, unread


def unread_count(session: Session, user_id: int) -> int:
    return int(
        session.scalar(
            select(func.count()).select_from(Notification).where(
                Notification.user_id == user_id, Notification.read_at.is_(None)
            )
        )
        or 0
    )


def get_for_user(session: Session, user_id: int, notification_id: int, *, lock: bool = False):
    statement = select(Notification).where(Notification.user_id == user_id, Notification.id == notification_id)
    if lock:
        statement = statement.with_for_update()
    return session.scalar(statement)


def mark_read(session: Session, user_id: int, notification_id: int, now: datetime) -> bool:
    result = cast(
        CursorResult[Any],
        session.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.id == notification_id,
                Notification.read_at.is_(None),
            )
            .values(read_at=now)
        ),
    )
    return bool(result.rowcount)


def mark_all_read(session: Session, user_id: int, now: datetime) -> int:
    # This single statement snapshots the maximum visible id and updates only
    # rows at or below it; later committed notifications remain unread.
    high_water = session.scalar(select(func.max(Notification.id)).where(Notification.user_id == user_id))
    if high_water is None:
        return 0
    result = cast(
        CursorResult[Any],
        session.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.id <= high_water,
                Notification.read_at.is_(None),
            )
            .values(read_at=now)
        ),
    )
    return int(result.rowcount or 0)


def preferences_for_user(session: Session, user_id: int) -> NotificationPreference | None:
    return session.get(NotificationPreference, user_id)


def upsert_preferences(session: Session, user_id: int, values: dict[str, object], now: datetime) -> NotificationPreference:
    insert_values = {"user_id": user_id, **values, "updated_at": now}
    statement = pg_insert(NotificationPreference).values(**insert_values)
    changed = {key: getattr(statement.excluded, key) for key in values}
    changed["updated_at"] = now
    session.execute(
        statement.on_conflict_do_update(index_elements=[NotificationPreference.user_id], set_=changed)
    )
    session.flush()
    result = preferences_for_user(session, user_id)
    assert result is not None
    return result
