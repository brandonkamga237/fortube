"""API Router - Aggregates all route controllers."""

from fastapi import APIRouter

from ..controllers.download_controller import DownloadController
from ..controllers.video_controller import VideoController
from ..controllers.admin_controller import AdminController
from ..services.download_service import DownloadService
from ..services.video_info_service import VideoInfoService
from ..infrastructure.youtube_client import YoutubeClient
from ..infrastructure.storage_manager import FileStorageManager
from ..infrastructure.task_repository import InMemoryTaskRepository
from ..infrastructure.database import get_database
from ..infrastructure.analytics_repository import AnalyticsRepository
from ..core.config import get_settings
from ..core.stats import get_stats


def create_router() -> APIRouter:
    """Create and configure the main API router."""
    router = APIRouter(prefix="/api")

    settings = get_settings()

    # Infrastructure
    youtube_client = YoutubeClient()
    storage_manager = FileStorageManager(settings.download_folder)
    task_repository = InMemoryTaskRepository()
    db = get_database()
    analytics_repository = AnalyticsRepository(db)

    # Services
    download_service = DownloadService(
        youtube_client=youtube_client,
        storage_manager=storage_manager,
        task_repository=task_repository,
        download_folder=settings.download_folder,
        analytics_repository=analytics_repository,
    )

    video_info_service = VideoInfoService(youtube_client=youtube_client)

    # Controllers
    download_controller = DownloadController(
        download_service=download_service,
        storage_manager=storage_manager,
        task_repository=task_repository,
    )

    video_controller = VideoController(
        video_info_service=video_info_service,
        storage_manager=storage_manager,
        task_repository=task_repository,
        youtube_client=youtube_client,
    )

    admin_controller = AdminController(analytics_repository=analytics_repository)

    # Routes
    router.include_router(download_controller.create_routes())
    router.include_router(video_controller.create_routes())
    router.include_router(admin_controller.create_routes())

    # Stats endpoint
    stats = get_stats()

    @router.get("/stats")
    async def get_platform_stats():
        return {"totalDownloads": stats.total_downloads}

    return router
