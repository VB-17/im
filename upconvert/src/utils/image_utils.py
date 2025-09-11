"""Image utility functions for processing and file operations."""

import os
import uuid
from datetime import datetime
from typing import Optional, Tuple
from PIL import Image
import logging

logger = logging.getLogger(__name__)


def save_image(
    image: Image.Image,
    output_dir: str,
    filename: Optional[str] = None,
    format: str = "PNG",
    quality: int = 95
) -> str:
    """Save an image to disk.
    
    Args:
        image: PIL Image to save.
        output_dir: Directory to save the image.
        filename: Optional custom filename. If None, generates one.
        format: Image format (PNG, JPEG, etc.).
        quality: JPEG quality (1-100).
        
    Returns:
        Path to the saved image file.
    """
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate filename if not provided
    if filename is None:
        filename = generate_filename(format.lower())
    
    # Ensure filename has correct extension
    if not filename.lower().endswith(f".{format.lower()}"):
        filename = f"{filename}.{format.lower()}"
    
    filepath = os.path.join(output_dir, filename)
    
    # Save the image
    if format.upper() == "JPEG":
        # Convert to RGB for JPEG
        if image.mode in ("RGBA", "LA", "P"):
            # Create white background for transparency
            background = Image.new("RGB", image.size, (255, 255, 255))
            if image.mode == "P":
                image = image.convert("RGBA")
            background.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
            image = background
        image.save(filepath, format=format, quality=quality, optimize=True)
    else:
        image.save(filepath, format=format, optimize=True)
    
    logger.info(f"Image saved to: {filepath}")
    return filepath


def generate_filename(extension: str = "png", prefix: str = "upscaled") -> str:
    """Generate a unique filename with timestamp.
    
    Args:
        extension: File extension (without dot).
        prefix: Filename prefix.
        
    Returns:
        Generated filename.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    return f"{prefix}_{timestamp}_{unique_id}.{extension}"


def get_file_extension(filename: str) -> str:
    """Get file extension from filename.
    
    Args:
        filename: The filename.
        
    Returns:
        File extension (lowercase, without dot).
    """
    return os.path.splitext(filename)[1].lower().lstrip('.')


def optimize_image_for_web(
    image: Image.Image,
    max_size: Tuple[int, int] = (2048, 2048),
    quality: int = 85
) -> Image.Image:
    """Optimize image for web display.
    
    Args:
        image: PIL Image to optimize.
        max_size: Maximum size (width, height).
        quality: JPEG quality for optimization.
        
    Returns:
        Optimized PIL Image.
    """
    # Resize if too large
    if image.size[0] > max_size[0] or image.size[1] > max_size[1]:
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        logger.info(f"Image resized to: {image.size}")
    
    # Convert to RGB if necessary for web compatibility
    if image.mode in ("RGBA", "LA", "P"):
        # Create white background for transparency
        background = Image.new("RGB", image.size, (255, 255, 255))
        if image.mode == "P":
            image = image.convert("RGBA")
        background.paste(image, mask=image.split()[-1] if image.mode == "RGBA" else None)
        image = background
        logger.info("Image converted to RGB for web compatibility")
    
    return image


def calculate_upscaled_dimensions(
    original_width: int,
    original_height: int,
    scale_factor: int
) -> Tuple[int, int]:
    """Calculate upscaled dimensions.
    
    Args:
        original_width: Original image width.
        original_height: Original image height.
        scale_factor: Scale factor to apply.
        
    Returns:
        Tuple of (new_width, new_height).
    """
    return (original_width * scale_factor, original_height * scale_factor)


def get_image_info(image: Image.Image) -> dict:
    """Get comprehensive image information.
    
    Args:
        image: PIL Image.
        
    Returns:
        Dictionary with image information.
    """
    return {
        "width": image.width,
        "height": image.height,
        "mode": image.mode,
        "format": image.format,
        "size_bytes": len(image.tobytes()) if hasattr(image, 'tobytes') else 0,
        "has_transparency": image.mode in ("RGBA", "LA", "P")
    }