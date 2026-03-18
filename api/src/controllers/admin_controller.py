"""Admin controller — analytics endpoints protected by a secret key."""

from fastapi import APIRouter, HTTPException, Header
from typing import Optional

from ..infrastructure.analytics_repository import AnalyticsRepository
from ..core.config import get_settings


def _require_admin(x_admin_key: Optional[str]) -> None:
    """Raise 401 if the provided key does not match the configured secret."""
    settings = get_settings()
    if not x_admin_key or x_admin_key != settings.admin_secret:
        raise HTTPException(status_code=401, detail="Unauthorized")


class AdminController:
    def __init__(self, analytics_repository: AnalyticsRepository) -> None:
        self._analytics = analytics_repository

    def create_routes(self) -> APIRouter:
        router = APIRouter(prefix="/admin", tags=["admin"])

        @router.get("/overview")
        async def overview(x_admin_key: Optional[str] = Header(default=None)):
            _require_admin(x_admin_key)
            return self._analytics.get_overview()

        @router.get("/daily")
        async def daily(
            days: int = 14,
            x_admin_key: Optional[str] = Header(default=None),
        ):
            _require_admin(x_admin_key)
            return self._analytics.get_daily(days=days)

        @router.get("/countries")
        async def countries(x_admin_key: Optional[str] = Header(default=None)):
            _require_admin(x_admin_key)
            return self._analytics.get_countries()

        @router.get("/recent")
        async def recent(x_admin_key: Optional[str] = Header(default=None)):
            _require_admin(x_admin_key)
            return self._analytics.get_recent()

        return router
