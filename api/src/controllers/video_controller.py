"""Video controller - HTTP endpoints for video operations."""

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse, Response

from ..models.download_request import VideoInfoRequest
from ..models.download_response import VideoInfoResponse, FormatsResponse, FormatOption
from ..services.video_info_service import VideoInfoService
from ..services.interfaces.i_storage_manager import IStorageManager
from ..services.interfaces.i_task_repository import ITaskRepository
from ..core.exceptions import TaskNotFoundError, FileNotFoundError
from ..infrastructure.youtube_client import YoutubeClient
from ..core.metadata_cache import get_metadata_cache


class VideoController:
    def __init__(
        self,
        video_info_service: VideoInfoService,
        storage_manager: IStorageManager,
        task_repository: ITaskRepository,
        youtube_client: YoutubeClient | None = None,
    ):
        self._video_service = video_info_service
        self._storage_manager = storage_manager
        self._task_repository = task_repository
        self._youtube_client = youtube_client
        self._metadata_cache = get_metadata_cache()

    def create_routes(self) -> APIRouter:
        router = APIRouter(prefix="", tags=["video"])

        @router.get("/formats", response_model=FormatsResponse)
        async def get_formats(url: str = Query(...)):
            """Fetch available quality tiers for a URL (result is cached 30 min)."""
            if self._youtube_client is None:
                raise HTTPException(status_code=503, detail="Format service unavailable")
            try:
                video_info, options = self._youtube_client.get_formats(url)
                # Cache the metadata for the subsequent download call
                self._metadata_cache.set(url, video_info)
                return FormatsResponse(
                    title=video_info.title,
                    thumbnail=video_info.thumbnail,
                    duration=video_info.duration,
                    uploader=video_info.uploader,
                    formats=[
                        FormatOption(
                            id=f.id, label=f.label, height=f.height,
                            ext=f.ext, filesize=f.filesize, is_default=f.is_default,
                        )
                        for f in options
                    ],
                )
            except Exception as exc:
                raise HTTPException(status_code=400, detail=str(exc))

        @router.get("/info", response_model=VideoInfoResponse)
        async def get_video_info(url: str = Query(...)):
            return self._video_service.get_info(url)

        @router.get("/stream/{file_id}")
        async def stream_video(file_id: str):
            """Stream/download a video file (attachment disposition)."""
            task = self._task_repository.get(file_id)
            if task is None:
                raise HTTPException(status_code=404, detail="File not found")
            if not task.file_path or not self._storage_manager.exists(task.file_path):
                raise HTTPException(status_code=404, detail="File not found or expired")

            file_size = self._storage_manager.get_size(task.file_path)

            def iter_file():
                try:
                    for chunk in self._storage_manager.get_file_iterator(task.file_path):
                        yield chunk
                except Exception:
                    pass

            return StreamingResponse(
                iter_file(),
                media_type="video/mp4",
                headers={
                    "Content-Disposition": f'attachment; filename="{task.filename}"',
                    "Content-Length": str(file_size),
                },
            )

        @router.get("/preview/{file_id}")
        async def preview_video(file_id: str, request: Request):
            """
            Serve a video inline with byte-range support for in-browser playback.
            Supports the HTTP Range header so the HTML5 video player can seek.
            """
            task = self._task_repository.get(file_id)
            if task is None:
                raise HTTPException(status_code=404, detail="File not found")
            if not task.file_path or not self._storage_manager.exists(task.file_path):
                raise HTTPException(status_code=404, detail="File not found or expired")

            file_size = self._storage_manager.get_size(task.file_path)
            range_header = request.headers.get("Range")

            if range_header:
                # Parse "bytes=start-end"
                try:
                    range_val = range_header.replace("bytes=", "").strip()
                    start_str, end_str = range_val.split("-")
                    start = int(start_str)
                    end = int(end_str) if end_str else file_size - 1
                    end = min(end, file_size - 1)
                    chunk_size = end - start + 1
                except Exception:
                    raise HTTPException(status_code=416, detail="Invalid range")

                def iter_range():
                    with open(task.file_path, "rb") as f:
                        f.seek(start)
                        remaining = chunk_size
                        while remaining > 0:
                            data = f.read(min(8192, remaining))
                            if not data:
                                break
                            remaining -= len(data)
                            yield data

                return StreamingResponse(
                    iter_range(),
                    status_code=206,
                    media_type="video/mp4",
                    headers={
                        "Content-Range": f"bytes {start}-{end}/{file_size}",
                        "Accept-Ranges": "bytes",
                        "Content-Length": str(chunk_size),
                        "Content-Disposition": f'inline; filename="{task.filename}"',
                    },
                )

            def iter_full():
                try:
                    for chunk in self._storage_manager.get_file_iterator(task.file_path):
                        yield chunk
                except Exception:
                    pass

            return StreamingResponse(
                iter_full(),
                media_type="video/mp4",
                headers={
                    "Content-Length": str(file_size),
                    "Accept-Ranges": "bytes",
                    "Content-Disposition": f'inline; filename="{task.filename}"',
                },
            )

        @router.delete("/file/{file_id}")
        async def delete_file(file_id: str):
            task = self._task_repository.get(file_id)
            if task is None:
                raise HTTPException(status_code=404, detail="File not found")
            if task.file_path and self._storage_manager.exists(task.file_path):
                self._storage_manager.delete(task.file_path)
            self._task_repository.delete(file_id)
            return {"message": "File deleted"}

        return router
