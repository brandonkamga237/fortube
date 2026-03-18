"""Sliding-window rate limiter — per-IP, in-memory, thread-safe."""

import time
import threading


class RateLimiter:
    """
    Allows at most `max_requests` per `window_seconds` per key (IP address).
    Uses a sliding window backed by a list of timestamps.
    """

    def __init__(self, max_requests: int = 5, window_seconds: float = 60.0) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._buckets: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            ts = self._buckets.get(key, [])
            ts = [t for t in ts if now - t < self._window]
            if len(ts) >= self._max:
                self._buckets[key] = ts
                return False
            ts.append(now)
            self._buckets[key] = ts
            return True

    def remaining(self, key: str) -> int:
        now = time.monotonic()
        with self._lock:
            ts = [t for t in self._buckets.get(key, []) if now - t < self._window]
            return max(0, self._max - len(ts))


_instance: RateLimiter | None = None
_lock = threading.Lock()


def get_rate_limiter() -> RateLimiter:
    global _instance
    if _instance is None:
        with _lock:
            if _instance is None:
                _instance = RateLimiter(max_requests=5, window_seconds=60.0)
    return _instance
