"""Owner-scoped notification and preference API."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...database.engine import get_session
from ...models.security import Notification
from ...schemas.notifications import (
    NotificationPage,
    NotificationPreferencesRead,
    NotificationPreferencesUpdate,
    NotificationRead,
    NotificationReadAllResult,
)
from ...services import notifications as service
from .dependencies import AuthAPIError, AuthContext, request_id, require_csrf, require_permission

router = APIRouter(prefix="/api/v1", tags=["notifications"])


def _read(notification: Notification) -> NotificationRead:
    return NotificationRead(
        id=notification.id,
        kind=notification.kind,
        severity=service.severity_of(notification),
        message=service.safe_message(notification),
        incident_id=notification.incident_id,
        alert_id=notification.alert_id,
        created_at=notification.created_at,
        read_at=notification.read_at,
    )


def _preferences_read(row) -> NotificationPreferencesRead:
    if row is None:
        return NotificationPreferencesRead()
    return NotificationPreferencesRead(min_severity=row.min_severity, sound_enabled=row.sound_enabled)


@router.get("/notifications", response_model=NotificationPage)
def list_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    unread_only: bool = Query(default=False),
    context: AuthContext = Depends(require_permission("notifications:own")),
    db: Session = Depends(get_session),
) -> NotificationPage:
    rows, total, unread = service.list_notifications(
        db, context.user, page=page, page_size=page_size, unread_only=unread_only
    )
    return NotificationPage(items=[_read(row) for row in rows], total=total, unread_count=unread, page=page, page_size=page_size)


@router.post("/notifications/{notification_id}/read", response_model=NotificationRead)
def mark_read(
    notification_id: int,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("notifications:own")),
    db: Session = Depends(get_session),
) -> NotificationRead:
    if notification_id < 1:
        raise AuthAPIError(404, "not_found", "The notification was not found.")
    row = service.mark_notification_read(db, context.user, notification_id, request_id_value)
    if row is None:
        raise AuthAPIError(404, "not_found", "The notification was not found.")
    return _read(row)


@router.post("/notifications/read-all", response_model=NotificationReadAllResult)
def mark_all_read(
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("notifications:own")),
    db: Session = Depends(get_session),
) -> NotificationReadAllResult:
    count, unread = service.mark_all_notifications_read(db, context.user, request_id_value)
    return NotificationReadAllResult(marked_read=count, unread_count=unread)


@router.get("/notification-preferences", response_model=NotificationPreferencesRead)
def get_preferences(
    context: AuthContext = Depends(require_permission("notifications:own")),
    db: Session = Depends(get_session),
) -> NotificationPreferencesRead:
    return _preferences_read(service.get_preferences(db, context.user))


@router.patch("/notification-preferences", response_model=NotificationPreferencesRead)
def update_preferences(
    payload: NotificationPreferencesUpdate,
    request_id_value: str | None = Depends(request_id),
    _: AuthContext = Depends(require_csrf),
    context: AuthContext = Depends(require_permission("notifications:own")),
    db: Session = Depends(get_session),
) -> NotificationPreferencesRead:
    row = service.update_preferences(db, context.user, payload.model_dump(exclude_unset=True), request_id_value)
    return _preferences_read(row)
