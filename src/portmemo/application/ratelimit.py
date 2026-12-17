"""Sliding-window rate limiting for MCP calls, auth failures and denied-call logging."""

from __future__ import annotations

import threading
import time
from collections import deque


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: float = 60.0):
        self.limit = max(1, limit)
        self.window = window_seconds
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, *, now: float | None = None) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        current = time.monotonic() if now is None else now
        with self._lock:
            bucket = self._events.setdefault(key, deque())
            cutoff = current - self.window
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                retry = max(1, int(self.window - (current - bucket[0])) + 1)
                return False, retry
            bucket.append(current)
            if len(self._events) > 4096:
                stale = [k for k, v in self._events.items() if not v or v[-1] <= cutoff]
                for k in stale[: len(stale) // 2 or 1]:
                    self._events.pop(k, None)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


__all__ = ["SlidingWindowLimiter"]
