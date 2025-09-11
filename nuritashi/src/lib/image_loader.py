"""
Image Loader for Nuritashi API

This module handles loading and validation of image files.
"""

import io
from PIL import Image
import numpy as np
from typing import Union, Tuple
import logging

logger = logging.getLogger(__name__)


class ImageLoader:
    """
    Utility class for loading and validating image files.
    """
    
    SUPPORTED_FORMATS = {'PNG', 'JPEG', 'JPG', 'BMP', 'TIFF', 'WEBP'}
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 10MB
    MIN_DIMENSIONS = (10, 10)
    MAX_DIMENSIONS = (10000, 10000)
    
    @classmethod
    def load_from_bytes(cls, image_bytes: bytes) -> Image.Image:
        """
        Load an image from bytes.
        
        Args:
            image_bytes: Raw image data as bytes
            
        Returns:
            PIL Image object
            
        Raises:
            ValueError: If image format is not supported or file is too large
            IOError: If image cannot be loaded
        """
        # Check file size
        if len(image_bytes) > cls.MAX_FILE_SIZE:
            raise ValueError(f"File size too large. Maximum allowed: {cls.MAX_FILE_SIZE} bytes")
        
        try:
            # Load image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Validate format
            if image.format not in cls.SUPPORTED_FORMATS:
                raise ValueError(f"Unsupported image format: {image.format}. "
                               f"Supported formats: {', '.join(cls.SUPPORTED_FORMATS)}")
            
            # Convert to RGB if necessary
            if image.mode not in ('RGB', 'RGBA'):
                image = image.convert('RGB')
            
            # Validate dimensions
            width, height = image.size
            if width < cls.MIN_DIMENSIONS[0] or height < cls.MIN_DIMENSIONS[1]:
                raise ValueError(f"Image too small. Minimum dimensions: {cls.MIN_DIMENSIONS}")
            
            if width > cls.MAX_DIMENSIONS[0] or height > cls.MAX_DIMENSIONS[1]:
                raise ValueError(f"Image too large. Maximum dimensions: {cls.MAX_DIMENSIONS}")
            
            return image
            
        except Exception as e:
            if isinstance(e, ValueError):
                raise
            raise IOError(f"Failed to load image: {str(e)}")
    
    @classmethod
    def validate_aspect_ratio(cls, aspect_ratio: Union[str, Tuple[int, int]]) -> Tuple[int, int]:
        """
        Validate and normalize aspect ratio input.
        
        Args:
            aspect_ratio: Aspect ratio as string "W:H" or tuple (W, H)
            
        Returns:
            Normalized aspect ratio as (width, height) tuple
            
        Raises:
            ValueError: If aspect ratio format is invalid
        """
        if isinstance(aspect_ratio, str):
            try:
                parts = aspect_ratio.split(':')
                if len(parts) != 2:
                    raise ValueError("Aspect ratio must be in format 'W:H'")
                
                width = int(parts[0])
                height = int(parts[1])
                
                if width <= 0 or height <= 0:
                    raise ValueError("Aspect ratio values must be positive integers")
                
                return (width, height)
                
            except ValueError as e:
                if "invalid literal" in str(e):
                    raise ValueError("Aspect ratio must contain only integers")
                raise
                
        elif isinstance(aspect_ratio, (tuple, list)):
            if len(aspect_ratio) != 2:
                raise ValueError("Aspect ratio tuple must contain exactly 2 values")
            
            width, height = aspect_ratio
            if not isinstance(width, int) or not isinstance(height, int):
                raise ValueError("Aspect ratio values must be integers")
            
            if width <= 0 or height <= 0:
                raise ValueError("Aspect ratio values must be positive integers")
            
            return (width, height)
        
        else:
            raise ValueError("Aspect ratio must be a string 'W:H' or tuple (W, H)")
    
    @classmethod
    def get_image_info(cls, image: Image.Image) -> dict:
        """
        Get information about an image.
        
        Args:
            image: PIL Image object
            
        Returns:
            Dictionary containing image metadata
        """
        return {
            "size": image.size,
            "mode": image.mode,
            "format": image.format,
            "aspect_ratio": image.size[0] / image.size[1],
            "width": image.size[0],
            "height": image.size[1]
        }
