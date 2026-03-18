"""ITaskRepository interface - Contract for task persistence."""

from typing import Protocol, Optional
from ...models.download_task import DownloadTask


class ITaskRepository(Protocol):
    """
    Interface for download task persistence.
    Implement this to add support for different storage mechanisms
    (in-memory, database, Redis, etc.)
    """

    def add(self, task: DownloadTask) -> None:
        """
        Add a new task.
        
        Args:
            task: Task to add
        """

    def get(self, task_id: str) -> Optional[DownloadTask]:
        """
        Get task by ID.
        
        Args:
            task_id: Task identifier
            
        Returns:
            Task if found, None otherwise
        """

    def update(self, task: DownloadTask) -> None:
        """
        Update existing task.
        
        Args:
            task: Task with updated data
        """

    def delete(self, task_id: str) -> bool:
        """
        Delete task by ID.
        
        Args:
            task_id: Task identifier
            
        Returns:
            True if task was deleted
        """

    def get_all(self) -> list[DownloadTask]:
        """
        Get all tasks.
        
        Returns:
            List of all tasks
        """
