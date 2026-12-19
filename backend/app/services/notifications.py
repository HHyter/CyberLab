"""Notification operations enforce user scope and audit redacted actions."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ..models.identity import User
from ..models.security import Notification, NotificationPreference
from ..repositories import notifications as repository
from ..repositories.auth import write_auth_audit


def safe_message(notification: Notification) -> str:
    if notification.kind == "incident.created":
        return "A security incident is ready for review."
    if notification.kind.startswith("incident."):
        return "A security incident was updated."
    return "A security alert is ready for review."


def severity_of(notification: Notification) -> str:
    value = notification.payload_json.get("severity")
    if value in {"low", "medium", "high", "critical"}:
        return str(value)
    return "unknown"


def list_notifications(db: Session, user: User, *, page: int, page_size: int, unread_only: bool):
    rows, total, unread = repository.list_for_user(
        db, user.id, offset=(page - 1) * page_size, limit=page_size, unread_only=unread_only
    )
    return rows, total, unread


def mark_notification_read(db: Session, user: User, notification_id: int, request_id: str | None) -> Notification | None:
    row = repository.get_for_user(db, user.id, notification_id, lock=True)
    if row is None:
        return None
    changed = repository.mark_read(db, user.id, notification_id, datetime.now(UTC))
    if changed:
        write_auth_audit(
            db,
            actor_id=user.id,
            action="notification.read",
            entity_type="notification",
            entity_id=str(row.id),
            result="success",
            details={"kind": row.kind},
            request_id=request_id,
        )
    db.commit()
    db.refresh(row)
    return row


def mark_all_notifications_read(db: Session, user: User, request_id: str | None) -> tuple[int, int]:
    count = repository.mark_all_read(db, user.id, datetime.now(UTC))
    if count:
        write_auth_audit(
            db,
            actor_id=user.id,
            action="notification.read_all",
            entity_type="notification",
            entity_id=None,
            result="success",
            details={"marked_read": count},
            request_id=request_id,
        )
    db.commit()
    return count, repository.unread_count(db, user.id)


def get_preferences(db: Session, user: User) -> NotificationPreference | None:
    return repository.preferences_for_user(db, user.id)


def update_preferences(db: Session, user: User, values: dict[str, object], request_id: str | None):
    current = repository.preferences_for_user(db, user.id)
    changes = {
        key: value
        for key, value in values.items()
        if value is not None and (current is None or getattr(current, key) != value)
    }
    if not changes:
        if current is not None:
            return current
        current = repository.upsert_preferences(db, user.id, {}, datetime.now(UTC))
        db.commit()
        return current
    result = repository.upsert_preferences(db, user.id, changes, datetime.now(UTC))
    write_auth_audit(
        db,
        actor_id=user.id,
        action="notification.preferences.update",
        entity_type="notification_preference",
        entity_id=str(user.id),
        result="success",
        details={"changed_fields": sorted(changes)},
        request_id=request_id,
    )
    db.commit()
    return result
