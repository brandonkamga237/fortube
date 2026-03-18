"""Download Task Entity."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class TaskStatus(str, Enum):
    """Task status enumeration."""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ERROR = "error"


@dataclass
class DownloadTask:
    """
    Represents a download task entity.
    This is the core domain entity for tracking downloads.
    """
    id: str
    url: str
    status: TaskStatus = TaskStatus.PENDING
    progress: int = 0
    file_path: Optional[str] = None
    filename: Optional[str] = None
    thumbnail: Optional[str] = None
    title: Optional[str] = None
    uploader: Optional[str] = None
    duration: int = 0
    file_size: int = 0
    error: Optional[str] = None
    speed: float = 0.0
    eta: Optional[int] = None
    format_id: str = "best"

    def is_completed(self) -> bool:
        """Check if task is completed."""
        return self.status == TaskStatus.COMPLETED

    def is_error(self) -> bool:
        """Check if task has error."""
        return self.status == TaskStatus.ERROR

    def is_cancelled(self) -> bool:
        """Check if task was cancelled."""
        return self.status == TaskStatus.CANCELLED

    def is_running(self) -> bool:
        """Check if task is still running."""
        return self.status in (TaskStatus.PENDING, TaskStatus.DOWNLOADING)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "url": self.url,
            "status": self.status.value,
            "progress": self.progress,
            "filename": self.filename,
            "thumbnail": self.thumbnail,
            "title": self.title,
            "uploader": self.uploader,
            "duration": self.duration,
            "file_size": self.file_size,
            "error": self.error,
        }
