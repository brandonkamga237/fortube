"""File storage manager implementation."""

import os
from pathlib import Path
from typing import BinaryIO

from ..services.interfaces.i_storage_manager import IStorageManager


class FileStorageManager:
    """
    Local file system storage manager implementation.
    This is the concrete implementation of IStorageManager.
    """

    def __init__(self, base_folder: str):
        self.base_folder = base_folder
        self.ensure_directory(base_folder)

    def save(self, data: bytes, filename: str) -> str:
        """Save data to file."""
        path = os.path.join(self.base_folder, filename)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def delete(self, path: str) -> bool:
        """Delete a file."""
        try:
            if os.path.exists(path):
                os.remove(path)
                return True
            return False
        except Exception:
            return False

    def exists(self, path: str) -> bool:
        """Check if file exists."""
        return os.path.exists(path)

    def get_size(self, path: str) -> int:
        """Get file size in bytes."""
        if os.path.exists(path):
            return os.path.getsize(path)
        return 0

    def get_file_iterator(self, path: str, chunk_size: int = 8192):
        """Get iterator for streaming file content."""
        def iterator():
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk
        return iterator()

    def ensure_directory(self, path: str) -> None:
        """Ensure directory exists."""
        Path(path).mkdir(parents=True, exist_ok=True)

    def get_full_path(self, filename: str) -> str:
        """Get full path for a filename."""
        return os.path.join(self.base_folder, filename)
