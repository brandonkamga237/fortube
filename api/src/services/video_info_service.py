"""Video info service implementation."""

from ..models.download_response import VideoInfoResponse
from ..services.interfaces.i_youtube_client import IYoutubeClient


class VideoInfoService:
    """
    Video information service.
    Handles business logic for retrieving video metadata.
    """

    def __init__(self, youtube_client: IYoutubeClient):
        self._youtube_client = youtube_client

    def get_info(self, url: str) -> VideoInfoResponse:
        """Get video information."""
        if not self._youtube_client.validate_url(url):
            raise ValueError("Invalid YouTube URL")

        info = self._youtube_client.extract_info(url)

        return VideoInfoResponse(
            title=info.title,
            thumbnail=info.thumbnail,
            duration=info.duration,
            uploader=info.uploader,
        )

    def validate_url(self, url: str) -> bool:
        """Validate if URL is supported."""
        return self._youtube_client.validate_url(url)
