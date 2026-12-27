"""Same-origin authenticated websocket for bounded notification hints."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from ..api.v1.dependencies import SESSION_COOKIE
from ..core.config import ALLOWED_ORIGINS
from ..database.engine import get_session
from ..events.notifications import notification_hub
from ..services.auth import permission_codes, resolve_session

router = APIRouter()
REVALIDATE_SECONDS = 15


def _authorized(db: Session, token: str | None):
    context = resolve_session(db, token)
    if context is None or "notifications:own" not in permission_codes(context.user):
        return None
    return context


def _authorized_user_id_and_end_read(db: Session, token: str | None) -> int | None:
    """Revalidate a socket session without keeping a PostgreSQL read transaction open."""
    context = _authorized(db, token)
    user_id = context.user.id if context is not None else None
    # A WebSocket can live for hours. End the auth-only transaction before waiting
    # for another event so the request-scoped Session does not pin an idle transaction.
    db.rollback()
    return user_id


@router.websocket("/ws/events")
async def notification_events(websocket: WebSocket, db: Session = Depends(get_session)) -> None:
    if websocket.headers.get("origin") not in ALLOWED_ORIGINS:
        await websocket.close(code=4403, reason="Origin is not allowed")
        return
    token = websocket.cookies.get(SESSION_COOKIE)
    if not token:
        await websocket.close(code=4401, reason="Authentication is required")
        return
    subscription = None
    try:
        user_id = _authorized_user_id_and_end_read(db, token)
        if user_id is None:
            await websocket.close(code=4401, reason="Authentication is required")
            return
        subscription = notification_hub.subscribe(user_id, asyncio.get_running_loop())
        if subscription is None:
            await websocket.close(code=4429, reason="Connection limit reached")
            return
        await websocket.accept()
        while True:
            try:
                payload = await asyncio.wait_for(subscription.queue.get(), timeout=REVALIDATE_SECONDS)
            except TimeoutError:
                db.expire_all()
                if _authorized_user_id_and_end_read(db, token) != user_id:
                    await websocket.close(code=4401, reason="Session is no longer active")
                    return
                await websocket.send_json(
                    {"type": "heartbeat", "occurred_at": datetime.now(UTC).isoformat().replace("+00:00", "Z")}
                )
                continue
            if payload is None:
                await websocket.close(code=1013, reason="Client fell behind; reconcile notifications")
                return
            db.expire_all()
            if _authorized_user_id_and_end_read(db, token) != user_id:
                await websocket.close(code=4401, reason="Session is no longer active")
                return
            await websocket.send_json(payload)
    except WebSocketDisconnect:
        return
    finally:
        if subscription is not None:
            notification_hub.unsubscribe(subscription)
