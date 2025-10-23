"""Prompt enhancement for better generation quality."""

import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class PromptEnhancer:
    """Enhance prompts for better Stable Diffusion generation."""

    # Quality enhancers
    QUALITY_TOKENS = [
        "high quality",
        "detailed",
        "professional",
        "sharp focus",
        "8k"
    ]

    # Style tokens
    STYLE_TOKENS = {
        "portrait": ["portrait photography", "studio lighting", "bokeh"],
        "artistic": ["artistic", "creative", "unique perspective"],
        "realistic": ["photorealistic", "realistic", "lifelike"],
        "professional": ["professional headshot", "business attire", "formal"]
    }

    # Negative prompt defaults
    DEFAULT_NEGATIVE_PROMPT = (
        "low quality, blurry, distorted, deformed, disfigured, "
        "bad anatomy, bad proportions, extra limbs, missing limbs, "
        "duplicate, cropped, worst quality, low resolution, "
        "watermark, signature, text, jpeg artifacts"
    )

    def __init__(self):
        """Initialize prompt enhancer."""
        self.logger = logger

    def enhance_prompt(
        self,
        prompt: str,
        style: Optional[str] = None,
        add_quality: bool = True
    ) -> str:
        """
        Enhance user prompt for better generation.

        Args:
            prompt: Original user prompt
            style: Optional style (portrait, artistic, realistic, professional)
            add_quality: Whether to add quality tokens

        Returns:
            Enhanced prompt
        """
        try:
            enhanced_parts = [prompt.strip()]

            # Add style-specific tokens
            if style and style.lower() in self.STYLE_TOKENS:
                style_tokens = self.STYLE_TOKENS[style.lower()]
                enhanced_parts.extend(style_tokens)
                logger.info(f"Added style tokens for '{style}': {style_tokens}")

            # Add quality tokens
            if add_quality:
                enhanced_parts.extend(self.QUALITY_TOKENS)

            # Join with commas
            enhanced = ", ".join(enhanced_parts)

            logger.info(f"Enhanced prompt: '{prompt}' -> '{enhanced}'")
            return enhanced

        except Exception as e:
            logger.error(f"Error enhancing prompt: {str(e)}")
            return prompt  # Return original on error

    def get_negative_prompt(
        self,
        custom_negative: Optional[str] = None
    ) -> str:
        """
        Get negative prompt with optional custom additions.

        Args:
            custom_negative: Optional custom negative prompt to append

        Returns:
            Complete negative prompt
        """
        try:
            negative_parts = [self.DEFAULT_NEGATIVE_PROMPT]

            if custom_negative and custom_negative.strip():
                negative_parts.append(custom_negative.strip())

            negative = ", ".join(negative_parts)
            return negative

        except Exception as e:
            logger.error(f"Error building negative prompt: {str(e)}")
            return self.DEFAULT_NEGATIVE_PROMPT

    def analyze_prompt(self, prompt: str) -> Dict[str, any]:
        """
        Analyze prompt and provide suggestions.

        Args:
            prompt: User prompt

        Returns:
            Analysis results with suggestions
        """
        analysis = {
            'length': len(prompt),
            'word_count': len(prompt.split()),
            'has_quality_tokens': False,
            'detected_style': None,
            'suggestions': []
        }

        # Check for quality tokens
        prompt_lower = prompt.lower()
        for token in self.QUALITY_TOKENS:
            if token in prompt_lower:
                analysis['has_quality_tokens'] = True
                break

        # Detect style
        for style, tokens in self.STYLE_TOKENS.items():
            if any(token in prompt_lower for token in tokens):
                analysis['detected_style'] = style
                break

        # Generate suggestions
        if analysis['word_count'] < 3:
            analysis['suggestions'].append("Prompt is very short, consider adding more details")

        if not analysis['has_quality_tokens']:
            analysis['suggestions'].append("Consider adding quality descriptors")

        if analysis['length'] > 500:
            analysis['suggestions'].append("Prompt is very long, consider simplifying")

        return analysis