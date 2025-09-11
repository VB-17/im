"""
Tests for AspectRatioProcessor
"""

import pytest
import numpy as np
from PIL import Image
from src.core.aspect_ratio_processor import AspectRatioProcessor
from src.core.exceptions import BackgroundProcessingError


class TestAspectRatioProcessor:
    """Test cases for AspectRatioProcessor"""
    
    def test_init(self):
        """Test processor initialization"""
        processor = AspectRatioProcessor()
        assert processor.solid_std_threshold == 12.0
        assert processor.border_px == 12
        
        processor = AspectRatioProcessor(solid_std_threshold=15.0, border_px=20)
        assert processor.solid_std_threshold == 15.0
        assert processor.border_px == 20
    
    def test_calc_canvas_size_from_original(self):
        """Test canvas size calculation"""
        processor = AspectRatioProcessor()
        
        # Create test image (800x600)
        img = Image.new('RGB', (800, 600), color='red')
        
        # Test horizontal extension (16:9 aspect ratio)
        canvas_size = processor.calc_canvas_size_from_original(img, (16, 9))
        expected_width = 800  # Width fixed
        expected_height = int(round(800 * 9 / 16))  # Height calculated
        assert canvas_size == (expected_width, expected_height)
        
        # Test vertical extension (4:3 aspect ratio)
        canvas_size = processor.calc_canvas_size_from_original(img, (4, 3))
        expected_height = 600  # Height fixed
        expected_width = int(round(600 * 4 / 3))  # Width calculated
        assert canvas_size == (expected_width, expected_height)
    
    def test_sample_border_stats(self):
        """Test border statistics sampling"""
        processor = AspectRatioProcessor()
        
        # Create solid color image
        img = Image.new('RGB', (100, 100), color=(255, 0, 0))
        std, mean = processor.sample_border_stats(img)
        
        # Should have low standard deviation for solid color
        assert std < 1.0
        assert mean == (255, 0, 0)
        
        # Create complex image
        img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        img = Image.fromarray(img_array)
        std, mean = processor.sample_border_stats(img)
        
        # Should have higher standard deviation for complex image
        assert std > 10.0
    
    def test_classify_background_type(self):
        """Test background type classification"""
        processor = AspectRatioProcessor(solid_std_threshold=5.0)
        
        # Solid color image
        img = Image.new('RGB', (100, 100), color=(128, 128, 128))
        bg_type = processor.classify_background_type(img)
        assert bg_type == "solid"
        
        # Complex image
        img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        img = Image.fromarray(img_array)
        bg_type = processor.classify_background_type(img)
        assert bg_type == "complex"
    
    def test_fill_solid_background(self):
        """Test solid background filling"""
        processor = AspectRatioProcessor()
        
        # Create small image
        img = Image.new('RGB', (50, 50), color=(255, 0, 0))
        canvas_size = (100, 100)
        fill_color = (0, 255, 0)
        
        result = processor.fill_solid_background(img, canvas_size, fill_color)
        
        assert result.size == canvas_size
        # Check that the original image is centered
        # (This is a basic check - more detailed pixel checking could be added)
        assert result.mode == 'RGB'
    
    def test_fill_complex_background(self):
        """Test complex background filling"""
        processor = AspectRatioProcessor()
        
        # Create test image
        img = Image.new('RGB', (50, 50), color=(255, 0, 0))
        canvas_size = (100, 100)
        
        result = processor.fill_complex_background(img, canvas_size)
        
        assert result.size == canvas_size
        assert result.mode == 'RGB'
    
    def test_process_image_solid_background(self):
        """Test complete processing with solid background"""
        processor = AspectRatioProcessor(solid_std_threshold=5.0)
        
        # Create solid color image
        img = Image.new('RGB', (100, 100), color=(128, 128, 128))
        target_aspect = (16, 9)
        
        result = processor.process_image(img, target_aspect)
        
        assert result["background_type"] == "solid"
        assert result["aspect_ratio"] == target_aspect
        assert "processed_image" in result
        assert "original_size" in result
        assert "canvas_size" in result
        assert "fill_direction" in result
    
    def test_process_image_complex_background(self):
        """Test complete processing with complex background"""
        processor = AspectRatioProcessor(solid_std_threshold=5.0)
        
        # Create complex image
        img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        img = Image.fromarray(img_array)
        target_aspect = (4, 3)
        
        result = processor.process_image(img, target_aspect)
        
        assert result["background_type"] == "complex"
        assert result["aspect_ratio"] == target_aspect
        assert "processed_image" in result
        assert "original_size" in result
        assert "canvas_size" in result
        assert "fill_direction" in result
