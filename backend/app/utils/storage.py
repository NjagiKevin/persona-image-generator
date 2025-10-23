"""Storage handlers for file management."""

import os
import shutil
import logging
from typing import Optional
from pathlib import Path
from datetime import datetime

from ..core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class StorageHandler:
    """Handler for local file storage."""

    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize storage handler.

        Args:
            base_path: Base storage path
        """
        self.base_path = base_path or settings.LOCAL_STORAGE_PATH
        self.uploads_dir = settings.UPLOADS_DIR
        self.outputs_dir = settings.OUTPUTS_DIR
        self.models_dir = settings.MODELS_DIR

        # Ensure directories exist
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure all required directories exist."""
        for directory in [self.base_path, self.uploads_dir, self.outputs_dir, self.models_dir]:
            os.makedirs(directory, exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")

    def save_upload(
        self,
        file_content: bytes,
        task_id: str,
        filename: str
    ) -> str:
        """
        Save uploaded file.

        Args:
            file_content: File content bytes
            task_id: Task identifier
            filename: Original filename

        Returns:
            Path to saved file
        """
        try:
            # Create task-specific directory
            task_dir = os.path.join(self.uploads_dir, task_id)
            os.makedirs(task_dir, exist_ok=True)

            # Save file
            file_path = os.path.join(task_dir, filename)
            with open(file_path, 'wb') as f:
                f.write(file_content)

            logger.info(f"Saved upload to {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"Error saving upload: {str(e)}")
            raise

    def get_output_path(self, task_id: str, filename: str = "output.png") -> str:
        """
        Get output file path for a task.

        Args:
            task_id: Task identifier
            filename: Output filename

        Returns:
            Output file path
        """
        task_dir = os.path.join(self.outputs_dir, task_id)
        os.makedirs(task_dir, exist_ok=True)
        return os.path.join(task_dir, filename)

    def get_temp_path(self, task_id: str, filename: str) -> str:
        """
        Get temporary file path for a task.

        Args:
            task_id: Task identifier
            filename: Temporary filename

        Returns:
            Temporary file path
        """
        temp_dir = os.path.join(self.base_path, "temp", task_id)
        os.makedirs(temp_dir, exist_ok=True)
        return os.path.join(temp_dir, filename)

    def file_exists(self, file_path: str) -> bool:
        """
        Check if file exists.

        Args:
            file_path: Path to check

        Returns:
            True if file exists
        """
        return os.path.exists(file_path) and os.path.isfile(file_path)

    def get_file_size(self, file_path: str) -> int:
        """
        Get file size in bytes.

        Args:
            file_path: File path

        Returns:
            File size in bytes
        """
        if not self.file_exists(file_path):
            return 0
        return os.path.getsize(file_path)

    def cleanup_task_files(self, task_id: str, keep_output: bool = True):
        """
        Clean up temporary files for a task.

        Args:
            task_id: Task identifier
            keep_output: Whether to keep output files
        """
        try:
            # Clean up uploads
            upload_dir = os.path.join(self.uploads_dir, task_id)
            if os.path.exists(upload_dir):
                shutil.rmtree(upload_dir)
                logger.info(f"Cleaned up uploads for task {task_id}")

            # Clean up temp files
            temp_dir = os.path.join(self.base_path, "temp", task_id)
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
                logger.info(f"Cleaned up temp files for task {task_id}")

            # Optionally clean up outputs
            if not keep_output:
                output_dir = os.path.join(self.outputs_dir, task_id)
                if os.path.exists(output_dir):
                    shutil.rmtree(output_dir)
                    logger.info(f"Cleaned up outputs for task {task_id}")

        except Exception as e:
            logger.error(f"Error cleaning up task {task_id}: {str(e)}")

    def list_outputs(self, task_id: str) -> list:
        """
        List all output files for a task.

        Args:
            task_id: Task identifier

        Returns:
            List of output file paths
        """
        output_dir = os.path.join(self.outputs_dir, task_id)
        if not os.path.exists(output_dir):
            return []

        files = []
        for filename in os.listdir(output_dir):
            file_path = os.path.join(output_dir, filename)
            if os.path.isfile(file_path):
                files.append(file_path)

        return files