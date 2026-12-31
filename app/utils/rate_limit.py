"""Frein aux essais de mots de passe, en mémoire : valable pour un seul processus serveur."""

import time
from collections import defaultdict, deque
from threading import Lock

from app.core.config import get_settings
from app.core.errors import ApiError


class FailureLimiter:
    def __init__(self):
        self._failures: dict[str, deque] = defaultdict(deque)
        self._lock = Lock()

    def _recent(self, key: str) -> deque:
        queue, limit = self._failures[key], time.monotonic() - get_settings().login_window_seconds
        while queue and queue[0] < limit:
            queue.popleft()
        return queue

    def check(self, key: str) -> None:
        with self._lock:
            if len(self._recent(key)) >= get_settings().login_max_failures:
                raise ApiError(429, "too_many_attempts", "Trop d'essais. Réessayez dans quelques minutes.")

    def fail(self, key: str) -> None:
        with self._lock:
            if len(self._failures) > 10_000:
                self._failures.clear()
            self._recent(key).append(time.monotonic())

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._failures.clear()
            else:
                self._failures.pop(key, None)


login_limiter = FailureLimiter()
