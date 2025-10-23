"""Stable Diffusion image generation."""

import os
import logging
import torch
from typing import Optional, Dict, Any
from pathlib import Path
from diffusers import AutoPipelineForText2Image, DPMSolverMultistepScheduler
from PIL import Image
import numpy as np

logger = logging.getLogger(__name__)


class StableDiffusionGenerator:
    """Wrapper for Stable Diffusion Turbo generation."""

    _instance: Optional['StableDiffusionGenerator'] = None
    _model_id: Optional[str] = None

    def __init__(
        self,
        model_id: str = "stabilityai/sd-turbo",
        device: str = "auto",
        enable_attention_slicing: bool = True,
        enable_vae_slicing: bool = True
    ):
        """
        Initialize Stable Diffusion generator.

        Args:
            model_id: HuggingFace model ID
            device: Device to use (auto, cuda, cpu)
            enable_attention_slicing: Enable attention slicing for memory efficiency
            enable_vae_slicing: Enable VAE slicing for memory efficiency
        """
        self.model_id = model_id
        self.enable_attention_slicing = enable_attention_slicing
        self.enable_vae_slicing = enable_vae_slicing

        # Determine device
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        self.pipe = None
        logger.info(f"StableDiffusionGenerator initialized with model: {model_id}, device: {self.device}")

    def _load_pipeline(self):
        """Load the diffusion pipeline."""
        if self.pipe is not None:
            return

        try:
            logger.info(f"Loading Stable Diffusion model: {self.model_id}")

            # Load pipeline
            self.pipe = AutoPipelineForText2Image.from_pretrained(
                self.model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                use_safetensors=True
            )

            # Move to device
            self.pipe = self.pipe.to(self.device)

            # Memory optimizations
            if self.enable_attention_slicing:
                self.pipe.enable_attention_slicing()
                logger.info("Enabled attention slicing")

            if self.enable_vae_slicing:
                self.pipe.enable_vae_slicing()
                logger.info("Enabled VAE slicing")

            # Use DPM++ solver for better quality
            if hasattr(self.pipe, 'scheduler'):
                self.pipe.scheduler = DPMSolverMultistepScheduler.from_config(
                    self.pipe.scheduler.config
                )
                logger.info("Configured DPM++ scheduler")

            logger.info(f"Successfully loaded Stable Diffusion pipeline on {self.device}")

        except Exception as e:
            logger.error(f"Failed to load Stable Diffusion pipeline: {str(e)}")
            raise RuntimeError(f"Failed to load SD pipeline: {str(e)}")

    def generate(
        self,
        prompt: str,
        negative_prompt: Optional[str] = None,
        num_inference_steps: int = 4,
        guidance_scale: float = 0.0,
        width: int = 512,
        height: int = 512,
        seed: Optional[int] = None,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate image from text prompt.

        Args:
            prompt: Text prompt
            negative_prompt: Negative prompt
            num_inference_steps: Number of denoising steps
            guidance_scale: Guidance scale (0.0 for SD-Turbo)
            width: Output width
            height: Output height
            seed: Random seed for reproducibility
            output_path: Path to save generated image

        Returns:
            Generation result dictionary
        """
        try:
            self._load_pipeline()

            # Set random seed
            if seed is None:
                seed = torch.randint(0, 2**32 - 1, (1,)).item()

            generator = torch.Generator(device=self.device).manual_seed(seed)

            logger.info(
                f"Generating image: prompt='{prompt[:50]}...', "
                f"steps={num_inference_steps}, size={width}x{height}, seed={seed}"
            )

            # Generate image
            result = self.pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_inference_steps=num_inference_steps,
                guidance_scale=guidance_scale,
                width=width,
                height=height,
                generator=generator
            )

            image = result.images[0]

            # Save image if output path provided
            if output_path:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                image.save(output_path, quality=95)
                logger.info(f"Saved generated image to {output_path}")

            return {
                'success': True,
                'image': image,
                'output_path': output_path,
                'seed': seed,
                'width': width,
                'height': height,
                'num_inference_steps': num_inference_steps
            }

        except Exception as e:
            logger.error(f"Error generating image: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def generate_batch(
        self,
        prompts: list,
        **kwargs
    ) -> list:
        """
        Generate multiple images from prompts.

        Args:
            prompts: List of text prompts
            **kwargs: Arguments passed to generate()

        Returns:
            List of generation results
        """
        results = []
        for i, prompt in enumerate(prompts):
            logger.info(f"Generating image {i+1}/{len(prompts)}")
            result = self.generate(prompt=prompt, **kwargs)
            results.append(result)

        return results

    def clear_cache(self):
        """Clear model from memory."""
        if self.pipe is not None:
            del self.pipe
            self.pipe = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            logger.info("Cleared SD pipeline from memory")

    @classmethod
    def get_instance(
        cls,
        model_id: str = "stabilityai/sd-turbo",
        device: str = "auto"
    ) -> 'StableDiffusionGenerator':
        """
        Get singleton instance of generator.

        Args:
            model_id: Model ID
            device: Device to use

        Returns:
            Generator instance
        """
        if cls._instance is None or cls._model_id != model_id:
            cls._instance = cls(model_id=model_id, device=device)
            cls._model_id = model_id

        return cls._instance