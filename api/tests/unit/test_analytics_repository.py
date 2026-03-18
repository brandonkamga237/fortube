"""Unit tests for the analytics repository using an in-memory SQLite database."""

import pytest

from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository


@pytest.fixture
def repo(tmp_path) -> AnalyticsRepository:
    db = Database(str(tmp_path / "test.db"))
    return AnalyticsRepository(db)


class TestRecordEvent:
    def test_inserts_pending_event(self, repo):
        repo.record_event("task-1", "https://youtube.com/watch?v=abc", "1.2.3.4")
        recent = repo.get_recent(limit=1)
        assert len(recent) == 1
        assert recent[0]["taskId"] == "task-1"
        assert recent[0]["status"] == "pending"

    def test_video_url_stored(self, repo):
        url = "https://youtube.com/watch?v=xyz"
        repo.record_event("task-2", url, "1.1.1.1")
        recent = repo.get_recent(limit=1)
        assert recent[0]["videoUrl"] == url


class TestCompleteEvent:
    def test_completes_with_success(self, repo):
        repo.record_event("task-1", "https://youtube.com/watch?v=abc", "1.2.3.4")
        repo.complete_event("task-1", "success", country="France", city="Paris")
        overview = repo.get_overview()
        assert overview["totalDownloads"] == 1

    def test_completes_with_error(self, repo):
        repo.record_event("task-1", "https://youtube.com/watch?v=abc", "1.2.3.4")
        repo.complete_event(
            "task-1", "failed",
            error_message="Private video", error_type="private",
        )
        overview = repo.get_overview()
        assert overview["totalDownloads"] == 0  # only success counts

    def test_stores_format_and_duration(self, repo):
        repo.record_event("task-1", "https://youtube.com/watch?v=abc", "1.2.3.4")
        repo.complete_event(
            "task-1", "success",
            format_id="720p", video_duration=300, download_duration_ms=4500,
        )
        # verify it doesn't raise; data is stored (queried indirectly via overview)
        overview = repo.get_overview()
        assert overview["totalDownloads"] == 1


class TestGetOverview:
    def test_empty_db_returns_zeros(self, repo):
        overview = repo.get_overview()
        assert overview["totalDownloads"] == 0
        assert overview["downloadsToday"] == 0
        assert overview["uniqueIpsToday"] == 0
        assert overview["successRate"] == 0.0

    def test_success_rate_calculation(self, repo):
        repo.record_event("t1", "url1", "1.1.1.1")
        repo.complete_event("t1", "success")
        repo.record_event("t2", "url2", "2.2.2.2")
        repo.complete_event("t2", "failed")
        overview = repo.get_overview()
        assert overview["successRate"] == 50.0

    def test_status_breakdown_included(self, repo):
        repo.record_event("t1", "url1", "1.1.1.1")
        repo.complete_event("t1", "success")
        overview = repo.get_overview()
        assert "success" in overview["statusBreakdown"]


class TestGetDaily:
    def test_returns_list(self, repo):
        result = repo.get_daily(days=14)
        assert isinstance(result, list)

    def test_includes_today_after_success(self, repo):
        repo.record_event("t1", "url", "1.1.1.1")
        repo.complete_event("t1", "success")
        daily = repo.get_daily(days=1)
        assert len(daily) == 1
        assert daily[0]["count"] == 1


class TestGetCountries:
    def test_empty_returns_empty(self, repo):
        assert repo.get_countries() == []

    def test_returns_ranked_countries(self, repo):
        for i in range(3):
            repo.record_event(f"t{i}", f"url{i}", "1.1.1.1")
            repo.complete_event(f"t{i}", "success", country="France", city="Paris")
        repo.record_event("t9", "url9", "2.2.2.2")
        repo.complete_event("t9", "success", country="Germany", city="Berlin")

        countries = repo.get_countries(limit=2)
        assert countries[0]["country"] == "France"
        assert countries[0]["count"] == 3
        assert countries[1]["country"] == "Germany"


class TestGetRecent:
    def test_returns_most_recent_first(self, repo):
        repo.record_event("t1", "url1", "1.1.1.1")
        repo.record_event("t2", "url2", "2.2.2.2")
        recent = repo.get_recent(limit=10)
        # SQLite AUTOINCREMENT guarantees t2 is inserted after t1
        assert recent[0]["taskId"] == "t2"
        assert recent[1]["taskId"] == "t1"

    def test_respects_limit(self, repo):
        for i in range(5):
            repo.record_event(f"t{i}", f"url{i}", "1.1.1.1")
        assert len(repo.get_recent(limit=3)) == 3
