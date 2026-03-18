"""IStorageManager interface - Contract for file storage operations."""

from typing import Protocol
from pathlib import Path


class IStorageManager(Protocol):
    """
    Interface for file storage operations.
    Implement this to add support for different storage backends
    (local filesystem, S3, Azure Blob, etc.)
    """

    def save(self, data: bytes, filename: str) -> str:
        """
        Save data to storage.
        
        Args:
            data: File data to save
            filename: Name for the file
            
        Returns:
            Path to saved file
        """

    def delete(self, path: str) -> bool:
        """
        Delete a file from storage.
        
        Args:
            path: Path to file to delete
            
        Returns:
            True if deletion was successful
        """

    def exists(self, path: str) -> bool:
        """
        Check if file exists.
        
        Args:
            path: Path to check
            
        Returns:
            True if file exists
        """

    def get_size(self, path: str) -> int:
        """
        Get file size in bytes.
        
        Args:
            path: Path to file
            
        Returns:
            File size in bytes
        """

    def get_file_iterator(self, path: str, chunk_size: int = 8192):
        """
        Get iterator for streaming file content.
        
        Args:
            path: Path to file
            chunk_size: Size of chunks to read
            
        Returns:
            Iterator yielding file chunks
        """

    def ensure_directory(self, path: str) -> None:
        """
        Ensure directory exists.
        
        Args:
            path: Directory path to create if not exists
        """
