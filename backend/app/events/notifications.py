"""Bounded post-commit notification signals for authenticated local clients."""

from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from ..models.security import Notification

MAX_CONNECTIONS = 64
MAX_CONNECTIONS_PER_USER = 4
MAX_QUEUE_SIZE = 32


@dataclass(frozen=True, slots=True)
class NotificationSignal:
    user_id: int
    event_id: str
    occurred_at: datetime
    notification_id: int
    incident_id: int | None
    alert_id: int | None
    severity: str

    def to_payload(self) -> dict[str, Any]:
        severity = self.severity if self.severity in {"low", "medium", "high", "critical"} else "unknown"
        message = "A security incident is ready for review." if self.incident_id else "A security alert is ready for review."
        return {
            "type": "notification.created",
            "id": self.event_id,
            "occurred_at": self.occurred_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
            "data": {
                "notification_id": self.notification_id,
                "incident_id": self.incident_id,
                "alert_id": self.alert_id,
                "severity": severity,
                "message": message,
            },
        }


@dataclass(slots=True)
class Subscription:
    user_id: int
    loop: asyncio.AbstractEventLoop
    queue: asyncio.Queue[dict[str, Any] | None]
    closed: bool = False


class NotificationHub:
    """A bounded signal bus; consumers reconcile durable rows over REST."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._subscriptions: set[int] = set()
        self._by_user: dict[int, set[int]] = {}
        self._items: dict[int, Subscription] = {}
        self._next_id = 1

    @property
    def connection_count(self) -> int:
        with self._lock:
            return len(self._items)

    def subscribe(self, user_id: int, loop: asyncio.AbstractEventLoop) -> Subscription | None:
        with self._lock:
            user_subscriptions = self._by_user.get(user_id, set())
            if len(self._items) >= MAX_CONNECTIONS or len(user_subscriptions) >= MAX_CONNECTIONS_PER_USER:
                return None
            identifier = self._next_id
            self._next_id += 1
            subscription = Subscription(user_id, loop, asyncio.Queue(maxsize=MAX_QUEUE_SIZE))
            self._items[identifier] = subscription
            self._by_user.setdefault(user_id, set()).add(identifier)
            self._subscriptions.add(identifier)
            return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        with self._lock:
            identifier = next(
                (key for key, value in self._items.items() if value is subscription),
                None,
            )
            if identifier is None:
                return
            self._items.pop(identifier, None)
            self._subscriptions.discard(identifier)
            user_subscriptions = self._by_user.get(subscription.user_id)
            if user_subscriptions is not None:
                user_subscriptions.discard(identifier)
                if not user_subscriptions:
                    self._by_user.pop(subscription.user_id, None)

    def publish(self, notification: Notification) -> None:
        """Publish only after the creating transaction committed."""
        if notification.id is None or notification.created_at is None:
            return
        severity_value = notification.payload_json.get("severity")
        signal = NotificationSignal(
            user_id=notification.user_id,
            event_id=str(notification.id),
            occurred_at=notification.created_at,
            notification_id=notification.id,
            incident_id=notification.incident_id,
            alert_id=notification.alert_id,
            severity=severity_value if isinstance(severity_value, str) else "unknown",
        )
        payload = signal.to_payload()
        with self._lock:
            subscriptions = [item for item in self._items.values() if item.user_id == notification.user_id]
        for subscription in subscriptions:
            try:
                subscription.loop.call_soon_threadsafe(self._enqueue, subscription, payload)
            except RuntimeError:
                self.unsubscribe(subscription)

    def _enqueue(self, subscription: Subscription, payload: dict[str, Any]) -> None:
        if subscription.closed:
            return
        if subscription.queue.full():
            subscription.closed = True
            while not subscription.queue.empty():
                try:
                    subscription.queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
            try:
                subscription.queue.put_nowait(None)
            except asyncio.QueueFull:
                pass
            return
        subscription.queue.put_nowait(payload)


notification_hub = NotificationHub()
