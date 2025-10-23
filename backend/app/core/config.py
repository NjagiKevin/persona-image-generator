"""Configuration management."""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Backend
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    BACKEND_WORKERS: int = 4

    # Airflow
    AIRFLOW_HOST: str = "airflow-webserver"
    AIRFLOW_PORT: int = 8080
    AIRFLOW_USERNAME: str = "admin"
    AIRFLOW_PASSWORD: str = "admin"
    AIRFLOW_DAG_ID: str = "persona_image_generation"

    # Storage
    STORAGE_TYPE: str = "local"
    LOCAL_STORAGE_PATH: str = "/app/storage"
    UPLOADS_DIR: str = "/app/storage/uploads"
    OUTPUTS_DIR: str = "/app/storage/outputs"
    MODELS_DIR: str = "/app/storage/models"

    # ML Models
    DEVICE: str = "auto"
    SD_MODEL_ID: str = "stabilityai/sd-turbo"
    SD_NUM_INFERENCE_STEPS: int = 4
    SD_GUIDANCE_SCALE: float = 0.0
    IMAGE_WIDTH: int = 512
    IMAGE_HEIGHT: int = 512

    # InsightFace
    INSIGHTFACE_MODEL: str = "buffalo_l"
    FACE_DETECTION_THRESHOLD: float = 0.5

    # Redis
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # PostgreSQL
    POSTGRES_USER: str = "airflow"
    POSTGRES_PASSWORD: str = "airflow"
    POSTGRES_DB: str = "airflow"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # API
    API_TIMEOUT: int = 300
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_IMAGE_FORMATS: str = "jpg,jpeg,png,webp"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def airflow_url(self) -> str:
        """Get Airflow base URL."""
        return f"http://{self.AIRFLOW_HOST}:{self.AIRFLOW_PORT}"

    @property
    def redis_url(self) -> str:
        """Get Redis connection URL."""
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @property
    def postgres_url(self) -> str:
        """Get PostgreSQL connection URL."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def allowed_formats(self) -> list:
        """Get list of allowed image formats."""
        return [fmt.strip() for fmt in self.ALLOWED_IMAGE_FORMATS.split(",")]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()