"""
Image utilities for Nuritashi API

This module provides utility functions for image processing and manipulation.
"""

import base64
import io
from PIL import Image
import numpy as np
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def image_to_base64(image: Image.Image, format: str = "PNG") -> str:
    """
    Convert PIL Image to base64 encoded string.
    
    Args:
        image: PIL Image object
        format: Output format (PNG, JPEG, etc.)
        
    Returns:
        Base64 encoded image string with data URI prefix
    """
    buffer = io.BytesIO()
    image.save(buffer, format=format)
    img_bytes = buffer.getvalue()
    
    # Encode to base64
    img_base64 = base64.b64encode(img_bytes).decode('utf-8')
    
    # Create data URI
    mime_type = f"image/{format.lower()}"
    data_uri = f"data:{mime_type};base64,{img_base64}"
    
    return data_uri


def base64_to_image(base64_string: str) -> Image.Image:
    """
    Convert base64 encoded string to PIL Image.
    
    Args:
        base64_string: Base64 encoded image string (with or without data URI prefix)
        
    Returns:
        PIL Image object
    """
    # Remove data URI prefix if present
    if ',' in base64_string:
        base64_string = base64_string.split(',')[1]
    
    # Decode base64
    img_bytes = base64.b64decode(base64_string)
    
    # Create PIL Image
    image = Image.open(io.BytesIO(img_bytes))
    
    return image


def resize_image_proportionally(image: Image.Image, max_size: Tuple[int, int]) -> Image.Image:
    """
    Resize image proportionally to fit within maximum dimensions.
    
    Args:
        image: PIL Image object
        max_size: Maximum dimensions (width, height)
        
    Returns:
        Resized PIL Image
    """
    max_width, max_height = max_size
    original_width, original_height = image.size
    
    # Calculate scaling factor
    scale_w = max_width / original_width
    scale_h = max_height / original_height
    scale = min(scale_w, scale_h)
    
    # Calculate new dimensions
    new_width = int(original_width * scale)
    new_height = int(original_height * scale)
    
    # Resize image
    resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
    
    return resized_image


def crop_image_center(image: Image.Image, size: Tuple[int, int]) -> Image.Image:
    """
    Crop image from center to specified size.
    
    Args:
        image: PIL Image object
        size: Target size (width, height)
        
    Returns:
        Cropped PIL Image
    """
    target_width, target_height = size
    original_width, original_height = image.size
    
    # Calculate crop coordinates
    left = (original_width - target_width) // 2
    top = (original_height - target_height) // 2
    right = left + target_width
    bottom = top + target_height
    
    # Crop image
    cropped_image = image.crop((left, top, right, bottom))
    
    return cropped_image


def get_image_histogram(image: Image.Image) -> dict:
    """
    Get color histogram information for an image.
    
    Args:
        image: PIL Image object
        
    Returns:
        Dictionary containing histogram statistics
    """
    # Convert to RGB if necessary
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Get histogram
    histogram = image.histogram()
    
    # Split into R, G, B channels
    r_hist = histogram[0:256]
    g_hist = histogram[256:512]
    b_hist = histogram[512:768]
    
    # Calculate statistics
    r_mean = sum(i * count for i, count in enumerate(r_hist)) / sum(r_hist)
    g_mean = sum(i * count for i, count in enumerate(g_hist)) / sum(g_hist)
    b_mean = sum(i * count for i, count in enumerate(b_hist)) / sum(b_hist)
    
    return {
        "r_mean": r_mean,
        "g_mean": g_mean,
        "b_mean": b_mean,
        "r_histogram": r_hist,
        "g_histogram": g_hist,
        "b_histogram": b_hist
    }


def calculate_image_entropy(image: Image.Image) -> float:
    """
    Calculate the entropy of an image (measure of information content).
    
    Args:
        image: PIL Image object
        
    Returns:
        Entropy value (higher = more complex)
    """
    # Convert to grayscale
    if image.mode != 'L':
        image = image.convert('L')
    
    # Convert to numpy array
    img_array = np.array(image)
    
    # Calculate histogram
    hist, _ = np.histogram(img_array, bins=256, range=(0, 256))
    
    # Normalize histogram
    hist = hist / hist.sum()
    
    # Calculate entropy
    entropy = -np.sum(hist * np.log2(hist + 1e-10))
    
    return float(entropy)


def validate_image_quality(image: Image.Image, min_entropy: float = 1.0) -> bool:
    """
    Validate image quality based on entropy.
    
    Args:
        image: PIL Image object
        min_entropy: Minimum entropy threshold
        
    Returns:
        True if image quality is acceptable
    """
    entropy = calculate_image_entropy(image)
    return entropy >= min_entropy
