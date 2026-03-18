"""Download service - business logic for managing video downloads."""

import re
import uuid
import threading
import asyncio
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from ..models.download_task import DownloadTask, TaskStatus
from ..models.download_response import (
    StartDownloadResponse,
    ProgressResponse,
    DownloadResultResponse,
)
from ..services.interfaces.i_youtube_client import IYoutubeClient
from ..services.interfaces.i_storage_manager import IStorageManager
from ..services.interfaces.i_task_repository import ITaskRepository
from ..core.exceptions import TaskNotFoundError
from ..core.sse_manager import get_sse_manager
from ..core.stats import get_stats
from ..core.geolocation import lookup as geo_lookup
from ..core.metadata_cache import get_metadata_cache
from ..core.error_categorizer import categorize as categorize_error
from ..infrastructure.analytics_repository import AnalyticsRepository

# Bounded thread pool: avoids unbounded memory growth under load
_WORKER_POOL = ThreadPoolExecutor(
    max_workers=min(4, (os.cpu_count() or 2) + 2),
    thread_name_prefix="ft-dl",
)


class DownloadService:
    """Business logic for managing video downloads."""

    def __init__(
        self,
        youtube_client: IYoutubeClient,
        storage_manager: IStorageManager,
        task_repository: ITaskRepository,
        download_folder: str,
        analytics_repository: AnalyticsRepository,
    ) -> None:
        self._youtube_client = youtube_client
        self._storage_manager = storage_manager
        self._task_repository = task_repository
        self._download_folder = download_folder
        self._sse_manager = get_sse_manager()
        self._stats = get_stats()
        self._analytics = analytics_repository
        self._metadata_cache = get_metadata_cache()
        self._cancel_events: dict[str, threading.Event] = {}
        self._cancel_lock = threading.Lock()

    def start_download(
        self,
        url: str,
        format_id: str = "best",
        ip_address: str = "unknown",
    ) -> StartDownloadResponse:
        """Create and enqueue a new download task."""
        if not self._youtube_client.validate_url(url):
            raise ValueError("Invalid YouTube URL")

        task_id = str(uuid.uuid4())
        task = DownloadTask(id=task_id, url=url, status=TaskStatus.PENDING, format_id=format_id)
        self._task_repository.add(task)
        self._analytics.record_event(task_id, url, ip_address)

        cancel_event = threading.Event()
        with self._cancel_lock:
            self._cancel_events[task_id] = cancel_event

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        _WORKER_POOL.submit(self._run_download, task_id, url, format_id, loop, cancel_event, ip_address)

        return StartDownloadResponse(task_id=task_id, status="started")

    def cancel_download(self, task_id: str) -> bool:
        with self._cancel_lock:
            event = self._cancel_events.get(task_id)
        if event is not None:
            event.set()
            return True
        return False

    def get_progress(self, task_id: str) -> ProgressResponse:
        task = self._task_repository.get(task_id)
        if task is None:
            return ProgressResponse(progress=0, status="not_found")
        return ProgressResponse(
            progress=task.progress,
            status=task.status.value,
            filename=task.filename,
            thumbnail=task.thumbnail,
            title=task.title,
            uploader=task.uploader,
            duration=task.duration,
            file_size=task.file_size,
            speed=task.speed,
            eta=task.eta,
        )

    def get_result(self, task_id: str) -> DownloadResultResponse:
        task = self._task_repository.get(task_id)
        if task is None:
            raise TaskNotFoundError(f"Task {task_id} not found")
        if task.status == TaskStatus.ERROR:
            return DownloadResultResponse(status="error", error=task.error or "Download failed")
        if task.status == TaskStatus.COMPLETED:
            return DownloadResultResponse(
                status="completed",
                fileId=task.id,
                filename=task.filename,
                thumbnail=task.thumbnail,
                title=task.title,
                uploader=task.uploader,
                duration=task.duration,
                fileSize=task.file_size,
            )
        return DownloadResultResponse(status=task.status.value, progress=task.progress)

    def delete_task(self, task_id: str) -> bool:
        self.cancel_download(task_id)
        task = self._task_repository.get(task_id)
        if task and task.file_path:
            self._storage_manager.delete(task.file_path)
        deleted = self._task_repository.delete(task_id)
        with self._cancel_lock:
            self._cancel_events.pop(task_id, None)
        return deleted

    # -------------------------------------------------------------------------

    def _run_download(
        self,
        task_id: str,
        url: str,
        format_id: str,
        loop: asyncio.AbstractEventLoop | None,
        cancel_event: threading.Event,
        ip_address: str,
    ) -> None:
        task = self._task_repository.get(task_id)
        if not task:
            return

        country, city = geo_lookup(ip_address)
        started_at = time.monotonic()

        try:
            if cancel_event.is_set():
                task.status = TaskStatus.CANCELLED
                self._task_repository.update(task)
                self._emit_progress(task, loop)
                self._analytics.complete_event(task_id, "cancelled", country, city)
                return

            task.status = TaskStatus.DOWNLOADING
            self._task_repository.update(task)
            self._emit_progress(task, loop)

            # Use cached metadata if available to avoid a redundant yt-dlp call
            cached = self._metadata_cache.get(url)
            if cached is not None:
                info = cached
            else:
                info = self._youtube_client.extract_info(url)
                self._metadata_cache.set(url, info)

            task.title = info.title
            task.thumbnail = info.thumbnail
            task.duration = info.duration
            task.uploader = info.uploader
            self._emit_progress(task, loop)

            if cancel_event.is_set():
                task.status = TaskStatus.CANCELLED
                self._task_repository.update(task)
                self._emit_progress(task, loop)
                self._analytics.complete_event(task_id, "cancelled", country, city)
                return

            safe_title = re.sub(r"[^\w\s-]", "", task.title or "video")[:50]
            safe_title = re.sub(r"[-\s]+", "-", safe_title).strip("-") or "video"
            output_template = f"{self._download_folder}/{task_id}.%(ext)s"

            def on_progress(percent: int, speed: float, eta: Optional[int]) -> None:
                task.progress = percent
                task.speed = speed
                task.eta = eta
                self._task_repository.update(task)
                self._emit_progress(task, loop)

            file_path = self._youtube_client.download(
                url, output_template,
                format_id=format_id,
                progress_callback=on_progress,
                cancel_event=cancel_event,
            )

            task.file_path = file_path
            task.filename = f"{safe_title}.mp4"
            task.file_size = self._storage_manager.get_size(file_path)
            task.progress = 100
            task.speed = 0.0
            task.eta = 0
            task.status = TaskStatus.COMPLETED
            self._task_repository.update(task)
            self._emit_progress(task, loop)

            elapsed_ms = int((time.monotonic() - started_at) * 1000)
            self._stats.increment_downloads()
            self._analytics.complete_event(
                task_id, "success", country, city,
                download_duration_ms=elapsed_ms,
                video_duration=task.duration,
                format_id=format_id,
            )

        except Exception as exc:
            if cancel_event.is_set():
                task.status = TaskStatus.CANCELLED
                self._analytics.complete_event(task_id, "cancelled", country, city)
            else:
                user_msg, error_type = categorize_error(str(exc))
                task.status = TaskStatus.ERROR
                task.error = user_msg
                self._analytics.complete_event(
                    task_id, "failed", country, city,
                    error_message=user_msg,
                    error_type=error_type,
                )
            self._task_repository.update(task)
            self._emit_progress(task, loop)

    def _emit_progress(
        self,
        task: DownloadTask,
        loop: asyncio.AbstractEventLoop | None,
    ) -> None:
        if loop is None or not loop.is_running():
            return
        data = {
            "progress": task.progress,
            "status": task.status.value,
            "filename": task.filename,
            "thumbnail": task.thumbnail,
            "title": task.title,
            "uploader": task.uploader,
            "duration": task.duration,
            "fileSize": task.file_size,
            "speed": task.speed,
            "eta": task.eta,
            "error": task.error,
        }
        asyncio.run_coroutine_threadsafe(
            self._sse_manager.publish(task.id, data),
            loop,
        )
