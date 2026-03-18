"""Download controller - HTTP endpoints for download operations."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from ..models.download_request import DownloadRequest
from ..models.download_response import (
    StartDownloadResponse,
    ProgressResponse,
    DownloadResultResponse,
    DeleteResponse,
)
from ..services.download_service import DownloadService
from ..services.interfaces.i_storage_manager import IStorageManager
from ..services.interfaces.i_task_repository import ITaskRepository
from ..core.exceptions import TaskNotFoundError
from ..core.sse_manager import get_sse_manager
from ..core.rate_limiter import get_rate_limiter


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


class DownloadController:
    def __init__(
        self,
        download_service: DownloadService,
        storage_manager: IStorageManager,
        task_repository: ITaskRepository,
    ) -> None:
        self._service = download_service
        self._storage_manager = storage_manager
        self._task_repository = task_repository
        self._sse_manager = get_sse_manager()
        self._rate_limiter = get_rate_limiter()

    def create_routes(self) -> APIRouter:
        router = APIRouter(prefix="/download", tags=["download"])

        @router.post("", response_model=StartDownloadResponse)
        async def start_download(req: DownloadRequest, request: Request):
            ip = _get_client_ip(request)
            if not self._rate_limiter.is_allowed(ip):
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Please wait before starting another download.",
                )
            return self._service.start_download(
                req.url, format_id=req.format_id, ip_address=ip
            )

        @router.get("/stream/{task_id}")
        async def stream_progress(task_id: str):
            async def event_generator():
                async for event in self._sse_manager.stream(task_id):
                    yield event

            return StreamingResponse(
                event_generator(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache, no-transform",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "Cache-Control",
                },
            )

        @router.get("/progress/{task_id}", response_model=ProgressResponse)
        async def get_progress(task_id: str):
            return self._service.get_progress(task_id)

        @router.get("/result/{task_id}", response_model=DownloadResultResponse)
        async def get_result(task_id: str):
            try:
                return self._service.get_result(task_id)
            except TaskNotFoundError as exc:
                raise HTTPException(status_code=404, detail=exc.message)

        @router.delete("/{task_id}", response_model=DeleteResponse)
        async def delete_download(task_id: str):
            success = self._service.delete_task(task_id)
            if not success:
                raise HTTPException(status_code=404, detail="Task not found")
            return DeleteResponse(message="Task deleted")

        return router
