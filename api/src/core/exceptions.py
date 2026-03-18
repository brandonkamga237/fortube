"""Custom exceptions for ForTube application."""


class ForTubeException(Exception):
    """Base exception for ForTube application."""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class InvalidUrlError(ForTubeException):
    """Raised when an invalid URL is provided."""

    def __init__(self, message: str = "Invalid URL provided"):
        super().__init__(message, status_code=400)


class DownloadError(ForTubeException):
    """Raised when a download fails."""

    def __init__(self, message: str = "Download failed"):
        super().__init__(message, status_code=500)


class FileNotFoundError(ForTubeException):
    """Raised when a file is not found."""

    def __init__(self, message: str = "File not found"):
        super().__init__(message, status_code=404)


class TaskNotFoundError(ForTubeException):
    """Raised when a task is not found."""

    def __init__(self, message: str = "Task not found"):
        super().__init__(message, status_code=404)


class ValidationError(ForTubeException):
    """Raised when validation fails."""

    def __init__(self, message: str = "Validation failed"):
        super().__init__(message, status_code=422)
