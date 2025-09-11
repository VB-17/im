"""Tests for image loader functionality."""

import pytest
import io
from PIL import Image
import numpy as np

from core.image_loader import ImageLoader
from core.exceptions import (
    InvalidImageException,
    UnsupportedFormatException,
    FileSizeExceededException
)


class TestImageLoader:
    """Test cases for ImageLoader class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.loader = ImageLoader(max_file_size=1024 * 1024)  # 1MB for testing
    
    def create_test_image(self, width=100, height=100, format="PNG"):
        """Create a test image in memory."""
        image = Image.new("RGB", (width, height), color="red")
        buffer = io.BytesIO()
        image.save(buffer, format=format)
        return buffer.getvalue()
    
    def test_load_valid_image(self):
        """Test loading a valid image."""
        image_data = self.create_test_image()
        image = self.loader.load_image(image_data)
        
        assert image.width == 100
        assert image.height == 100
        assert image.mode == "RGB"
    
    def test_validate_file_size_valid(self):
        """Test file size validation with valid size."""
        image_data = self.create_test_image()
        # Should not raise an exception
        self.loader.validate_file_size(image_data)
    
    def test_validate_file_size_exceeded(self):
        """Test file size validation with exceeded size."""
        # Create a large image that exceeds the limit
        large_image = Image.new("RGB", (1000, 1000), color="red")
        buffer = io.BytesIO()
        large_image.save(buffer, format="PNG")
        large_data = buffer.getvalue()
        
        with pytest.raises(FileSizeExceededException):
            self.loader.validate_file_size(large_data)
    
    def test_validate_image_format_valid(self):
        """Test image format validation with valid format."""
        image_data = self.create_test_image()
        # Should not raise an exception
        self.loader.validate_image_format(image_data)
    
    def test_validate_image_format_invalid(self):
        """Test image format validation with invalid format."""
        # Create invalid image data
        invalid_data = b"not an image"
        
        with pytest.raises(UnsupportedFormatException):
            self.loader.validate_image_format(invalid_data)
    
    def test_get_image_info(self):
        """Test getting image information."""
        image_data = self.create_test_image(width=200, height=150)
        image = self.loader.load_image(image_data)
        info = self.loader.get_image_info(image)
        
        assert info["width"] == 200
        assert info["height"] == 150
        assert info["mode"] == "RGB"
    
    def test_resize_for_upscaling(self):
        """Test resizing image for upscaling."""
        image_data = self.create_test_image(width=50, height=50)
        image = self.loader.load_image(image_data)
        
        resized = self.loader.resize_for_upscaling(image, scale_factor=2)
        
        assert resized.width == 100
        assert resized.height == 100
    
    def test_load_corrupted_image(self):
        """Test loading a corrupted image."""
        corrupted_data = b"corrupted image data"
        
        with pytest.raises(InvalidImageException):
            self.loader.load_image(corrupted_data)
