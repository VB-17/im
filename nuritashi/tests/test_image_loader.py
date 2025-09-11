"""
Tests for ImageLoader
"""

import pytest
import io
from PIL import Image
import numpy as np
from nuritashi.src.lib.image_loader import ImageLoader
from src.core.exceptions import InvalidImageFormatError, ImageTooLargeError


class TestImageLoader:
    """Test cases for ImageLoader"""
    
    def test_load_from_bytes_valid_image(self):
        """Test loading valid image from bytes"""
        # Create test image
        img = Image.new('RGB', (100, 100), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        loaded_img = ImageLoader.load_from_bytes(img_bytes.getvalue())
        
        assert loaded_img.size == (100, 100)
        assert loaded_img.mode == 'RGB'
        assert loaded_img.format == 'PNG'
    
    def test_load_from_bytes_unsupported_format(self):
        """Test loading unsupported image format"""
        # Create a fake image with unsupported format
        fake_bytes = b"fake_image_data"
        
        with pytest.raises(IOError):
            ImageLoader.load_from_bytes(fake_bytes)
    
    def test_load_from_bytes_too_large(self):
        """Test loading image that's too large"""
        # Create large image data (simulate)
        large_bytes = b"x" * (ImageLoader.MAX_FILE_SIZE + 1)
        
        with pytest.raises(ValueError, match="File size too large"):
            ImageLoader.load_from_bytes(large_bytes)
    
    def test_load_from_bytes_too_small(self):
        """Test loading image that's too small"""
        # Create very small image
        img = Image.new('RGB', (5, 5), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        with pytest.raises(ValueError, match="Image too small"):
            ImageLoader.load_from_bytes(img_bytes.getvalue())
    
    def test_validate_aspect_ratio_string(self):
        """Test aspect ratio validation with string input"""
        # Valid formats
        assert ImageLoader.validate_aspect_ratio("16:9") == (16, 9)
        assert ImageLoader.validate_aspect_ratio("4:3") == (4, 3)
        assert ImageLoader.validate_aspect_ratio("1:1") == (1, 1)
        
        # Invalid formats
        with pytest.raises(ValueError, match="Aspect ratio must be in format"):
            ImageLoader.validate_aspect_ratio("16")
        
        with pytest.raises(ValueError, match="Aspect ratio must be in format"):
            ImageLoader.validate_aspect_ratio("16:9:3")
        
        with pytest.raises(ValueError, match="must contain only integers"):
            ImageLoader.validate_aspect_ratio("abc:def")
        
        with pytest.raises(ValueError, match="must be positive integers"):
            ImageLoader.validate_aspect_ratio("0:9")
        
        with pytest.raises(ValueError, match="must be positive integers"):
            ImageLoader.validate_aspect_ratio("16:0")
    
    def test_validate_aspect_ratio_tuple(self):
        """Test aspect ratio validation with tuple input"""
        # Valid formats
        assert ImageLoader.validate_aspect_ratio((16, 9)) == (16, 9)
        assert ImageLoader.validate_aspect_ratio([4, 3]) == (4, 3)
        
        # Invalid formats
        with pytest.raises(ValueError, match="must contain exactly 2 values"):
            ImageLoader.validate_aspect_ratio((16, 9, 3))
        
        with pytest.raises(ValueError, match="must be integers"):
            ImageLoader.validate_aspect_ratio((16.5, 9))
        
        with pytest.raises(ValueError, match="must be positive integers"):
            ImageLoader.validate_aspect_ratio((0, 9))
    
    def test_validate_aspect_ratio_invalid_type(self):
        """Test aspect ratio validation with invalid type"""
        with pytest.raises(ValueError, match="must be a string"):
            ImageLoader.validate_aspect_ratio(16.9)
    
    def test_get_image_info(self):
        """Test getting image information"""
        img = Image.new('RGB', (200, 150), color='blue')
        info = ImageLoader.get_image_info(img)
        
        assert info["size"] == (200, 150)
        assert info["mode"] == "RGB"
        assert info["format"] == None  # No format for new images
        assert info["aspect_ratio"] == 200 / 150
        assert info["width"] == 200
        assert info["height"] == 150
