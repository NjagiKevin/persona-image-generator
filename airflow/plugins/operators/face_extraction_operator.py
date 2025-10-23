"""Custom operator for face extraction."""

import sys
import os
import logging
from pathlib import Path
from airflow.models import BaseOperator
from airflow.utils.decorators import apply_defaults

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from ml_models.face_extraction import FaceExtractor

logger = logging.getLogger(__name__)


class FaceExtractionOperator(BaseOperator):
    """Operator to extract face embeddings from user image."""

    template_fields = ('user_image_path', 'output_dir', 'task_id')

    @apply_defaults
    def __init__(
        self,
        user_image_path: str,
        output_dir: str,
        task_id: str,
        model_name: str = "buffalo_l",
        device: str = "auto",
        det_threshold: float = 0.5,
        *args,
        **kwargs
    ):
        """
        Initialize face extraction operator.

        Args:
            user_image_path: Path to user's image
            output_dir: Directory to save face data
            task_id: Unique task identifier
            model_name: InsightFace model name
            device: Device to use (auto, cuda, cpu)
            det_threshold: Detection threshold
        """
        super().__init__(*args, **kwargs)
        self.user_image_path = user_image_path
        self.output_dir = output_dir
        self.task_id = task_id
        self.model_name = model_name
        self.device = device
        self.det_threshold = det_threshold

    def execute(self, context):
        """Execute face extraction."""
        logger.info(f"Extracting face from {self.user_image_path}")

        try:
            # Create output directory
            os.makedirs(self.output_dir, exist_ok=True)

            # Initialize face extractor
            extractor = FaceExtractor(
                model_name=self.model_name,
                device=self.device,
                det_threshold=self.det_threshold
            )

            # Extract face
            result = extractor.extract_face(
                image_path=self.user_image_path,
                output_dir=self.output_dir
            )

            if not result.get('success'):
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"Face extraction failed: {error_msg}")
                raise RuntimeError(f"Face extraction failed: {error_msg}")

            logger.info(
                f"Successfully extracted face: "
                f"score={result.get('det_score'):.3f}, "
                f"embedding_path={result.get('embedding_path')}"
            )

            # Push results to XCom
            context['task_instance'].xcom_push(key='face_embedding_path', value=result.get('embedding_path'))
            context['task_instance'].xcom_push(key='face_crop_path', value=result.get('face_crop_path'))
            context['task_instance'].xcom_push(key='face_bbox', value=result.get('bbox'))
            context['task_instance'].xcom_push(key='det_score', value=result.get('det_score'))

            return result

        except Exception as e:
            logger.error(f"Error in face extraction: {str(e)}", exc_info=True)
            raise