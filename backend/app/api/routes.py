"""API route handlers."""

import os
import uuid
import logging
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from typing import Optional

from .models import (
    GenerateRequest,
    GenerateResponse,
    StatusResponse,
    HealthResponse,
    ErrorResponse
)
from ..core.config import get_settings
from ..core.airflow_client import AirflowClient
from ..utils.storage import StorageHandler
from ..utils.validators import ImageValidator

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter()

# Initialize utilities
storage = StorageHandler()
validator = ImageValidator()
airflow_client = AirflowClient()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        # Check Airflow connectivity
        airflow_status = "unknown"
        try:
            # Simple ping to Airflow API
            import requests
            response = requests.get(
                f"{settings.airflow_url}/api/v1/health",
                timeout=5
            )
            airflow_status = "healthy" if response.status_code == 200 else "unhealthy"
        except Exception as e:
            airflow_status = f"error: {str(e)}"
            logger.warning(f"Airflow health check failed: {str(e)}")

        return HealthResponse(
            status="healthy",
            version="1.0.0",
            services={
                "airflow": airflow_status,
                "storage": "healthy"
            }
        )
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate", response_model=GenerateResponse)
async def generate_image(
    image: UploadFile = File(..., description="User's face image"),
    prompt: str = Form(..., description="Text prompt"),
    negative_prompt: Optional[str] = Form(None, description="Negative prompt"),
    style: Optional[str] = Form(None, description="Style preset"),
    num_inference_steps: Optional[int] = Form(4, description="Inference steps"),
    guidance_scale: Optional[float] = Form(0.0, description="Guidance scale"),
    width: Optional[int] = Form(512, description="Output width"),
    height: Optional[int] = Form(512, description="Output height")
):
    """
    Generate persona image.

    Upload a face image and provide a prompt to generate a new image
    with the face swapped into the generated scene.
    """
    try:
        # Generate unique task ID
        task_id = str(uuid.uuid4())

        logger.info(f"Received generation request: task_id={task_id}, prompt='{prompt}'")

        # Validate prompt
        is_valid, error = validator.validate_prompt(prompt)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Invalid prompt: {error}")

        # Read and save uploaded image
        image_content = await image.read()
        image_filename = f"user_image.{image.filename.split('.')[-1]}"
        image_path = storage.save_upload(image_content, task_id, image_filename)

        # Validate uploaded image
        is_valid, error = validator.validate_image(image_path)
        if not is_valid:
            # Clean up invalid file
            storage.cleanup_task_files(task_id, keep_output=False)
            raise HTTPException(status_code=400, detail=f"Invalid image: {error}")

        # Prepare output path
        output_path = storage.get_output_path(task_id, "output.png")

        # Prepare DAG configuration
        dag_conf = {
            "task_id": task_id,
            "user_image_path": image_path,
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "style": style,
            "num_inference_steps": num_inference_steps,
            "guidance_scale": guidance_scale,
            "width": width,
            "height": height,
            "output_path": output_path
        }

        # Trigger Airflow DAG
        result = airflow_client.trigger_dag(
            dag_id=settings.AIRFLOW_DAG_ID,
            conf=dag_conf
        )

        if not result.get('success'):
            raise HTTPException(
                status_code=500,
                detail=f"Failed to trigger generation: {result.get('error')}"
            )

        logger.info(f"Successfully triggered DAG for task {task_id}")

        return GenerateResponse(
            task_id=task_id,
            status="pending",
            message="Image generation started successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in generate_image: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{task_id}", response_model=StatusResponse)
async def get_status(task_id: str):
    """Get generation task status."""
    try:
        logger.debug(f"Status check for task {task_id}")

        # Get detailed status from Airflow
        status_result = airflow_client.get_detailed_status(
            dag_id=settings.AIRFLOW_DAG_ID,
            dag_run_id=f"manual__{task_id}"
        )

        if not status_result.get('success'):
            # DAG run not found or error
            return StatusResponse(
                task_id=task_id,
                status="not_found",
                error=status_result.get('error', 'Task not found')
            )

        # Map Airflow state to our status
        state = status_result.get('state', 'unknown')
        status_map = {
            'queued': 'pending',
            'running': 'running',
            'success': 'completed',
            'failed': 'failed'
        }
        status = status_map.get(state, state)

        # Get result URL if completed
        result_url = None
        if status == 'completed':
            outputs = storage.list_outputs(task_id)
            if outputs:
                result_url = f"/result/{task_id}"

        # Get error if failed
        error = None
        if status == 'failed':
            failed_task = status_result.get('failed_task')
            error = f"Task failed at step: {failed_task}" if failed_task else "Task failed"

        return StatusResponse(
            task_id=task_id,
            status=status,
            state=state,
            current_task=status_result.get('current_task'),
            progress=status_result.get('progress'),
            result_url=result_url,
            error=error,
            metadata={
                'completed_tasks': status_result.get('completed_tasks'),
                'total_tasks': status_result.get('total_tasks'),
                'start_date': status_result.get('start_date'),
                'end_date': status_result.get('end_date')
            }
        )

    except Exception as e:
        logger.error(f"Error getting status for {task_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/result/{task_id}")
async def get_result(task_id: str):
    """Download generated image result."""
    try:
        outputs = storage.list_outputs(task_id)

        if not outputs:
            raise HTTPException(status_code=404, detail="Result not found")

        # Return the first output file
        output_file = outputs[0]

        if not os.path.exists(output_file):
            raise HTTPException(status_code=404, detail="Result file not found")

        return FileResponse(
            output_file,
            media_type="image/png",
            filename=f"{task_id}.png"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting result for {task_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/task/{task_id}")
async def delete_task(task_id: str, keep_output: bool = False):
    """Delete task files."""
    try:
        storage.cleanup_task_files(task_id, keep_output=keep_output)

        return {
            "message": f"Task {task_id} files cleaned up",
            "task_id": task_id
        }

    except Exception as e:
        logger.error(f"Error deleting task {task_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))