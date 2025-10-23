"""Shared constants across the application."""

from enum import Enum

# Task Status
class TaskStatus(str, Enum):
    """Status values for image generation tasks."""
    PENDING = "pending"
    VALIDATING = "validating"
    EXTRACTING_FACE = "extracting_face"
    ENHANCING_PROMPT = "enhancing_prompt"
    GENERATING_IMAGE = "generating_image"
    SWAPPING_FACE = "swapping_face"
    POST_PROCESSING = "post_processing"
    SAVING = "saving"
    CLEANING_UP = "cleaning_up"
    COMPLETED = "completed"
    FAILED = "failed"

# Task Names (matching Airflow task_ids)
TASK_VALIDATE = "validate_input"
TASK_EXTRACT_FACE = "extract_face"
TASK_ENHANCE_PROMPT = "enhance_prompt"
TASK_GENERATE_SD = "generate_sd_image"
TASK_FACE_SWAP = "face_swap"
TASK_POST_PROCESS = "post_process"
TASK_SAVE = "save_output"
TASK_CLEANUP = "cleanup_temp_files"

# Image Configuration
SUPPORTED_IMAGE_FORMATS = ["jpg", "jpeg", "png", "webp"]
MAX_IMAGE_SIZE_MB = 10
DEFAULT_IMAGE_WIDTH = 512
DEFAULT_IMAGE_HEIGHT = 512

# Storage Paths
UPLOADS_SUBDIR = "uploads"
OUTPUTS_SUBDIR = "outputs"
MODELS_SUBDIR = "models"
TEMP_SUBDIR = "temp"

# Model Names
INSIGHTFACE_MODEL_DEFAULT = "buffalo_l"
SD_MODEL_DEFAULT = "stabilityai/sd-turbo"

# Timeouts (seconds)
DAG_EXECUTION_TIMEOUT = 600
TASK_EXECUTION_TIMEOUT = 300
API_REQUEST_TIMEOUT = 300

# Logging
DEFAULT_LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
JSON_LOG_FORMAT = "json"
