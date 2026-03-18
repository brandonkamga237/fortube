"""Integration tests for the /api/admin endpoints."""

import tempfile
import os
import pytest
from contextlib import contextmanager
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository


ADMIN_SECRET = "TESTKEY8"


def _tmp_db() -> str:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return path


@contextmanager
def _admin_client(analytics: AnalyticsRepository):
    """Yield a (TestClient, ) tuple with admin endpoints wired to the given analytics."""
    from src.main import create_app

    db = Database(_tmp_db())
    storage = MagicMock()
    storage.get_size.return_value = 0
    storage.exists.return_value = False
    yt = MagicMock()
    yt.validate_url.return_value = True

    settings_mock = MagicMock()
    settings_mock.download_folder = "/tmp"
    settings_mock.admin_secret = ADMIN_SECRET
    settings_mock.db_path = ":memory:"

    with (
        patch("src.routers.api_router.YoutubeClient", return_value=yt),
        patch("src.routers.api_router.get_database", return_value=db),
        patch("src.routers.api_router.AnalyticsRepository", return_value=analytics),
        patch("src.routers.api_router.FileStorageManager", return_value=storage),
        patch("src.services.download_service.geo_lookup", return_value=("Local", "Local")),
        patch("src.core.config.get_settings", return_value=settings_mock),
        patch("src.controllers.admin_controller.get_settings", return_value=settings_mock),
    ):
        app = create_app()
        with TestClient(app) as client:
            yield client


@pytest.fixture
def seeded_analytics():
    db = Database(_tmp_db())
    analytics = AnalyticsRepository(db)
    analytics.record_event("t1", "https://youtube.com/watch?v=a", "1.1.1.1")
    analytics.complete_event("t1", "success", country="France", city="Paris")
    analytics.record_event("t2", "https://youtube.com/watch?v=b", "2.2.2.2")
    analytics.complete_event("t2", "failed", error_message="Private", error_type="private")
    return analytics


class TestAdminOverview:
    def test_missing_key_returns_401(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/overview")
        assert resp.status_code == 401

    def test_wrong_key_returns_401(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/overview", headers={"X-Admin-Key": "wrongkey"})
        assert resp.status_code == 401

    def test_correct_key_returns_200(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/overview", headers={"X-Admin-Key": ADMIN_SECRET})
        assert resp.status_code == 200
        body = resp.json()
        assert body["totalDownloads"] == 1  # only success counts

    def test_overview_has_expected_fields(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/overview", headers={"X-Admin-Key": ADMIN_SECRET})
        body = resp.json()
        for field in ("totalDownloads", "successRate", "downloadsToday", "uniqueIpsToday", "statusBreakdown"):
            assert field in body


class TestAdminDaily:
    def test_returns_list(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/daily", headers={"X-Admin-Key": ADMIN_SECRET})
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_unauthorized_returns_401(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/daily")
        assert resp.status_code == 401


class TestAdminCountries:
    def test_returns_country_list(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/countries", headers={"X-Admin-Key": ADMIN_SECRET})
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert data[0]["country"] == "France"


class TestAdminRecent:
    def test_returns_recent_events(self, seeded_analytics):
        with _admin_client(seeded_analytics) as client:
            resp = client.get("/api/admin/recent", headers={"X-Admin-Key": ADMIN_SECRET})
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1
