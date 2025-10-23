"""Face swapping using InsightFace."""

import os
import cv2
import numpy as np
import pickle
import logging
from typing import Optional, Dict, Any
from pathlib import Path
import insightface
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model

logger = logging.getLogger(__name__)


class FaceSwapper:
    """Swap faces in images using InsightFace."""

    _swapper_model = None

    def __init__(
        self,
        model_name: str = "buffalo_l",
        device: str = "auto"
    ):
        """
        Initialize face swapper.

        Args:
            model_name: InsightFace model name for detection
            device: Device to use (auto, cuda, cpu)
        """
        self.model_name = model_name
        self.device = device
        self.app = None
        self.swapper = None

    def _ensure_models_loaded(self):
        """Ensure face analysis and swapper models are loaded."""
        if self.app is None:
            # Determine device
            if self.device == "auto":
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                device = self.device

            # Set providers
            if device == "cuda":
                providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
            else:
                providers = ['CPUExecutionProvider']

            # Load face analysis
            self.app = FaceAnalysis(name=self.model_name, providers=providers)
            self.app.prepare(ctx_id=0 if device == "cuda" else -1, det_size=(640, 640))
            logger.info(f"Loaded face analysis model: {self.model_name}")

        if self.swapper is None or FaceSwapper._swapper_model is None:
            # Load face swapper model
            try:
                self.swapper = get_model('inswapper_128.onnx', providers=self.app.providers)
                FaceSwapper._swapper_model = self.swapper
                logger.info("Loaded face swapper model: inswapper_128.onnx")
            except Exception as e:
                logger.error(f"Failed to load swapper model: {str(e)}")
                raise

    def swap_face(
        self,
        source_image_path: str,
        target_image_path: str,
        source_embedding_path: Optional[str] = None,
        output_path: Optional[str] = None,
        face_index: int = 0
    ) -> Dict[str, Any]:
        """
        Swap face from source to target image.

        Args:
            source_image_path: Path to source image (face to extract)
            target_image_path: Path to target image (image to swap into)
            source_embedding_path: Optional pre-computed embedding path
            output_path: Path to save result
            face_index: Index of face to replace in target (0 = first/largest)

        Returns:
            Swap result dictionary
        """
        try:
            self._ensure_models_loaded()

            # Read images
            if not os.path.exists(source_image_path):
                raise FileNotFoundError(f"Source image not found: {source_image_path}")
            if not os.path.exists(target_image_path):
                raise FileNotFoundError(f"Target image not found: {target_image_path}")

            source_img = cv2.imread(source_image_path)
            target_img = cv2.imread(target_image_path)

            if source_img is None or target_img is None:
                raise ValueError("Failed to read one or both images")

            logger.info(f"Swapping face: source={source_image_path}, target={target_image_path}")

            # Get source face
            source_face = None
            if source_embedding_path and os.path.exists(source_embedding_path):
                # Load pre-computed embedding
                with open(source_embedding_path, 'rb') as f:
                    embedding_data = pickle.load(f)
                    # Create a face object with the embedding
                    source_faces = self.app.get(source_img)
                    if len(source_faces) > 0:
                        source_face = source_faces[0]
                        source_face.embedding = embedding_data['embedding']
                        logger.info("Using pre-computed source embedding")
            else:
                # Extract source face
                source_faces = self.app.get(source_img)
                if len(source_faces) == 0:
                    return {
                        'success': False,
                        'error': 'No face detected in source image'
                    }
                source_face = source_faces[0]
                logger.info(f"Extracted source face with score {source_face.det_score:.3f}")

            # Get target faces
            target_faces = self.app.get(target_img)
            if len(target_faces) == 0:
                return {
                    'success': False,
                    'error': 'No face detected in target image'
                }

            logger.info(f"Found {len(target_faces)} face(s) in target image")

            # Sort by detection score and select face to replace
            target_faces = sorted(target_faces, key=lambda x: x.det_score, reverse=True)
            if face_index >= len(target_faces):
                face_index = 0

            target_face = target_faces[face_index]
            logger.info(f"Swapping into face {face_index} with score {target_face.det_score:.3f}")

            # Perform face swap
            result_img = target_img.copy()
            result_img = self.swapper.get(result_img, target_face, source_face, paste_back=True)

            # Save result
            if output_path:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                cv2.imwrite(output_path, result_img)
                logger.info(f"Saved swapped image to {output_path}")

            return {
                'success': True,
                'output_path': output_path,
                'source_face_score': float(source_face.det_score),
                'target_face_score': float(target_face.det_score),
                'target_faces_count': len(target_faces)
            }

        except Exception as e:
            logger.error(f"Error swapping faces: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def swap_multiple_faces(
        self,
        source_image_path: str,
        target_image_path: str,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Swap all faces in target image with source face.

        Args:
            source_image_path: Path to source image
            target_image_path: Path to target image
            output_path: Path to save result

        Returns:
            Swap result dictionary
        """
        try:
            self._ensure_models_loaded()

            # Read images
            source_img = cv2.imread(source_image_path)
            target_img = cv2.imread(target_image_path)

            if source_img is None or target_img is None:
                raise ValueError("Failed to read one or both images")

            # Get source face
            source_faces = self.app.get(source_img)
            if len(source_faces) == 0:
                return {
                    'success': False,
                    'error': 'No face detected in source image'
                }
            source_face = source_faces[0]

            # Get all target faces
            target_faces = self.app.get(target_img)
            if len(target_faces) == 0:
                return {
                    'success': False,
                    'error': 'No face detected in target image'
                }

            logger.info(f"Swapping {len(target_faces)} faces")

            # Swap each face
            result_img = target_img.copy()
            for i, target_face in enumerate(target_faces):
                result_img = self.swapper.get(result_img, target_face, source_face, paste_back=True)
                logger.info(f"Swapped face {i+1}/{len(target_faces)}")

            # Save result
            if output_path:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                cv2.imwrite(output_path, result_img)
                logger.info(f"Saved result to {output_path}")

            return {
                'success': True,
                'output_path': output_path,
                'faces_swapped': len(target_faces)
            }

        except Exception as e:
            logger.error(f"Error swapping multiple faces: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }