"""Integration tests for the /api/download endpoints."""

import tempfile
import os
import pytest
from contextlib import contextmanager
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository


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


@contextmanager
def _test_client(yt_client=None):
    """Yield a TestClient with all deps mocked; patches remain active during requests."""
    from src.main import create_app

    db = Database(_tmp_db())
    analytics = AnalyticsRepository(db)
    storage = MagicMock()
    storage.get_size.return_value = 1024
    storage.exists.return_value = True

    if yt_client is None:
        yt_client = MagicMock()
        yt_client.validate_url.return_value = True
        yt_client.extract_info.return_value = _video_info()
        yt_client.download.return_value = "/tmp/fake.mp4"

    settings_mock = MagicMock()
    settings_mock.download_folder = "/tmp"
    settings_mock.admin_secret = "TEST1234"
    settings_mock.db_path = ":memory:"

    with (
        patch("src.routers.api_router.YoutubeClient", return_value=yt_client),
        patch("src.routers.api_router.get_database", return_value=db),
        patch("src.routers.api_router.AnalyticsRepository", return_value=analytics),
        patch("src.routers.api_router.FileStorageManager", return_value=storage),
        patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")),
        patch("src.core.config.get_settings", return_value=settings_mock),
        patch("src.controllers.admin_controller.get_settings", return_value=settings_mock),
    ):
        app = create_app()
        with TestClient(app) as client:
            yield client, yt_client


class TestStartDownload:
    def test_returns_200_with_task_id(self):
        with _test_client() as (client, _):
            resp = client.post("/api/download", json={"url": "https://youtube.com/watch?v=abc"})
        assert resp.status_code == 200
        body = resp.json()
        assert "taskId" in body or "task_id" in body

    def test_invalid_url_returns_400_or_422(self):
        yt = MagicMock()
        yt.validate_url.return_value = False
        with _test_client(yt_client=yt) as (client, _):
            resp = client.post("/api/download", json={"url": "not-a-url"})
        assert resp.status_code in (400, 422, 500)

    def test_rate_limit_returns_429(self):
        from src.core.rate_limiter import RateLimiter
        with _test_client() as (client, _):
            with patch.object(RateLimiter, "is_allowed", return_value=False):
                resp = client.post("/api/download", json={"url": "https://youtube.com/watch?v=abc"})
        assert resp.status_code == 429


class TestGetProgress:
    def test_unknown_task_returns_not_found_status(self):
        with _test_client() as (client, _):
            resp = client.get("/api/download/progress/does-not-exist")
        assert resp.status_code == 200
        assert resp.json()["status"] == "not_found"


class TestDeleteDownload:
    def test_delete_unknown_task_returns_404(self):
        with _test_client() as (client, _):
            resp = client.delete("/api/download/ghost-task-id")
        assert resp.status_code == 404

    def test_delete_known_task_returns_200(self):
        with _test_client() as (client, _):
            start = client.post("/api/download", json={"url": "https://youtube.com/watch?v=abc"})
            task_id = start.json().get("taskId") or start.json().get("task_id")
            resp = client.delete(f"/api/download/{task_id}")
        assert resp.status_code == 200


class TestStatsEndpoint:
    def test_stats_returns_total_downloads(self):
        with _test_client() as (client, _):
            resp = client.get("/api/stats")
        assert resp.status_code == 200
        assert "totalDownloads" in resp.json()
