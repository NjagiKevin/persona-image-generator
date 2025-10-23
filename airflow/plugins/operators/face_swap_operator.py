"""Custom operator for face swapping."""

import sys
import os
import logging
from pathlib import Path
from airflow.models import BaseOperator
from airflow.utils.decorators import apply_defaults

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from ml_models.face_swap import FaceSwapper

logger = logging.getLogger(__name__)


class FaceSwapOperator(BaseOperator):
    """Operator for face swapping."""

    template_fields = ('source_image_path', 'target_image_path', 'output_path', 'task_id')

    @apply_defaults
    def __init__(
        self,
        source_image_path: str,
        target_image_path: str,
        output_path: str,
        task_id: str,
        source_embedding_path: str = None,
        model_name: str = "buffalo_l",
        device: str = "auto",
        face_index: int = 0,
        *args,
        **kwargs
    ):
        """
        Initialize face swap operator.

        Args:
            source_image_path: Path to source image (user's face)
            target_image_path: Path to target image (generated image)
            output_path: Path to save swapped image
            task_id: Unique task identifier
            source_embedding_path: Optional pre-computed embedding
            model_name: InsightFace model name
            device: Device to use
            face_index: Index of face to replace in target
        """
        super().__init__(*args, **kwargs)
        self.source_image_path = source_image_path
        self.target_image_path = target_image_path
        self.output_path = output_path
        self.task_id = task_id
        self.source_embedding_path = source_embedding_path
        self.model_name = model_name
        self.device = device
        self.face_index = face_index

    def execute(self, context):
        """Execute face swap."""
        logger.info(
            f"Swapping face: source={self.source_image_path}, "
            f"target={self.target_image_path}"
        )

        try:
            # Get embedding path from XCom if not provided
            embedding_path = self.source_embedding_path
            if not embedding_path:
                embedding_path = context['task_instance'].xcom_pull(
                    task_ids='extract_face',
                    key='face_embedding_path'
                )

            # Create output directory
            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

            # Initialize face swapper
            swapper = FaceSwapper(
                model_name=self.model_name,
                device=self.device
            )

            # Perform face swap
            result = swapper.swap_face(
                source_image_path=self.source_image_path,
                target_image_path=self.target_image_path,
                source_embedding_path=embedding_path,
                output_path=self.output_path,
                face_index=self.face_index
            )

            if not result.get('success'):
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"Face swap failed: {error_msg}")
                raise RuntimeError(f"Face swap failed: {error_msg}")

            logger.info(
                f"Successfully swapped face: "
                f"output={self.output_path}, "
                f"source_score={result.get('source_face_score'):.3f}, "
                f"target_score={result.get('target_face_score'):.3f}"
            )

            # Push results to XCom
            context['task_instance'].xcom_push(key='swapped_image_path', value=self.output_path)
            context['task_instance'].xcom_push(key='source_face_score', value=result.get('source_face_score'))
            context['task_instance'].xcom_push(key='target_face_score', value=result.get('target_face_score'))

            return result

        except Exception as e:
            logger.error(f"Error in face swap: {str(e)}", exc_info=True)
            raise