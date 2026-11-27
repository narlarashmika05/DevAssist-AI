"""In-memory sliding-window limiter for failed logins (brute-force protection).

Single-process only; behind several workers use Redis instead.
"""
import threading
import time
from collections import defaultdict, deque

from app.core.exceptions import AppError


class FailureLimiter:
    def __init__(self, max_failures: int, window_seconds: int = 60):
        self.max_failures = max_failures
        self.window = window_seconds
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque:
        q = self._hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        return q

    def check(self, key: str) -> None:
        if self.max_failures <= 0:
            return
        now = time.monotonic()
        with self._lock:
            q = self._prune(key, now)
            if len(q) >= self.max_failures:
                retry = int(self.window - (now - q[0])) + 1
                raise AppError(429, "Too many failed login attempts. Try again later.",
                               "RATE_LIMITED", headers={"Retry-After": str(retry)})

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._hits[key].append(time.monotonic())

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
