"""Custom operator for Stable Diffusion generation."""

import sys
import os
import logging
from pathlib import Path
from airflow.models import BaseOperator
from airflow.utils.decorators import apply_defaults

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from ml_models.stable_diffusion import StableDiffusionGenerator, PromptEnhancer

logger = logging.getLogger(__name__)


class SDGenerationOperator(BaseOperator):
    """Operator for Stable Diffusion image generation."""

    template_fields = ('prompt', 'output_path', 'task_id')

    @apply_defaults
    def __init__(
        self,
        prompt: str,
        output_path: str,
        task_id: str,
        negative_prompt: str = None,
        style: str = None,
        model_id: str = "stabilityai/sd-turbo",
        device: str = "auto",
        num_inference_steps: int = 4,
        guidance_scale: float = 0.0,
        width: int = 512,
        height: int = 512,
        seed: int = None,
        enhance_prompt: bool = True,
        *args,
        **kwargs
    ):
        """
        Initialize SD generation operator.

        Args:
            prompt: Text prompt
            output_path: Path to save generated image
            task_id: Unique task identifier
            negative_prompt: Negative prompt
            style: Style preset
            model_id: Stable Diffusion model ID
            device: Device to use
            num_inference_steps: Number of inference steps
            guidance_scale: Guidance scale
            width: Output width
            height: Output height
            seed: Random seed
            enhance_prompt: Whether to enhance the prompt
        """
        super().__init__(*args, **kwargs)
        self.prompt = prompt
        self.output_path = output_path
        self.task_id = task_id
        self.negative_prompt = negative_prompt
        self.style = style
        self.model_id = model_id
        self.device = device
        self.num_inference_steps = num_inference_steps
        self.guidance_scale = guidance_scale
        self.width = width
        self.height = height
        self.seed = seed
        self.enhance_prompt = enhance_prompt

    def execute(self, context):
        """Execute image generation."""
        logger.info(f"Generating image with prompt: '{self.prompt}'")

        try:
            # Enhance prompt if requested
            final_prompt = self.prompt
            final_negative = self.negative_prompt

            if self.enhance_prompt:
                enhancer = PromptEnhancer()
                final_prompt = enhancer.enhance_prompt(
                    prompt=self.prompt,
                    style=self.style,
                    add_quality=True
                )
                final_negative = enhancer.get_negative_prompt(
                    custom_negative=self.negative_prompt
                )
                logger.info(f"Enhanced prompt: '{final_prompt}'")

            # Create output directory
            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

            # Initialize generator
            generator = StableDiffusionGenerator.get_instance(
                model_id=self.model_id,
                device=self.device
            )

            # Generate image
            result = generator.generate(
                prompt=final_prompt,
                negative_prompt=final_negative,
                num_inference_steps=self.num_inference_steps,
                guidance_scale=self.guidance_scale,
                width=self.width,
                height=self.height,
                seed=self.seed,
                output_path=self.output_path
            )

            if not result.get('success'):
                error_msg = result.get('error', 'Unknown error')
                logger.error(f"Image generation failed: {error_msg}")
                raise RuntimeError(f"Image generation failed: {error_msg}")

            logger.info(
                f"Successfully generated image: "
                f"seed={result.get('seed')}, "
                f"size={self.width}x{self.height}, "
                f"path={self.output_path}"
            )

            # Push results to XCom
            context['task_instance'].xcom_push(key='generated_image_path', value=self.output_path)
            context['task_instance'].xcom_push(key='seed', value=result.get('seed'))
            context['task_instance'].xcom_push(key='enhanced_prompt', value=final_prompt)

            return result

        except Exception as e:
            logger.error(f"Error in SD generation: {str(e)}", exc_info=True)
            raise