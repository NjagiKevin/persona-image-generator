"""
Airflow DAG for persona image generation pipeline.

This DAG orchestrates the complete pipeline:
1. Validate input
2. Extract face from user image
3. Enhance prompt
4. Generate SD image
5. Swap face
6. Post-process
7. Save output
8. Cleanup temp files
"""

import sys
import os
import logging
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from airflow.plugins.operators import (
    FaceExtractionOperator,
    SDGenerationOperator,
    FaceSwapOperator
)

logger = logging.getLogger(__name__)

# Default arguments
default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=1),
    'execution_timeout': timedelta(minutes=10)
}

# Create DAG
dag = DAG(
    'persona_image_generation',
    default_args=default_args,
    description='Generate persona images with face swapping',
    schedule_interval=None,  # Triggered manually via API
    start_date=days_ago(1),
    catchup=False,
    tags=['ml', 'image-generation', 'face-swap'],
)


def validate_input(**context):
    """
    Task 1: Validate input parameters and files.
    """
    from PIL import Image

    conf = context['dag_run'].conf
    task_id = conf.get('task_id')
    user_image_path = conf.get('user_image_path')
    prompt = conf.get('prompt')

    logger.info(f"Validating input for task {task_id}")

    # Validate image exists
    if not os.path.exists(user_image_path):
        raise FileNotFoundError(f"User image not found: {user_image_path}")

    # Validate image is readable
    try:
        with Image.open(user_image_path) as img:
            width, height = img.size
            logger.info(f"Input image: {width}x{height}, format: {img.format}")

            if width < 64 or height < 64:
                raise ValueError(f"Image too small: {width}x{height}")
    except Exception as e:
        raise ValueError(f"Invalid image file: {str(e)}")

    # Validate prompt
    if not prompt or len(prompt.strip()) < 3:
        raise ValueError("Invalid prompt: must be at least 3 characters")

    logger.info("Input validation passed")
    return {"valid": True, "task_id": task_id}


def enhance_prompt(**context):
    """
    Task 3: Enhance the user prompt for better generation.
    """
    from ml_models.stable_diffusion import PromptEnhancer

    conf = context['dag_run'].conf
    prompt = conf.get('prompt')
    style = conf.get('style')
    negative_prompt = conf.get('negative_prompt')

    logger.info(f"Enhancing prompt: '{prompt}'")

    enhancer = PromptEnhancer()

    # Enhance positive prompt
    enhanced_prompt = enhancer.enhance_prompt(
        prompt=prompt,
        style=style,
        add_quality=True
    )

    # Build negative prompt
    enhanced_negative = enhancer.get_negative_prompt(
        custom_negative=negative_prompt
    )

    logger.info(f"Enhanced prompt: '{enhanced_prompt}'")

    # Push to XCom
    context['task_instance'].xcom_push(key='enhanced_prompt', value=enhanced_prompt)
    context['task_instance'].xcom_push(key='enhanced_negative', value=enhanced_negative)

    return {
        'enhanced_prompt': enhanced_prompt,
        'enhanced_negative': enhanced_negative
    }


def post_process(**context):
    """
    Task 6: Post-process the swapped image.
    """
    import cv2
    import numpy as np

    conf = context['dag_run'].conf
    task_id = conf.get('task_id')

    # Get swapped image path from XCom
    swapped_image_path = context['task_instance'].xcom_pull(
        task_ids='face_swap',
        key='swapped_image_path'
    )

    logger.info(f"Post-processing image: {swapped_image_path}")

    # Read image
    img = cv2.imread(swapped_image_path)

    # Apply subtle enhancements
    # 1. Slight sharpening
    kernel = np.array([[-1,-1,-1],
                       [-1, 9,-1],
                       [-1,-1,-1]]) * 0.1
    img = cv2.filter2D(img, -1, kernel)

    # 2. Color balance adjustment (subtle)
    img = cv2.convertScaleAbs(img, alpha=1.02, beta=2)

    # Save post-processed image
    output_path = swapped_image_path.replace('.png', '_processed.png')
    cv2.imwrite(output_path, img, [cv2.IMWRITE_PNG_COMPRESSION, 9])

    logger.info(f"Post-processed image saved to {output_path}")

    # Push to XCom
    context['task_instance'].xcom_push(key='processed_image_path', value=output_path)

    return {"processed_image_path": output_path}


def save_output(**context):
    """
    Task 7: Save the final output to the outputs directory.
    """
    import shutil

    conf = context['dag_run'].conf
    task_id = conf.get('task_id')
    final_output_path = conf.get('output_path')

    # Get processed image path from XCom
    processed_image_path = context['task_instance'].xcom_pull(
        task_ids='post_process',
        key='processed_image_path'
    )

    logger.info(f"Saving final output to {final_output_path}")

    # Ensure output directory exists
    os.makedirs(os.path.dirname(final_output_path), exist_ok=True)

    # Copy to final location
    shutil.copy2(processed_image_path, final_output_path)

    # Get file size
    file_size = os.path.getsize(final_output_path)
    logger.info(f"Output saved: {final_output_path} ({file_size} bytes)")

    # Push to XCom
    context['task_instance'].xcom_push(key='final_output_path', value=final_output_path)
    context['task_instance'].xcom_push(key='file_size', value=file_size)

    return {
        'output_path': final_output_path,
        'file_size': file_size
    }


def cleanup_temp_files(**context):
    """
    Task 8: Clean up temporary files.
    """
    import shutil

    conf = context['dag_run'].conf
    task_id = conf.get('task_id')

    logger.info(f"Cleaning up temporary files for task {task_id}")

    # Get temp paths from config
    temp_dir = f"/app/storage/temp/{task_id}"

    # Clean up temp directory
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)
        logger.info(f"Removed temp directory: {temp_dir}")

    # Clean up intermediate files
    generated_image_path = context['task_instance'].xcom_pull(
        task_ids='generate_sd_image',
        key='generated_image_path'
    )

    swapped_image_path = context['task_instance'].xcom_pull(
        task_ids='face_swap',
        key='swapped_image_path'
    )

    for path in [generated_image_path, swapped_image_path]:
        if path and os.path.exists(path):
            try:
                os.remove(path)
                logger.info(f"Removed intermediate file: {path}")
            except Exception as e:
                logger.warning(f"Could not remove {path}: {str(e)}")

    logger.info("Cleanup completed")
    return {"cleanup": "success"}


# Define tasks
with dag:
    # Task 1: Validate input
    validate = PythonOperator(
        task_id='validate_input',
        python_callable=validate_input,
        provide_context=True,
    )

    # Task 2: Extract face
    extract_face = FaceExtractionOperator(
        task_id='extract_face',
        user_image_path="{{ dag_run.conf['user_image_path'] }}",
        output_dir="/app/storage/temp/{{ dag_run.conf['task_id'] }}/face",
        task_id="{{ dag_run.conf['task_id'] }}",
        model_name="{{ var.value.get('INSIGHTFACE_MODEL', 'buffalo_l') }}",
        device="{{ var.value.get('DEVICE', 'auto') }}",
        det_threshold=0.5,
    )

    # Task 3: Enhance prompt
    enhance = PythonOperator(
        task_id='enhance_prompt',
        python_callable=enhance_prompt,
        provide_context=True,
    )

    # Task 4: Generate SD image
    generate_sd = SDGenerationOperator(
        task_id='generate_sd_image',
        prompt="{{ ti.xcom_pull(task_ids='enhance_prompt', key='enhanced_prompt') }}",
        output_path="/app/storage/temp/{{ dag_run.conf['task_id'] }}/generated.png",
        task_id="{{ dag_run.conf['task_id'] }}",
        negative_prompt="{{ ti.xcom_pull(task_ids='enhance_prompt', key='enhanced_negative') }}",
        style="{{ dag_run.conf.get('style') }}",
        model_id="{{ var.value.get('SD_MODEL_ID', 'stabilityai/sd-turbo') }}",
        device="{{ var.value.get('DEVICE', 'auto') }}",
        num_inference_steps="{{ dag_run.conf.get('num_inference_steps', 4) }}",
        guidance_scale="{{ dag_run.conf.get('guidance_scale', 0.0) }}",
        width="{{ dag_run.conf.get('width', 512) }}",
        height="{{ dag_run.conf.get('height', 512) }}",
        enhance_prompt=False,  # Already enhanced in previous task
    )

    # Task 5: Face swap
    face_swap = FaceSwapOperator(
        task_id='face_swap',
        source_image_path="{{ dag_run.conf['user_image_path'] }}",
        target_image_path="{{ ti.xcom_pull(task_ids='generate_sd_image', key='generated_image_path') }}",
        output_path="/app/storage/temp/{{ dag_run.conf['task_id'] }}/swapped.png",
        task_id="{{ dag_run.conf['task_id'] }}",
        source_embedding_path="{{ ti.xcom_pull(task_ids='extract_face', key='face_embedding_path') }}",
        model_name="{{ var.value.get('INSIGHTFACE_MODEL', 'buffalo_l') }}",
        device="{{ var.value.get('DEVICE', 'auto') }}",
    )

    # Task 6: Post-process
    post_proc = PythonOperator(
        task_id='post_process',
        python_callable=post_process,
        provide_context=True,
    )

    # Task 7: Save output
    save = PythonOperator(
        task_id='save_output',
        python_callable=save_output,
        provide_context=True,
    )

    # Task 8: Cleanup
    cleanup = PythonOperator(
        task_id='cleanup_temp_files',
        python_callable=cleanup_temp_files,
        provide_context=True,
        trigger_rule='all_done',  # Run even if previous tasks fail
    )

    # Define task dependencies (8-task pipeline)
    validate >> extract_face >> enhance >> generate_sd >> face_swap >> post_proc >> save >> cleanup