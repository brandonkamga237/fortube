"""Request DTOs for the ForTube API."""

import re
from pydantic import BaseModel, field_validator


class DownloadRequest(BaseModel):
    """Request DTO for starting a download."""
    url: str
    format_id: str = "best"

    @field_validator("url")
    @classmethod
    def validate_youtube_url(cls, v: str) -> str:
        """Validate YouTube URL."""
        youtube_patterns = [
            r"^https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+",
            r"^https?://(?:www\.)?youtube\.com/shorts/[\w-]+",
            r"^https?://youtu\.be/[\w-]+",
            r"^https?://(?:www\.)?youtube\.com/v/[\w-]+",
            r"^https?://(?:www\.)?youtube\.com/embed/[\w-]+",
        ]

        if not any(re.match(pattern, v) for pattern in youtube_patterns):
            raise ValueError("Veuillez entrer une URL YouTube valide")
        return v


class VideoInfoRequest(BaseModel):
    """Request DTO for getting video information."""
    url: str

    @field_validator("url")
    @classmethod
    def validate_youtube_url(cls, v: str) -> str:
        """Validate YouTube URL."""
        youtube_patterns = [
            r"^https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+",
            r"^https?://(?:www\.)?youtube\.com/shorts/[\w-]+",
            r"^https?://youtu\.be/[\w-]+",
        ]

        if not any(re.match(pattern, v) for pattern in youtube_patterns):
            raise ValueError("Veuillez entrer une URL YouTube valide")
        return v
