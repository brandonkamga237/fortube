"""IDownloadService interface - Contract for download operations."""

from typing import Protocol, Optional
from ...models.download_task import DownloadTask
from ...models.download_response import (
    StartDownloadResponse,
    ProgressResponse,
    DownloadResultResponse,
)


class IDownloadService(Protocol):
    """
    Interface for download operations.
    Defines the contract for managing video downloads.
    """

    def start_download(self, url: str) -> StartDownloadResponse:
        """
        Start a new download.
        
        Args:
            url: Video URL to download
            
        Returns:
            Response with task ID and status
        """

    def get_progress(self, task_id: str) -> ProgressResponse:
        """
        Get download progress.
        
        Args:
            task_id: Task identifier
            
        Returns:
            Progress information
        """

    def get_result(self, task_id: str) -> DownloadResultResponse:
        """
        Get download result.
        
        Args:
            task_id: Task identifier
            
        Returns:
            Download result (completed or in progress)
        """

    def delete_task(self, task_id: str) -> bool:
        """
        Delete a download task.
        
        Args:
            task_id: Task identifier
            
        Returns:
            True if task was deleted
        """
