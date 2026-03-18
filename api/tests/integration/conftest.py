"""Integration test conftest — FastAPI TestClient with mocked yt-dlp."""

import tempfile
import os
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


def _tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path

from src.main import create_app
from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository
from src.infrastructure.youtube_client import YoutubeClient


def _make_video_info(title="Test Video", duration=180, thumbnail="http://img.test/t.jpg", uploader="TestChan"):
    info = MagicMock()
    info.title = title
    info.duration = duration
    info.thumbnail = thumbnail
    info.uploader = uploader
    return info


def _make_format_option(fid="best", label="Best Quality", height=None, ext="mp4", filesize=None, is_default=True):
    opt = MagicMock()
    opt.id = fid
    opt.label = label
    opt.height = height
    opt.ext = ext
    opt.filesize = filesize
    opt.is_default = is_default
    return opt


@pytest.fixture(scope="module")
def mock_youtube_client():
    """A YoutubeClient mock that succeeds by default."""
    client = MagicMock(spec=YoutubeClient)
    client.validate_url.return_value = True
    client.extract_info.return_value = _make_video_info()
    client.download.return_value = "/tmp/fake_video.mp4"
    client.get_formats.return_value = (
        _make_video_info(),
        [_make_format_option()],
    )
    return client


@pytest.fixture(scope="module")
def app(mock_youtube_client):
    """FastAPI app with all infrastructure replaced by test doubles."""
    db = Database(_tmp_db())
    analytics = AnalyticsRepository(db)

    storage = MagicMock()
    storage.get_size.return_value = 1024
    storage.exists.return_value = True
    storage.get_file_iterator.return_value = iter([b"fake video bytes"])

    with (
        patch("src.routers.api_router.YoutubeClient", return_value=mock_youtube_client),
        patch("src.routers.api_router.get_database", return_value=db),
        patch("src.routers.api_router.AnalyticsRepository", return_value=analytics),
        patch("src.routers.api_router.FileStorageManager", return_value=storage),
        patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")),
        patch("src.core.config.get_settings") as mock_settings,
    ):
        settings = MagicMock()
        settings.download_folder = "/tmp"
        settings.admin_secret = "TEST1234"
        settings.db_path = ":memory:"
        mock_settings.return_value = settings

        yield create_app()


@pytest.fixture(scope="module")
def client(app):
    with TestClient(app) as c:
        yield c


ADMIN_KEY = "TEST1234"
