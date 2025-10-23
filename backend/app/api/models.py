"""Pydantic models for API requests/responses."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class GenerateRequest(BaseModel):
    """Request model for image generation."""
    prompt: str = Field(..., min_length=3, max_length=1000, description="Text prompt for generation")
    negative_prompt: Optional[str] = Field(None, max_length=500, description="Negative prompt")
    style: Optional[str] = Field(None, description="Style preset (portrait, artistic, realistic, professional)")
    num_inference_steps: Optional[int] = Field(4, ge=1, le=50, description="Number of inference steps")
    guidance_scale: Optional[float] = Field(0.0, ge=0.0, le=20.0, description="Guidance scale")
    width: Optional[int] = Field(512, ge=256, le=1024, description="Output width (must be multiple of 8)")
    height: Optional[int] = Field(512, ge=256, le=1024, description="Output height (must be multiple of 8)")


class GenerateResponse(BaseModel):
    """Response model for generation request."""
    task_id: str = Field(..., description="Unique task identifier")
    status: str = Field(..., description="Task status")
    message: str = Field(..., description="Response message")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class StatusResponse(BaseModel):
    """Response model for status check."""
    task_id: str
    status: str
    state: Optional[str] = None
    current_task: Optional[str] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    result_url: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[dict] = None


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    version: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    services: dict


class ErrorResponse(BaseModel):
    """Response model for errors."""
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)