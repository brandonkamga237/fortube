"""In-memory TTL cache for video metadata — avoids double yt-dlp calls."""

import time
import threading
from typing import Optional


class MetadataCache:
    """
    Caches VideoInfo objects keyed by URL.
    Entries expire after `ttl_seconds` (default 30 min).
    Thread-safe via a single lock.
    """

    def __init__(self, ttl_seconds: float = 1800.0) -> None:
        self._ttl = ttl_seconds
        self._store: dict[str, tuple[object, float]] = {}
        self._lock = threading.Lock()

    def get(self, url: str) -> Optional[object]:
        with self._lock:
            entry = self._store.get(url)
            if entry is None:
                return None
            value, ts = entry
            if time.monotonic() - ts > self._ttl:
                del self._store[url]
                return None
            return value

    def set(self, url: str, value: object) -> None:
        with self._lock:
            self._store[url] = (value, time.monotonic())

    def invalidate(self, url: str) -> None:
        with self._lock:
            self._store.pop(url, None)

    def size(self) -> int:
        with self._lock:
            return len(self._store)


_instance: MetadataCache | None = None
_lock = threading.Lock()


def get_metadata_cache() -> MetadataCache:
    global _instance
    if _instance is None:
        with _lock:
            if _instance is None:
                _instance = MetadataCache(ttl_seconds=1800.0)
    return _instance
