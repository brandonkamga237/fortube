"""YouTube client implementation using yt-dlp."""

import re
import os
import shutil
import threading
from dataclasses import dataclass
from typing import Callable, Optional
from yt_dlp import YoutubeDL

from ..services.interfaces.i_youtube_client import IYoutubeClient, VideoInfo


# yt-dlp format selectors per quality tier
_FORMAT_SELECTORS: dict[str, str] = {
    "best":  "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "1080p": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best[height<=1080]",
    "720p":  "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]",
    "480p":  "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best[height<=480]",
    "360p":  "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/best[height<=360]",
    "audio": "bestaudio[ext=m4a]/bestaudio/best",
}


@dataclass
class FormatOption:
    id: str
    label: str
    height: Optional[int]
    ext: str
    filesize: Optional[int]
    is_default: bool = False


def _has_aria2c() -> bool:
    return shutil.which("aria2c") is not None


class YoutubeClient:
    """Concrete IYoutubeClient using yt-dlp with aria2c acceleration."""

    YOUTUBE_PATTERNS = [
        r"^https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+",
        r"^https?://(?:www\.)?youtube\.com/shorts/[\w-]+",
        r"^https?://youtu\.be/[\w-]+",
        r"^https?://(?:www\.)?youtube\.com/v/[\w-]+",
        r"^https?://(?:www\.)?youtube\.com/embed/[\w-]+",
    ]

    def validate_url(self, url: str) -> bool:
        return any(re.match(p, url) for p in self.YOUTUBE_PATTERNS)

    def extract_info(self, url: str) -> VideoInfo:
        if not self.validate_url(url):
            raise ValueError(f"Unsupported URL: {url}")
        ydl_opts = {"quiet": True, "no_warnings": True, "format": "best"}
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        return VideoInfo(
            title=info.get("title", "Unknown"),
            thumbnail=info.get("thumbnail", ""),
            duration=info.get("duration", 0),
            uploader=info.get("uploader", "Unknown"),
            url=url,
        )

    def get_formats(self, url: str) -> tuple[VideoInfo, list[FormatOption]]:
        """
        Return video info + available quality tiers in a single yt-dlp call.
        The result should be cached by the caller.
        """
        if not self.validate_url(url):
            raise ValueError(f"Unsupported URL: {url}")

        ydl_opts = {"quiet": True, "no_warnings": True}
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        video_info = VideoInfo(
            title=info.get("title", "Unknown"),
            thumbnail=info.get("thumbnail", ""),
            duration=info.get("duration", 0),
            uploader=info.get("uploader", "Unknown"),
            url=url,
        )

        raw_formats: list[dict] = info.get("formats", [])

        # Collect best filesize per height tier from available formats
        size_by_height: dict[int, int] = {}
        for f in raw_formats:
            h = f.get("height")
            sz = f.get("filesize") or f.get("filesize_approx")
            if h and sz:
                size_by_height[h] = max(size_by_height.get(h, 0), sz)

        available_heights = set(size_by_height.keys())

        options: list[FormatOption] = [
            FormatOption(id="best", label="Best Quality", height=None,
                         ext="mp4", filesize=None, is_default=True),
        ]

        for tier_id, min_h, label in [
            ("1080p", 1080, "1080p HD"),
            ("720p",  720,  "720p HD"),
            ("480p",  480,  "480p"),
            ("360p",  360,  "360p"),
        ]:
            heights_in_tier = [h for h in available_heights if h <= min_h]
            if heights_in_tier:
                best_h = max(heights_in_tier)
                options.append(FormatOption(
                    id=tier_id, label=label, height=best_h,
                    ext="mp4", filesize=size_by_height.get(best_h),
                ))

        # Audio-only option
        audio_formats = [f for f in raw_formats if f.get("vcodec") == "none" and f.get("acodec") != "none"]
        if audio_formats:
            best_audio = max(audio_formats, key=lambda f: f.get("abr") or 0)
            options.append(FormatOption(
                id="audio", label="Audio Only",
                height=None, ext=best_audio.get("ext", "m4a"),
                filesize=best_audio.get("filesize") or best_audio.get("filesize_approx"),
            ))

        return video_info, options

    def download(
        self,
        url: str,
        output_path: str,
        format_id: str = "best",
        progress_callback: Callable[[int, float, Optional[int]], None] | None = None,
        cancel_event: threading.Event | None = None,
    ) -> str:
        """
        Download video to specified path.

        Args:
            url: Video URL
            output_path: yt-dlp output template (e.g. /path/%(ext)s)
            format_id: Quality tier key from _FORMAT_SELECTORS
            progress_callback: Called with (percent, speed_bps, eta_seconds)
            cancel_event: Set to abort mid-download

        Returns:
            Absolute path to the downloaded file
        """
        if not self.validate_url(url):
            raise ValueError(f"Unsupported URL: {url}")

        fmt = _FORMAT_SELECTORS.get(format_id, _FORMAT_SELECTORS["best"])

        def progress_hook(d: dict) -> None:
            if cancel_event and cancel_event.is_set():
                raise Exception("Download cancelled by user")
            if progress_callback and d.get("status") == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                downloaded = d.get("downloaded_bytes", 0)
                percent = int((downloaded / total) * 100) if total > 0 else 0
                speed = float(d.get("speed") or 0)
                eta = d.get("eta")
                progress_callback(percent, speed, eta)

        ydl_opts: dict = {
            "format": fmt,
            "outtmpl": output_path,
            "quiet": True,
            "no_warnings": True,
            "progress_hooks": [progress_hook],
            # Parallel fragment downloads for HLS/DASH (significant speed gain)
            "concurrent_fragment_downloads": 4,
            # Larger socket read buffer
            "buffersize": 1024 * 16,
        }

        # Use aria2c when available — opens multiple TCP connections per file
        if _has_aria2c():
            ydl_opts["external_downloader"] = "aria2c"
            ydl_opts["external_downloader_args"] = {
                "aria2c": [
                    "--max-connection-per-server=8",
                    "--min-split-size=2M",
                    "--split=8",
                    "--quiet",
                ]
            }

        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        output_dir = os.path.dirname(output_path)
        base_name = os.path.basename(output_path.replace(".%(ext)s", ""))
        if os.path.exists(output_dir):
            for f in sorted(os.listdir(output_dir)):
                if f.startswith(base_name):
                    return os.path.join(output_dir, f)

        raise FileNotFoundError("Downloaded file not found")
