"""Translates raw yt-dlp exception messages into user-friendly strings."""


_RULES: list[tuple[list[str], str, str]] = [
    (["age", "confirm your age", "age-restricted"],
     "This video is age-restricted and cannot be downloaded.", "age_restricted"),

    (["private video", "private"],
     "This video is private.", "private"),

    (["has been removed", "deleted", "no longer available"],
     "This video has been removed.", "removed"),

    (["not available in your country", "blocked in your country", "unavailable"],
     "This video is unavailable in your region.", "unavailable"),

    (["copyright", "content id"],
     "This video is blocked due to a copyright claim.", "copyright"),

    (["this is a live event", "live stream"],
     "Live streams cannot be downloaded.", "live_stream"),

    (["sign in", "login required"],
     "This video requires sign-in and cannot be downloaded.", "login_required"),

    (["unable to extract", "no video formats"],
     "Could not extract video information. The URL may be unsupported.", "extraction_failed"),

    (["network", "connection", "timed out", "timeout", "ssl"],
     "A network error occurred. Please check your connection and retry.", "network"),
]


def categorize(raw: str) -> tuple[str, str]:
    """
    Returns (user_message, error_type) for a raw yt-dlp error string.
    Falls back to a generic message if no rule matches.
    """
    lower = raw.lower()
    for keywords, message, error_type in _RULES:
        if any(kw in lower for kw in keywords):
            return message, error_type
    return f"Download failed. Please try again.", "unknown"
