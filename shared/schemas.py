"""Shared Pydantic schemas for data validation."""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ImageGenerationRequest(BaseModel):
    """Request model for image generation."""
    user_image_path: str = Field(..., description="Path to uploaded user image")
    prompt: str = Field(..., min_length=1, max_length=1000, description="Generation prompt")
    negative_prompt: Optional[str] = Field(None, max_length=500, description="Negative prompt")
    num_inference_steps: Optional[int] = Field(4, ge=1, le=50, description="Number of inference steps")
    guidance_scale: Optional[float] = Field(0.0, ge=0.0, le=20.0, description="Guidance scale")
    width: Optional[int] = Field(512, ge=256, le=1024, description="Output width")
    height: Optional[int] = Field(512, ge=256, le=1024, description="Output height")

    @validator('width', 'height')
    def validate_dimensions(cls, v):
        """Ensure dimensions are multiples of 8."""
        if v % 8 != 0:
            raise ValueError(f"Dimension must be multiple of 8, got {v}")
        return v


class ImageGenerationResponse(BaseModel):
    """Response model for image generation request."""
    task_id: str = Field(..., description="Unique task identifier")
    status: TaskStatus = Field(TaskStatus.PENDING, description="Initial task status")
    message: str = Field(..., description="Response message")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Task creation time")


class TaskStatusResponse(BaseModel):
    """Response model for task status query."""
    task_id: str = Field(..., description="Task identifier")
    status: TaskStatus = Field(..., description="Current task status")
    current_step: Optional[str] = Field(None, description="Current processing step")
    progress: Optional[int] = Field(None, ge=0, le=100, description="Progress percentage")
    result_image_path: Optional[str] = Field(None, description="Path to generated image")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="Task creation time")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update time")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")


class DAGRunConfig(BaseModel):
    """Configuration for Airflow DAG run."""
    task_id: str
    user_image_path: str
    prompt: str
    negative_prompt: Optional[str] = None
    num_inference_steps: int = 4
    guidance_scale: float = 0.0
    width: int = 512
    height: int = 512
    output_path: str


class FaceExtractionResult(BaseModel):
    """Result from face extraction task."""
    success: bool
    face_embedding_path: Optional[str] = None
    face_bbox: Optional[list] = None
    face_landmarks: Optional[list] = None
    error: Optional[str] = None


class SDGenerationResult(BaseModel):
    """Result from Stable Diffusion generation."""
    success: bool
    generated_image_path: Optional[str] = None
    seed: Optional[int] = None
    error: Optional[str] = None


class FaceSwapResult(BaseModel):
    """Result from face swap operation."""
    success: bool
    swapped_image_path: Optional[str] = None
    error: Optional[str] = None


class ValidationResult(BaseModel):
    """Result from input validation."""
    valid: bool
    errors: list = Field(default_factory=list)
    warnings: list = Field(default_factory=list)
