"""Bounded in-process login rate limiter for the single local API process."""

import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable


class LoginRateLimiter:
    def __init__(
        self,
        *,
        attempts: int = 5,
        window_seconds: int = 60,
        max_keys: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._attempts = attempts
        self._window = window_seconds
        self._max_keys = max_keys
        self._clock = clock
        self._events: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()

    def allow(self, key: str) -> tuple[bool, int]:
        now = self._clock()
        with self._lock:
            events = self._events.pop(key, deque())
            while events and now - events[0] >= self._window:
                events.popleft()
            if len(events) >= self._attempts:
                self._events[key] = events
                retry_after = max(1, int(self._window - (now - events[0])))
                return False, retry_after
            events.append(now)
            self._events[key] = events
            while len(self._events) > self._max_keys:
                self._events.popitem(last=False)
            return True, 0

    def clear(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)
