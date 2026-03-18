"""Service interfaces module."""

from .i_youtube_client import IYoutubeClient, VideoInfo
from .i_storage_manager import IStorageManager
from .i_task_repository import ITaskRepository
from .i_download_service import IDownloadService

__all__ = [
    "IYoutubeClient",
    "VideoInfo",
    "IStorageManager",
    "ITaskRepository",
    "IDownloadService",
]
