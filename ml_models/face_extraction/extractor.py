"""Face extraction and embedding generation."""

import os
import cv2
import numpy as np
import pickle
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path

from .model_loader import InsightFaceModelLoader

logger = logging.getLogger(__name__)


class FaceExtractor:
    """Extract faces and embeddings from images using InsightFace."""

    def __init__(
        self,
        model_name: str = "buffalo_l",
        device: str = "auto",
        det_threshold: float = 0.5
    ):
        """
        Initialize face extractor.

        Args:
            model_name: InsightFace model name
            device: Device to use (auto, cuda, cpu)
            det_threshold: Face detection confidence threshold
        """
        self.model_name = model_name
        self.device = device
        self.det_threshold = det_threshold
        self.app = None

    def _ensure_model_loaded(self):
        """Ensure the model is loaded."""
        if self.app is None:
            self.app = InsightFaceModelLoader.load_model(
                model_name=self.model_name,
                device=self.device
            )

    def extract_face(
        self,
        image_path: str,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Extract face from image and save embedding.

        Args:
            image_path: Path to input image
            output_dir: Directory to save embedding (optional)

        Returns:
            Dictionary with extraction results
        """
        try:
            self._ensure_model_loaded()

            # Read image
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"Image not found: {image_path}")

            img = cv2.imread(image_path)
            if img is None:
                raise ValueError(f"Failed to read image: {image_path}")

            logger.info(f"Processing image: {image_path}, shape: {img.shape}")

            # Detect faces
            faces = self.app.get(img)

            if len(faces) == 0:
                logger.warning(f"No faces detected in {image_path}")
                return {
                    'success': False,
                    'error': 'No faces detected in the image',
                    'face_count': 0
                }

            if len(faces) > 1:
                logger.warning(f"Multiple faces detected ({len(faces)}), using the largest one")

            # Get the face with highest detection score
            face = max(faces, key=lambda x: x.det_score)

            if face.det_score < self.det_threshold:
                logger.warning(f"Face detection score {face.det_score} below threshold {self.det_threshold}")
                return {
                    'success': False,
                    'error': f'Face detection confidence too low: {face.det_score:.2f}',
                    'face_count': len(faces)
                }

            # Extract face data
            result = {
                'success': True,
                'face_count': len(faces),
                'embedding': face.embedding,
                'bbox': face.bbox.tolist(),
                'det_score': float(face.det_score),
                'landmarks': face.kps.tolist() if hasattr(face, 'kps') else None,
                'gender': face.gender if hasattr(face, 'gender') else None,
                'age': int(face.age) if hasattr(face, 'age') else None
            }

            # Save embedding if output directory provided
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)

                # Save embedding as pickle
                embedding_path = os.path.join(output_dir, 'face_embedding.pkl')
                with open(embedding_path, 'wb') as f:
                    pickle.dump({
                        'embedding': face.embedding,
                        'bbox': face.bbox,
                        'landmarks': face.kps if hasattr(face, 'kps') else None,
                        'det_score': face.det_score
                    }, f)

                result['embedding_path'] = embedding_path
                logger.info(f"Saved face embedding to {embedding_path}")

                # Save cropped face
                bbox = face.bbox.astype(int)
                face_crop = img[bbox[1]:bbox[3], bbox[0]:bbox[2]]
                face_crop_path = os.path.join(output_dir, 'face_crop.jpg')
                cv2.imwrite(face_crop_path, face_crop)
                result['face_crop_path'] = face_crop_path
                logger.info(f"Saved cropped face to {face_crop_path}")

            logger.info(f"Successfully extracted face with score {face.det_score:.3f}")
            return result

        except Exception as e:
            logger.error(f"Error extracting face from {image_path}: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def load_embedding(self, embedding_path: str) -> Optional[np.ndarray]:
        """
        Load face embedding from file.

        Args:
            embedding_path: Path to embedding pickle file

        Returns:
            Face embedding array or None
        """
        try:
            with open(embedding_path, 'rb') as f:
                data = pickle.load(f)
                return data.get('embedding')
        except Exception as e:
            logger.error(f"Error loading embedding from {embedding_path}: {str(e)}")
            return None

    def compare_faces(
        self,
        embedding1: np.ndarray,
        embedding2: np.ndarray
    ) -> float:
        """
        Compare two face embeddings using cosine similarity.

        Args:
            embedding1: First face embedding
            embedding2: Second face embedding

        Returns:
            Similarity score (0-1, higher is more similar)
        """
        try:
            # Normalize embeddings
            emb1_norm = embedding1 / np.linalg.norm(embedding1)
            emb2_norm = embedding2 / np.linalg.norm(embedding2)

            # Compute cosine similarity
            similarity = np.dot(emb1_norm, emb2_norm)

            return float(similarity)
        except Exception as e:
            logger.error(f"Error comparing faces: {str(e)}")
            return 0.0