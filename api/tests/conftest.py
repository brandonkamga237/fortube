"""Root conftest — shared fixtures used by both unit and integration tests."""

import pytest
import tempfile
import os

from src.infrastructure.database import Database
from src.infrastructure.analytics_repository import AnalyticsRepository


@pytest.fixture
def in_memory_db(tmp_path) -> Database:
    """Return a fully initialised Database backed by a temporary file."""
    db_path = str(tmp_path / "test.db")
    db = Database(db_path)
    return db


@pytest.fixture
def analytics(in_memory_db: Database) -> AnalyticsRepository:
    """Return an AnalyticsRepository wired to the test database."""
    return AnalyticsRepository(in_memory_db)
