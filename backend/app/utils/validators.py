"""Input validation utilities."""

import os
import magic
import logging
from typing import Tuple, Optional
from PIL import Image

from ..core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ImageValidator:
    """Validator for image uploads."""

    def __init__(self):
        """Initialize image validator."""
        self.allowed_formats = settings.allowed_formats
        self.max_size_mb = settings.MAX_UPLOAD_SIZE_MB
        self.max_size_bytes = self.max_size_mb * 1024 * 1024

    def validate_image(
        self,
        file_path: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate an image file.

        Args:
            file_path: Path to image file

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Check if file exists
            if not os.path.exists(file_path):
                return False, "File does not exist"

            # Check file size
            file_size = os.path.getsize(file_path)
            if file_size > self.max_size_bytes:
                return False, f"File size {file_size / 1024 / 1024:.2f}MB exceeds maximum {self.max_size_mb}MB"

            if file_size == 0:
                return False, "File is empty"

            # Check MIME type
            try:
                mime = magic.Magic(mime=True)
                mime_type = mime.from_file(file_path)

                if not mime_type.startswith('image/'):
                    return False, f"Invalid MIME type: {mime_type}. Must be an image."

            except Exception as e:
                logger.warning(f"Could not determine MIME type: {str(e)}")

            # Try to open and validate with PIL
            try:
                with Image.open(file_path) as img:
                    # Verify it's a valid image
                    img.verify()

                # Re-open to get format (verify() closes the file)
                with Image.open(file_path) as img:
                    format_lower = img.format.lower() if img.format else None

                    # Check format
                    if format_lower not in self.allowed_formats:
                        return False, f"Format {img.format} not allowed. Allowed: {', '.join(self.allowed_formats)}"

                    # Check dimensions
                    width, height = img.size
                    if width < 64 or height < 64:
                        return False, f"Image too small: {width}x{height}. Minimum 64x64."

                    if width > 4096 or height > 4096:
                        return False, f"Image too large: {width}x{height}. Maximum 4096x4096."

                    logger.info(f"Image validated: {width}x{height}, {format_lower}, {file_size} bytes")

            except Exception as e:
                return False, f"Invalid or corrupted image: {str(e)}"

            return True, None

        except Exception as e:
            logger.error(f"Error validating image: {str(e)}", exc_info=True)
            return False, f"Validation error: {str(e)}"

    def validate_prompt(self, prompt: str) -> Tuple[bool, Optional[str]]:
        """
        Validate text prompt.

        Args:
            prompt: Text prompt

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not prompt or not prompt.strip():
            return False, "Prompt cannot be empty"

        if len(prompt) > 1000:
            return False, "Prompt too long. Maximum 1000 characters."

        if len(prompt.strip()) < 3:
            return False, "Prompt too short. Minimum 3 characters."

        return True, None