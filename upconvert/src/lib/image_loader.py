import io
from typing import Optional
from PIL import Image

from core.exceptions import (
    InvalidImageException,
    UnsupportedFormatException,
    FileSizeExceededException
)


class ImageLoader:
    """Handles image loading, validation, and preprocessing."""

    SUPPORTED_FORMATS = {'PNG', 'JPEG', 'JPG'}

    DEFAULT_MAX_SIZE = 100 * 1024 * 1024

    MIN_DIMENSIONS = (32, 32)
    MAX_DIMENSIONS = (8192, 8192)

    def __init__(self, max_file_size: Optional[int] = None):
        """Initialize the image loader.

        Args:
            max_file_size: Maximum file size in bytes. Defaults to 100MB.
        """
        self.max_file_size = max_file_size or self.DEFAULT_MAX_SIZE

    @classmethod
    def load_from_bytes(cls, image_bytes: bytes) -> Image.Image:
        """
        Load an image from bytes.

        Args:
            image_bytes: Raw image data as bytes

        Returns:
            PIL Image object

        Raises:
            FileSizeExceededException: If file is too large
            UnsupportedFormatException: If image format is not supported
            InvalidImageException: If image is corrupted or invalid
        """
        # Check file size
        if len(image_bytes) > cls.DEFAULT_MAX_SIZE:
            raise FileSizeExceededException(
                f"File size too large. Maximum allowed: {cls.DEFAULT_MAX_SIZE} bytes"
            )

        try:
            # Load image
            image = Image.open(io.BytesIO(image_bytes))

            # Validate format
            if image.format not in cls.SUPPORTED_FORMATS:
                raise UnsupportedFormatException(
                    f"Unsupported image format: {image.format}. "
                    f"Supported formats: {', '.join(cls.SUPPORTED_FORMATS)}"
                )

            # Convert to RGB if necessary
            if image.mode not in ('RGB', 'RGBA'):
                image = image.convert('RGB')

            # Validate dimensions
            width, height = image.size
            if width < cls.MIN_DIMENSIONS[0] or height < cls.MIN_DIMENSIONS[1]:
                raise InvalidImageException(
                    f"Image too small. Minimum dimensions: {cls.MIN_DIMENSIONS}"
                )

            if width > cls.MAX_DIMENSIONS[0] or height > cls.MAX_DIMENSIONS[1]:
                raise InvalidImageException(
                    f"Image too large. Maximum dimensions: {cls.MAX_DIMENSIONS}"
                )

            return image

        except (UnsupportedFormatException, FileSizeExceededException, InvalidImageException):
            # Re-raise known exceptions
            raise
        except Exception as e:
            raise InvalidImageException(f"Failed to load image: {str(e)}") from e

    def get_image_info(self, image: Image.Image) -> dict:
        """Get basic information about an image.

        Args:
            image: PIL Image object.

        Returns:
            Dictionary containing image information.
        """
        return {
            'width': image.width,
            'height': image.height,
            'mode': image.mode,
            'format': image.format
        }

    def resize_for_upscaling(self, image: Image.Image, scale_factor: int) -> Image.Image:
        """Resize image to prepare for upscaling.

        Args:
            image: PIL Image object.
            scale_factor: The scale factor for upscaling.

        Returns:
            Resized PIL Image object.
        """
        new_width = image.width * scale_factor
        new_height = image.height * scale_factor

        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)
