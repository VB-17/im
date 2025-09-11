"""
Image Processor for Nuritashi API

This module handles the core logic for adjusting image dimensions
by filling missing areas with background content.
"""

import cv2
import os
import numpy as np
from PIL import Image
from typing import Tuple, Dict, Any
import logging
import torch
import base64
from io import BytesIO


from .outpainter import StableDiffusionOutpainter

logger = logging.getLogger(__name__)


class ImageProcessor:
    """
    Main processor for adjusting image dimensions.
    
    This class handles:
    1. Determining fill direction (horizontal vs vertical)
    2. Classifying image background type (solid vs complex)
    3. Filling missing areas with appropriate background content
    """
    
    def __init__(self, solid_std_threshold: float = 12.0, border_px: int = 12):
        """
        Initialize the image processor.
        
        Args:
            solid_std_threshold: Threshold for classifying solid vs complex backgrounds
            border_px: Number of pixels to sample from image borders
        """
        self.solid_std_threshold = solid_std_threshold
        self.border_px = border_px
        self.pipeline = StableDiffusionOutpainter()
    
        
    def sample_border_stats(self, img: Image.Image, border_px: int = None) -> Tuple[float, Tuple[int, int, int]]:
        """
        Sample border pixels to analyze background characteristics.
        
        Args:
            img: PIL Image to analyze
            border_px: Number of pixels to sample from borders (uses instance default if None)
            
        Returns:
            Tuple of (standard_deviation, mean_color_rgb)
        """
        if border_px is None:
            border_px = self.border_px
            
        arr = np.array(img.convert("RGB"))
        h, w, _ = arr.shape
        b = max(2, min(border_px, min(h, w) // 10))
        
        # Sample border pixels
        top = arr[0:b, :, :]
        bottom = arr[h-b:h, :, :]
        left = arr[:, 0:b, :]
        right = arr[:, w-b:w, :]
        
        # Combine all border pixels
        border = np.concatenate([
            top.reshape(-1, 3),
            bottom.reshape(-1, 3),
            left.reshape(-1, 3),
            right.reshape(-1, 3)
        ], axis=0)
        
        # Calculate statistics
        std = border.std(axis=0).mean()
        mean = tuple(border.mean(axis=0).astype(np.uint8).tolist())
        
        return float(std), mean
    
    def classify_background_type(self, img: Image.Image) -> str:
        """
        Classify the background type as 'solid' or 'complex'.
        
        Args:
            img: PIL Image to classify
            
        Returns:
            'solid' for uniform backgrounds, 'complex' for varied backgrounds
        """
        std, _ = self.sample_border_stats(img)
        
        if std < self.solid_std_threshold:
            return "solid"
        return "complex"
    
    def fill_solid_background(self, img: Image.Image, canvas_size: Tuple[int, int], 
                            fill_color: Tuple[int, int, int]) -> Image.Image:
        """
        Fill missing areas with solid color for uniform backgrounds.
        
        Args:
            img: Original PIL Image
            canvas_size: Target canvas size (width, height)
            fill_color: RGB color to use for filling
            
        Returns:
            PIL Image with solid background fill
        """
        W, H = canvas_size
        w0, h0 = img.size
        
        # Create new canvas with solid color
        bg = Image.new("RGB", (W, H), fill_color)
        
        # Calculate position to center the original image
        x_offset = (W - w0) // 2
        y_offset = (H - h0) // 2
        
        # Paste original image onto the canvas
        bg.paste(img, (x_offset, y_offset))
        
        return bg
    
    def fill_complex_background(self, img: Image.Image, canvas_size: Tuple[int, int]) -> Image.Image:
        """
        Fill missing areas using complex background processing with FLUX Stable Diffusion.
        
        Args:
            img: Original PIL Image
            canvas_size: Target canvas size (width, height)
            
        Returns:
            PIL Image with complex background fill
        """
        width,height = canvas_size
        return self.pipeline.outpaint(img, width, height)

    
    def process_image_with_target_dimensions(self, img: Image.Image, target_width: int, target_height: int, mode: str = "auto", direction: str = "center") -> Dict[str, Any]:
        """
        Process image to match exact target dimensions.
        
        Args:
            img: Original PIL Image
            target_width: Target width in pixels
            target_height: Target height in pixels
            mode: Processing mode ("auto", "openCV", "GenerativeAI")
            direction: Direction to fill in
        Returns:
            Dictionary containing processed image and metadata
        """
        try:
            canvas_size = (target_width, target_height)            
            # Determine background type based on mode
            if mode == "openCV":
                # Force solid background processing
                background_type = "solid"
            elif mode == "GenerativeAI":
                # Force complex background processing
                background_type = "complex"
            else:  # mode == "auto"
                # Auto-classify background type
                background_type = self.classify_background_type(img)
            
            # Process based on determined background type
            if background_type == "solid":
                # Get average border color for solid fill
                _, mean_color = self.sample_border_stats(img)
                processed_img = self.fill_solid_background(img, canvas_size, mean_color)
            else:
                # Use complex background processing
                processed_img = self.fill_complex_background(img, canvas_size)
            
            return {
                "processed_image": processed_img,
                "original_size": img.size,
                "target_size": canvas_size,
                "processing_mode": mode
            }
            
        except Exception as e:
            logger.error(f"Error processing image with target dimensions: {str(e)}")
            raise
        
    
    def img_to_base64(self, img: Image.Image) -> str :
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

