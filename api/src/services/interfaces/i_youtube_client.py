"""IYoutubeClient interface - Contract for video platform interactions."""

import threading
from typing import Protocol, Callable
from dataclasses import dataclass


@dataclass
class VideoInfo:
    """Video information data class."""
    title: str
    thumbnail: str
    duration: int
    uploader: str
    url: str


class IYoutubeClient(Protocol):
    """
    Interface for interacting with video platforms.
    Implement this to add support for new platforms (Vimeo, Dailymotion, etc.)
    """

    def extract_info(self, url: str) -> VideoInfo:
        """
        Extract video information without downloading.
        
        Args:
            url: Video URL
            
        Returns:
            VideoInfo object with video metadata
        """

    def download(
        self,
        url: str,
        output_path: str,
        progress_callback: Callable[[int], None] | None = None,
        cancel_event: threading.Event | None = None,
    ) -> str:
        """
        Download video to specified path.
        
        Args:
            url: Video URL
            output_path: Path where video should be saved
            progress_callback: Optional callback for progress updates
            
        Returns:
            Path to downloaded file
        """

    def validate_url(self, url: str) -> bool:
        """
        Check if URL is supported by this client.
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL is supported
        """
