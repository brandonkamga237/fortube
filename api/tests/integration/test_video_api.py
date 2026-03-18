"""Integration tests for the /api/formats and /api/preview endpoints."""

import tempfile
import os
import pytest
from contextlib import contextmanager
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository
from src.infrastructure.task_repository import InMemoryTaskRepository
from src.models.download_task import DownloadTask, TaskStatus


def _tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path


def _video_info(title="Test Video", duration=180, thumbnail="http://img/t.jpg", uploader="Chan"):
    info = MagicMock()
    info.title = title
    info.duration = duration
    info.thumbnail = thumbnail
    info.uploader = uploader
    return info


def _format_option(fid="best", label="Best Quality", height=None, ext="mp4", filesize=None, is_default=True):
    opt = MagicMock()
    opt.id = fid
    opt.label = label
    opt.height = height
    opt.ext = ext
    opt.filesize = filesize
    opt.is_default = is_default
    return opt


@contextmanager
def _test_client(yt_client=None, task_repo=None):
    """Yield a TestClient with all deps mocked; patches remain active during requests."""
    from src.main import create_app

    db = Database(_tmp_db())
    analytics = AnalyticsRepository(db)

    if task_repo is None:
        task_repo = InMemoryTaskRepository()

    storage = MagicMock()
    storage.get_size.return_value = 1024
    storage.exists.return_value = True
    storage.get_file_iterator.return_value = iter([b"fake"])

    if yt_client is None:
        yt_client = MagicMock()
        yt_client.validate_url.return_value = True
        yt_client.extract_info.return_value = _video_info()
        yt_client.download.return_value = "/tmp/fake.mp4"
        yt_client.get_formats.return_value = (
            _video_info(),
            [
                _format_option("best", "Best Quality", is_default=True),
                _format_option("720p", "720p", height=720, is_default=False),
            ],
        )

    settings_mock = MagicMock()
    settings_mock.download_folder = "/tmp"
    settings_mock.admin_secret = "TEST1234"
    settings_mock.db_path = ":memory:"

    with (
        patch("src.routers.api_router.YoutubeClient", return_value=yt_client),
        patch("src.routers.api_router.get_database", return_value=db),
        patch("src.routers.api_router.AnalyticsRepository", return_value=analytics),
        patch("src.routers.api_router.FileStorageManager", return_value=storage),
        patch("src.routers.api_router.InMemoryTaskRepository", return_value=task_repo),
        patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")),
        patch("src.core.config.get_settings", return_value=settings_mock),
        patch("src.controllers.admin_controller.get_settings", return_value=settings_mock),
    ):
        app = create_app()
        with TestClient(app) as client:
            yield client, yt_client, storage


class TestFormatsEndpoint:
    def test_returns_formats_for_valid_url(self):
        with _test_client() as (client, _, __):
            resp = client.get("/api/formats?url=https://youtube.com/watch?v=abc")
        assert resp.status_code == 200
        body = resp.json()
        assert "formats" in body
        assert len(body["formats"]) == 2

    def test_formats_contain_expected_fields(self):
        with _test_client() as (client, _, __):
            resp = client.get("/api/formats?url=https://youtube.com/watch?v=abc")
        fmt = resp.json()["formats"][0]
        for field in ("id", "label", "ext", "is_default"):
            assert field in fmt

    def test_youtube_client_error_returns_400(self):
        yt = MagicMock()
        yt.validate_url.return_value = True
        yt.get_formats.side_effect = Exception("yt-dlp error")
        with _test_client(yt_client=yt) as (client, _, __):
            resp = client.get("/api/formats?url=https://youtube.com/watch?v=abc")
        assert resp.status_code == 400

    def test_missing_url_param_returns_422(self):
        with _test_client() as (client, _, __):
            resp = client.get("/api/formats")
        assert resp.status_code == 422


class TestPreviewEndpoint:
    def test_preview_unknown_file_returns_404(self):
        with _test_client() as (client, _, __):
            resp = client.get("/api/preview/does-not-exist")
        assert resp.status_code == 404

    def test_preview_with_range_header_returns_206(self):
        # Write a real temp file so the open() call in iter_range works
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        tmp.write(b"A" * 4096)
        tmp.flush()
        tmp.close()

        try:
            task_repo = InMemoryTaskRepository()
            task = DownloadTask(
                id="preview-task",
                url="https://youtube.com/watch?v=x",
                status=TaskStatus.COMPLETED,
            )
            task.file_path = tmp.name
            task.filename = "video.mp4"
            task_repo.add(task)

            storage = MagicMock()
            storage.get_size.return_value = 4096
            storage.exists.return_value = True

            with _test_client(task_repo=task_repo) as (client, _, __):
                resp = client.get(
                    "/api/preview/preview-task",
                    headers={"Range": "bytes=0-1023"},
                )
            assert resp.status_code == 206
            assert "Content-Range" in resp.headers
        finally:
            os.unlink(tmp.name)
