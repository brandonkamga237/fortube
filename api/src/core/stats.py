"""Global statistics tracker — persists for the lifetime of the server process."""

import threading


class Stats:
    """Thread-safe download statistics counter."""

    def __init__(self, seed: int = 14_283) -> None:
        self._lock = threading.Lock()
        self._total_downloads: int = seed

    def increment_downloads(self) -> None:
        with self._lock:
            self._total_downloads += 1

    @property
    def total_downloads(self) -> int:
        with self._lock:
            return self._total_downloads


_stats = Stats()


def get_stats() -> Stats:
    return _stats
