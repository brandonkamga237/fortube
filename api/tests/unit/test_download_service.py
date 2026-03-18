"""Unit tests for DownloadService with mocked YoutubeClient."""

import threading
import time
import tempfile
import os
import pytest
from unittest.mock import MagicMock, patch

from src.services.download_service import DownloadService
from src.models.download_task import TaskStatus
from src.infrastructure.task_repository import InMemoryTaskRepository
from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository


def _make_video_info(title="Test Video", duration=120, thumbnail="http://t.co/img", uploader="TestChannel"):
    info = MagicMock()
    info.title = title
    info.duration = duration
    info.thumbnail = thumbnail
    info.uploader = uploader
    return info


def _make_service(youtube_client=None, tmp_path=None):
    if youtube_client is None:
        youtube_client = MagicMock()
        youtube_client.validate_url.return_value = True
        youtube_client.extract_info.return_value = _make_video_info()
        youtube_client.download.return_value = "/tmp/fake.mp4"

    storage_manager = MagicMock()
    storage_manager.get_size.return_value = 1024 * 1024
    storage_manager.exists.return_value = True

    task_repo = InMemoryTaskRepository()
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db = Database(db_path)
    analytics = AnalyticsRepository(db)

    service = DownloadService(
        youtube_client=youtube_client,
        storage_manager=storage_manager,
        task_repository=task_repo,
        download_folder="/tmp",
        analytics_repository=analytics,
    )
    # Patch geo_lookup to avoid network calls in tests
    with patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")):
        pass

    return service, task_repo


class TestStartDownload:
    def test_returns_task_id(self):
        service, _ = _make_service()
        with patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")):
            resp = service.start_download("https://youtube.com/watch?v=abc")
        assert resp.task_id is not None
        assert resp.status == "started"

    def test_rejects_invalid_url(self):
        yt = MagicMock()
        yt.validate_url.return_value = False
        service, _ = _make_service(youtube_client=yt)
        with pytest.raises(ValueError):
            service.start_download("not-a-url")

    def test_task_created_in_repository(self):
        service, task_repo = _make_service()
        with patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")):
            resp = service.start_download("https://youtube.com/watch?v=abc")
        assert task_repo.get(resp.task_id) is not None


class TestGetProgress:
    def test_unknown_task_returns_not_found(self):
        service, _ = _make_service()
        result = service.get_progress("does-not-exist")
        assert result.status == "not_found"

    def test_known_task_returns_progress(self):
        service, task_repo = _make_service()
        with patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")):
            resp = service.start_download("https://youtube.com/watch?v=abc")
        # At this point the task exists even if thread hasn't run yet
        progress = service.get_progress(resp.task_id)
        assert progress.status in ("pending", "downloading", "completed", "error")


class TestDeleteTask:
    def test_delete_returns_true_for_known_task(self):
        service, _ = _make_service()
        with patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")):
            resp = service.start_download("https://youtube.com/watch?v=abc")
        assert service.delete_task(resp.task_id) is True

    def test_delete_returns_false_for_unknown_task(self):
        service, _ = _make_service()
        assert service.delete_task("ghost-id") is False


class TestCancelDownload:
    def test_cancel_existing_task(self):
        service, _ = _make_service()
        with patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")):
            resp = service.start_download("https://youtube.com/watch?v=abc")
        assert service.cancel_download(resp.task_id) is True

    def test_cancel_unknown_task_returns_false(self):
        service, _ = _make_service()
        assert service.cancel_download("no-such-task") is False
