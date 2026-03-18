"""In-memory task repository implementation."""

import threading
from typing import Optional

from ..models.download_task import DownloadTask
from ..services.interfaces.i_task_repository import ITaskRepository


class InMemoryTaskRepository:
    """
    In-memory task repository implementation.
    This is the concrete implementation of ITaskRepository.
    Uses thread-safe dictionary for storage.
    """

    def __init__(self):
        self._tasks: dict[str, DownloadTask] = {}
        self._lock = threading.Lock()

    def add(self, task: DownloadTask) -> None:
        """Add a new task."""
        with self._lock:
            self._tasks[task.id] = task

    def get(self, task_id: str) -> Optional[DownloadTask]:
        """Get task by ID."""
        with self._lock:
            return self._tasks.get(task_id)

    def update(self, task: DownloadTask) -> None:
        """Update existing task."""
        with self._lock:
            if task.id in self._tasks:
                self._tasks[task.id] = task

    def delete(self, task_id: str) -> bool:
        """Delete task by ID."""
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                return True
            return False

    def get_all(self) -> list[DownloadTask]:
        """Get all tasks."""
        with self._lock:
            return list(self._tasks.values())
