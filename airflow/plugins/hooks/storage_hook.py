"""Storage hook for file operations."""

import os
import shutil
import logging
from typing import Optional
from airflow.hooks.base import BaseHook

logger = logging.getLogger(__name__)


class StorageHook(BaseHook):
    """Hook for managing local storage operations."""

    def __init__(self, base_path: str = "/app/storage"):
        """
        Initialize storage hook.

        Args:
            base_path: Base storage path
        """
        self.base_path = base_path

    def ensure_directory(self, path: str) -> str:
        """
        Ensure directory exists.

        Args:
            path: Directory path

        Returns:
            Absolute path to directory
        """
        os.makedirs(path, exist_ok=True)
        logger.info(f"Ensured directory exists: {path}")
        return path

    def copy_file(self, src: str, dst: str) -> str:
        """
        Copy file from source to destination.

        Args:
            src: Source file path
            dst: Destination file path

        Returns:
            Destination path
        """
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        logger.info(f"Copied {src} to {dst}")
        return dst

    def delete_file(self, path: str) -> bool:
        """
        Delete a file.

        Args:
            path: File path

        Returns:
            True if deleted, False if file didn't exist
        """
        if os.path.exists(path):
            os.remove(path)
            logger.info(f"Deleted file: {path}")
            return True
        return False

    def delete_directory(self, path: str) -> bool:
        """
        Delete a directory and its contents.

        Args:
            path: Directory path

        Returns:
            True if deleted, False if directory didn't exist
        """
        if os.path.exists(path):
            shutil.rmtree(path)
            logger.info(f"Deleted directory: {path}")
            return True
        return False

    def list_files(self, directory: str, pattern: Optional[str] = None) -> list:
        """
        List files in directory.

        Args:
            directory: Directory to list
            pattern: Optional glob pattern

        Returns:
            List of file paths
        """
        if not os.path.exists(directory):
            return []

        files = []
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            if os.path.isfile(filepath):
                if pattern is None or filename.endswith(pattern):
                    files.append(filepath)

        return files