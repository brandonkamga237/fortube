"""Analytics repository — CRUD for download_events table."""

import threading
from datetime import datetime, timezone
from typing import Optional

from .database import Database


class AnalyticsRepository:
    """Stores and queries download event records."""

    def __init__(self, db: Database) -> None:
        self._db = db

    # ── Write ──────────────────────────────────────────────────────────────

    def record_event(self, task_id: str, video_url: str, ip_address: str) -> None:
        """Insert a new pending download event."""
        self._db.execute(
            """
            INSERT INTO download_events (task_id, video_url, ip_address, status)
            VALUES (?, ?, ?, 'pending')
            """,
            (task_id, video_url, ip_address),
        )

    def complete_event(
        self,
        task_id: str,
        status: str,
        country: str = "Unknown",
        city: str = "Unknown",
        error_message: Optional[str] = None,
        error_type: Optional[str] = None,
        format_id: Optional[str] = None,
        video_duration: Optional[int] = None,
        download_duration_ms: Optional[int] = None,
    ) -> None:
        """Update an event to its terminal status."""
        now = datetime.now(timezone.utc).isoformat()
        self._db.execute(
            """
            UPDATE download_events
            SET status = ?, country = ?, city = ?, error_message = ?, completed_at = ?,
                error_type = ?, format_id = ?, video_duration = ?, download_duration_ms = ?
            WHERE task_id = ?
            """,
            (status, country, city, error_message, now,
             error_type, format_id, video_duration, download_duration_ms, task_id),
        )

    # ── Queries ─────────────────────────────────────────────────────────────

    def get_overview(self) -> dict:
        """Return aggregate statistics."""
        total = self._db.fetchone(
            "SELECT COUNT(*) AS cnt FROM download_events WHERE status = 'success'"
        )
        today = self._db.fetchone(
            """
            SELECT COUNT(*) AS cnt FROM download_events
            WHERE status = 'success' AND DATE(created_at) = DATE('now')
            """
        )
        unique_ips_today = self._db.fetchone(
            """
            SELECT COUNT(DISTINCT ip_address) AS cnt FROM download_events
            WHERE DATE(created_at) = DATE('now')
            """
        )
        statuses = self._db.fetchall(
            "SELECT status, COUNT(*) AS cnt FROM download_events GROUP BY status"
        )
        status_map = {r["status"]: r["cnt"] for r in statuses}
        total_all = sum(status_map.values()) or 1
        success_cnt = status_map.get("success", 0)
        success_rate = round((success_cnt / total_all) * 100, 1)

        return {
            "totalDownloads": total["cnt"] if total else 0,
            "successRate": success_rate,
            "downloadsToday": today["cnt"] if today else 0,
            "uniqueIpsToday": unique_ips_today["cnt"] if unique_ips_today else 0,
            "statusBreakdown": status_map,
        }

    def get_daily(self, days: int = 14) -> list[dict]:
        """Return daily download counts for the last N days (success only)."""
        rows = self._db.fetchall(
            f"""
            SELECT DATE(created_at) AS date, COUNT(*) AS count
            FROM download_events
            WHERE status = 'success'
              AND created_at >= DATE('now', '-{days} days')
            GROUP BY DATE(created_at)
            ORDER BY date ASC
            """
        )
        return [{"date": r["date"], "count": r["count"]} for r in rows]

    def get_countries(self, limit: int = 10) -> list[dict]:
        """Return top countries by download count (success only)."""
        rows = self._db.fetchall(
            """
            SELECT country, COUNT(*) AS count
            FROM download_events
            WHERE status = 'success' AND country != 'Unknown'
            GROUP BY country
            ORDER BY count DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [{"country": r["country"], "count": r["count"]} for r in rows]

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Return the most recent download events."""
        rows = self._db.fetchall(
            """
            SELECT task_id, video_url, ip_address, country, city, status,
                   error_message, created_at
            FROM download_events
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [
            {
                "taskId": r["task_id"],
                "videoUrl": r["video_url"],
                "country": r["country"],
                "city": r["city"],
                "status": r["status"],
                "createdAt": r["created_at"],
            }
            for r in rows
        ]
