"""SQLite database manager — creates tables and provides a connection factory."""

import sqlite3
import threading
from pathlib import Path


class Database:
    """Thread-safe SQLite wrapper with automatic schema migration."""

    _CREATE_TABLE = """
    CREATE TABLE IF NOT EXISTS download_events (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id        TEXT    NOT NULL,
        video_url      TEXT    NOT NULL DEFAULT '',
        ip_address     TEXT    NOT NULL DEFAULT 'unknown',
        country        TEXT    NOT NULL DEFAULT 'Unknown',
        city           TEXT    NOT NULL DEFAULT 'Unknown',
        status         TEXT    NOT NULL DEFAULT 'pending',
        error_message  TEXT,
        created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        completed_at   DATETIME
    )
    """

    _CREATE_INDEX = """
    CREATE INDEX IF NOT EXISTS idx_created_at ON download_events (created_at)
    """

    def __init__(self, db_path: str) -> None:
        self._path = db_path
        self._local = threading.local()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self._path, check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
        return self._local.conn

    # Columns added after initial release — applied via ALTER TABLE
    _NEW_COLUMNS: list[tuple[str, str]] = [
        ("user_agent", "TEXT"),
        ("format_id", "TEXT"),
        ("video_duration", "INTEGER"),
        ("download_duration_ms", "INTEGER"),
        ("error_type", "TEXT"),
    ]

    def _init_schema(self) -> None:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(self._CREATE_TABLE)
        conn.execute(self._CREATE_INDEX)
        # Idempotent migrations — ignore "duplicate column" errors
        for col_name, col_type in self._NEW_COLUMNS:
            try:
                conn.execute(f"ALTER TABLE download_events ADD COLUMN {col_name} {col_type}")
            except sqlite3.OperationalError:
                pass
        conn.commit()
        conn.close()

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        conn = self._connect()
        cursor = conn.execute(sql, params)
        conn.commit()
        return cursor

    def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        conn = self._connect()
        return conn.execute(sql, params).fetchall()

    def fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        conn = self._connect()
        return conn.execute(sql, params).fetchone()


_instance: Database | None = None
_lock = threading.Lock()


def get_database() -> Database:
    """Return the application-wide Database singleton."""
    global _instance
    if _instance is None:
        with _lock:
            if _instance is None:
                from ..core.config import get_settings
                _instance = Database(get_settings().db_path)
    return _instance
