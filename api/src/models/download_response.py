"""Response DTOs for the ForTube API."""

from pydantic import BaseModel, Field
from typing import Optional
from typing_extensions import Annotated


class FormatOption(BaseModel):
    """A single downloadable quality tier."""
    id: str
    label: str
    height: Optional[int] = None
    ext: str = "mp4"
    filesize: Optional[int] = None
    is_default: bool = False


class FormatsResponse(BaseModel):
    """Response DTO for available formats."""
    title: str
    thumbnail: str
    duration: int
    uploader: str
    formats: list[FormatOption]


class ProgressResponse(BaseModel):
    """Response DTO for download progress."""
    progress: int
    status: str
    filename: Optional[str] = None
    thumbnail: Optional[str] = None
    title: Optional[str] = None
    uploader: Optional[str] = None
    duration: int = 0
    file_size: int = Field(default=0, serialization_alias='fileSize')
    speed: float = Field(default=0.0, serialization_alias='speed')
    eta: Optional[int] = Field(default=None, serialization_alias='eta')


class StartDownloadResponse(BaseModel):
    """Response DTO for starting a download."""
    task_id: Annotated[str, Field(serialization_alias='taskId')]
    status: str


class DownloadResultResponse(BaseModel):
    """Response DTO for download result."""
    status: str
    file_id: Annotated[Optional[str], Field(serialization_alias='fileId')] = None
    filename: Optional[str] = None
    thumbnail: Optional[str] = None
    title: Optional[str] = None
    uploader: Optional[str] = None
    duration: int = 0
    file_size: Annotated[int, Field(serialization_alias='fileSize')] = 0
    progress: Optional[int] = None
    error: Optional[str] = None


class VideoInfoResponse(BaseModel):
    """Response DTO for video information."""
    title: str
    thumbnail: str
    duration: int
    uploader: str


class StreamResponse(BaseModel):
    """Response DTO for streaming."""
    file_id: Annotated[str, Field(serialization_alias='fileId')]
    filename: str
    file_size: Annotated[int, Field(serialization_alias='fileSize')]


class DeleteResponse(BaseModel):
    """Response DTO for deletion."""
    message: str


class ErrorResponse(BaseModel):
    """Response DTO for errors."""
    detail: str
