"""upscaler implementation."""

import torch
from PIL import Image
import logging
import cv2  # New import for resizing
import numpy as np  # New import for image format conversion

# New import for the Stability AI model
from diffusers import StableDiffusionUpscalePipeline

# Assuming your custom exceptions are in this relative path
from .exceptions import ModelLoadException, ProcessingException

logger = logging.getLogger(__name__)


class FluxUpscaler:
    """
    Upscaler class using the Stability AI Stable Diffusion x4 Upscaler model.
    NOTE: This class retains the name and method signatures of the original FluxUpscaler
    for drop-in compatibility, but internally uses the stabilityai model.
    It now supports 2x, 4x, and 8x scaling factors.
    """

    def __init__(
        self,
        controlnet_model_id: str = "jasperai/Flux.1-dev-Controlnet-Upscaler",
        base_model_id: str = "black-forest-labs/FLUX.1-dev",
        device: str = "cuda",
        torch_dtype: torch.dtype = torch.float16
    ):
        """Initialize the upscaler."""
        self.model_id = "stabilityai/stable-diffusion-x4-upscaler"
        self.device = device if torch.cuda.is_available() else "cpu"
        self.torch_dtype = torch_dtype if self.device == "cuda" else torch.float32
        self.pipeline = None
        self._is_loaded = False
        logger.info(f"FluxUpscaler (now using Stable Diffusion Upscaler: {self.model_id}) initialized with device: {self.device}")

    def load_models(self) -> None:
        """Load the Stable Diffusion Upscale pipeline."""
        try:
            logger.info(f"Loading Stable Diffusion Upscale pipeline: {self.model_id}...")
            self.pipeline = StableDiffusionUpscalePipeline.from_pretrained(
                self.model_id,
                torch_dtype=self.torch_dtype
            )
            self.pipeline.enable_model_cpu_offload()
            self.pipeline.enable_attention_slicing()
            self._is_loaded = True
            logger.info("Stable Diffusion Upscale pipeline loaded successfully with memory optimizations.")
        except Exception as e:
            logger.error(f"Failed to load Stable Diffusion Upscale pipeline: {str(e)}")
            raise ModelLoadException(f"Failed to load AI models: {str(e)}")

    def ensure_loaded(self) -> None:
        """Ensure models are loaded before processing."""
        if not self._is_loaded:
            self.load_models()

    def upscale_image(
        self,
        image: Image.Image,
        scale_factor: int = 4
    ) -> Image.Image:
        """
        Upscale an image by a factor of 2, 4, or 8.
        
        Args:
            image (Image.Image): Input PIL Image to upscale.
            scale_factor (int): The desired upscale factor. Must be 2, 4, or 8.
            
        Returns:
            Image.Image: Upscaled PIL Image.
        """
        self.ensure_loaded()
        
        if scale_factor not in [2, 4, 8]:
            raise ValueError(f"Scale factor must be 2, 4, or 8, but got {scale_factor}")

        w, h = image.size
        logger.info(f"Starting upscale process for factor {scale_factor}x on image of size {w}x{h}")
        
        prompt = "a high resolution photograph, sharp focus, detailed, 4k, professional"

        try:
            # --- Case: 4x Upscale (Directly use the model) ---
            if scale_factor == 4:
                upscaled_image = self.pipeline(prompt=prompt, image=image).images[0]

            # --- Case: 2x Upscale (Upscale to 4x, then downscale) ---
            elif scale_factor == 2:
                upscaled_4x_image = self.pipeline(prompt=prompt, image=image).images[0]
                
                target_w, target_h = w * 2, h * 2
                
                # Convert PIL (RGB) to OpenCV (BGR) format for resizing
                cv2_img = cv2.cvtColor(np.array(upscaled_4x_image), cv2.COLOR_RGB2BGR)
                # Resize using INTER_AREA for best quality when shrinking
                resized_cv2_img = cv2.resize(cv2_img, (target_w, target_h), interpolation=cv2.INTER_AREA)
                # Convert back to PIL (RGB) format
                upscaled_image = Image.fromarray(cv2.cvtColor(resized_cv2_img, cv2.COLOR_BGR2RGB))

            # --- Case: 8x Upscale (Upscale 4x twice, then downscale) ---
            elif scale_factor == 8:
                # First 4x pass
                upscaled_4x_image = self.pipeline(prompt=prompt, image=image).images[0]
                # Second 4x pass (on the 4x upscaled image)
                upscaled_16x_image = self.pipeline(prompt=prompt, image=upscaled_4x_image).images[0]
                # Downscale from 16x to the final 8x target
                target_w, target_h = w * 8, h * 8
                cv2_img = cv2.cvtColor(np.array(upscaled_16x_image), cv2.COLOR_RGB2BGR)
                resized_cv2_img = cv2.resize(cv2_img, (target_w, target_h), interpolation=cv2.INTER_AREA)
                upscaled_image = Image.fromarray(cv2.cvtColor(resized_cv2_img, cv2.COLOR_BGR2RGB))
            uw, uh = upscaled_image.size
            logger.info(f"Upscaling for factor {scale_factor}x completed successfully. Final size: {uw}x{uh}")
            
            return upscaled_image

        except Exception as e:
            logger.error(f"Failed to upscale image with Stable Diffusion: {str(e)}")
            raise ProcessingException(f"Failed to upscale image: {str(e)}")

    def get_model_info(self) -> dict:
        """Get information about the loaded model."""
        return {
            "controlnet_model_id": "N/A (Using Stable Diffusion Upscaler)",
            "base_model_id": self.model_id,
            "device": self.device,
            "torch_dtype": str(self.torch_dtype),
            "is_loaded": self._is_loaded,
            "cuda_available": torch.cuda.is_available()
        }
