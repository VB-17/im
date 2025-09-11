"""Tests for upscaler functionality."""

import pytest
import torch
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import io

from core.upscaler import FluxUpscaler
from core.exceptions import ModelLoadException, ProcessingException


class TestFluxUpscaler:
    """Test cases for FluxUpscaler class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.upscaler = FluxUpscaler(device="cpu")
    
    def create_test_image(self, width=100, height=100):
        """Create a test image."""
        return Image.new("RGB", (width, height), color="red")
    
    @patch('src.core.upscaler.FluxControlNetModel')
    @patch('src.core.upscaler.FluxControlNetPipeline')
    def test_load_models_success(self, mock_pipeline_class, mock_controlnet_class):
        """Test successful model loading."""
        # Mock the model classes
        mock_controlnet = Mock()
        mock_pipeline = Mock()
        mock_controlnet_class.from_pretrained.return_value = mock_controlnet
        mock_pipeline_class.from_pretrained.return_value = mock_pipeline
        
        # Load models
        self.upscaler.load_models()
        
        # Verify models were loaded
        assert self.upscaler._is_loaded is True
        assert self.upscaler.controlnet is not None
        assert self.upscaler.pipeline is not None
    
    @patch('src.core.upscaler.FluxControlNetModel')
    def test_load_models_failure(self, mock_controlnet_class):
        """Test model loading failure."""
        # Mock the model to raise an exception
        mock_controlnet_class.from_pretrained.side_effect = Exception("Model load failed")
        
        with pytest.raises(ModelLoadException):
            self.upscaler.load_models()
    
    def test_ensure_loaded(self):
        """Test ensure_loaded method."""
        with patch.object(self.upscaler, 'load_models') as mock_load:
            self.upscaler.ensure_loaded()
            mock_load.assert_called_once()
    
    def test_get_model_info(self):
        """Test getting model information."""
        info = self.upscaler.get_model_info()
        
        assert "controlnet_model_id" in info
        assert "base_model_id" in info
        assert "device" in info
        assert "is_loaded" in info
        assert info["is_loaded"] is False  # Not loaded yet
    
    @patch.object(FluxUpscaler, 'ensure_loaded')
    def test_upscale_image_success(self, mock_ensure_loaded):
        """Test successful image upscaling."""
        # Mock the pipeline
        mock_pipeline = Mock()
        mock_result = Mock()
        mock_result.images = [self.create_test_image(400, 400)]
        mock_pipeline.return_value = mock_result
        self.upscaler.pipeline = mock_pipeline
        self.upscaler._is_loaded = True
        
        # Test image
        test_image = self.create_test_image(100, 100)
        
        # Upscale
        result = self.upscaler.upscale_image(test_image, scale_factor=4)
        
        # Verify
        assert result.width == 400
        assert result.height == 400
        mock_ensure_loaded.assert_called_once()
        mock_pipeline.assert_called_once()
    
    def test_upscale_image_not_loaded(self):
        """Test upscaling when models are not loaded."""
        test_image = self.create_test_image(100, 100)
        
        with patch.object(self.upscaler, 'ensure_loaded', side_effect=ModelLoadException("Failed")):
            with pytest.raises(ProcessingException):
                self.upscaler.upscale_image(test_image)



