"""Model loader for InsightFace."""

import os
import logging
from typing import Optional
import insightface
from insightface.app import FaceAnalysis

logger = logging.getLogger(__name__)


class InsightFaceModelLoader:
    """Loader for InsightFace models with caching."""

    _instance: Optional[FaceAnalysis] = None
    _model_name: Optional[str] = None

    @classmethod
    def load_model(
        cls,
        model_name: str = "buffalo_l",
        device: str = "auto",
        det_size: tuple = (640, 640)
    ) -> FaceAnalysis:
        """
        Load InsightFace model with caching.

        Args:
            model_name: Model name (buffalo_l, buffalo_m, buffalo_s)
            device: Device to use (auto, cuda, cpu)
            det_size: Detection size

        Returns:
            FaceAnalysis instance
        """
        # Return cached instance if model name matches
        if cls._instance is not None and cls._model_name == model_name:
            logger.info(f"Using cached InsightFace model: {model_name}")
            return cls._instance

        try:
            logger.info(f"Loading InsightFace model: {model_name} on device: {device}")

            # Determine device
            if device == "auto":
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"

            # Set providers based on device
            if device == "cuda":
                providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
            else:
                providers = ['CPUExecutionProvider']

            # Initialize face analysis
            app = FaceAnalysis(
                name=model_name,
                providers=providers
            )

            # Prepare model
            app.prepare(ctx_id=0 if device == "cuda" else -1, det_size=det_size)

            # Cache the model
            cls._instance = app
            cls._model_name = model_name

            logger.info(f"Successfully loaded InsightFace model: {model_name}")
            return app

        except Exception as e:
            logger.error(f"Failed to load InsightFace model {model_name}: {str(e)}")
            raise RuntimeError(f"Failed to load InsightFace model: {str(e)}")

    @classmethod
    def clear_cache(cls):
        """Clear the cached model."""
        cls._instance = None
        cls._model_name = None
        logger.info("Cleared InsightFace model cache")