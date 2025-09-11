"""Tests for background processor functionality."""

import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import io

from core.background_processor import BackgroundProcessor
from core.upscaler import FluxUpscaler
from core.image_retrieval_client import ImageRetrievalClient
from core.gcs_service import GCSService


class TestBackgroundProcessor:
    """Test cases for BackgroundProcessor class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_upscaler = Mock(spec=FluxUpscaler)
        self.mock_client = Mock(spec=ImageRetrievalClient)
        self.mock_gcs = Mock(spec=GCSService)
        self.processor = BackgroundProcessor(
            upscaler=self.mock_upscaler,
            image_retrieval_client=self.mock_client,
            gcs_service=self.mock_gcs
        )
    
    def create_test_image_bytes(self, width=100, height=100):
        """Create test image bytes."""
        image = Image.new("RGB", (width, height), color="red")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()
    
    @pytest.mark.asyncio
    async def test_process_image_success(self):
        """Test successful image processing."""
        # Mock the upscaler
        upscaled_image = Image.new("RGB", (400, 400), color="red")
        self.mock_upscaler.upscale_image.return_value = upscaled_image
        
        # Mock the GCS service
        self.mock_gcs.upload_image.return_value = "gs://test-bucket/upconvert/test_key_123_processed.png"
        
        # Mock the client
        self.mock_client.update_processing_result.return_value = True
        
        # Test data
        image_bytes = self.create_test_image_bytes()
        key = "test_key_123"
        scale_factor = 4.0
        
        # Run the test
        result = await self.processor.process_image_async(
            image_bytes=image_bytes,
            key=key,
            scale_factor=scale_factor
        )
        
        # Verify
        assert result is True
        self.mock_upscaler.upscale_image.assert_called_once()
        self.mock_gcs.upload_image.assert_called_once()
        self.mock_client.update_processing_result.assert_called_once()
        
        # Check the call arguments
        call_args = self.mock_client.update_processing_result.call_args
        assert call_args[1]["key"] == key
        assert call_args[1]["status"] == "completed"
        assert call_args[1]["image_url"] == "gs://test-bucket/upconvert/test_key_123_processed.png"
        assert "metadata" in call_args[1]
        
        # Check metadata structure
        metadata = call_args[1]["metadata"]
        assert "original_size" in metadata
        assert "target_size" in metadata
        assert "processing_time_ms" in metadata
        assert isinstance(metadata["original_size"], list)
        assert isinstance(metadata["target_size"], list)
    
    @pytest.mark.asyncio
    async def test_process_image_loading_error(self):
        """Test image loading error handling."""
        # Mock the client
        self.mock_client.update_processing_result.return_value = True
        
        # Test data with invalid image bytes
        invalid_image_bytes = b"invalid image data"
        key = "test_key_123"
        scale_factor = 4.0
        
        # Run the test
        result = await self.processor.process_image_async(
            image_bytes=invalid_image_bytes,
            key=key,
            scale_factor=scale_factor
        )
        
        # Verify
        assert result is False
        self.mock_client.update_processing_result.assert_called_once()
        
        # Check error status
        call_args = self.mock_client.update_processing_result.call_args
        assert call_args[1]["key"] == key
        assert call_args[1]["status"] == "error"
    
    @pytest.mark.asyncio
    async def test_process_image_upscaling_error(self):
        """Test upscaling error handling."""
        # Mock the upscaler to raise an exception
        self.mock_upscaler.upscale_image.side_effect = Exception("Upscaling failed")
        
        # Mock the client
        self.mock_client.update_processing_result.return_value = True
        
        # Test data
        image_bytes = self.create_test_image_bytes()
        key = "test_key_123"
        scale_factor = 4.0
        
        # Run the test
        result = await self.processor.process_image_async(
            image_bytes=image_bytes,
            key=key,
            scale_factor=scale_factor
        )
        
        # Verify
        assert result is False
        self.mock_client.update_processing_result.assert_called_once()
        
        # Check error status
        call_args = self.mock_client.update_processing_result.call_args
        assert call_args[1]["key"] == key
        assert call_args[1]["status"] == "error"
    
    @pytest.mark.asyncio
    async def test_process_image_gcs_upload_error(self):
        """Test GCS upload error handling."""
        # Mock the upscaler
        upscaled_image = Image.new("RGB", (400, 400), color="red")
        self.mock_upscaler.upscale_image.return_value = upscaled_image
        
        # Mock the GCS service to fail
        self.mock_gcs.upload_image.return_value = None
        
        # Mock the client
        self.mock_client.update_processing_result.return_value = True
        
        # Test data
        image_bytes = self.create_test_image_bytes()
        key = "test_key_123"
        scale_factor = 4.0
        
        # Run the test
        result = await self.processor.process_image_async(
            image_bytes=image_bytes,
            key=key,
            scale_factor=scale_factor
        )
        
        # Verify
        assert result is False
        self.mock_upscaler.upscale_image.assert_called_once()
        self.mock_gcs.upload_image.assert_called_once()
        self.mock_client.update_processing_result.assert_called_once()
        
        # Check error status
        call_args = self.mock_client.update_processing_result.call_args
        assert call_args[1]["key"] == key
        assert call_args[1]["status"] == "error"
    
    @pytest.mark.asyncio
    async def test_process_image_client_error(self):
        """Test client update error handling."""
        # Mock the upscaler
        upscaled_image = Image.new("RGB", (400, 400), color="red")
        self.mock_upscaler.upscale_image.return_value = upscaled_image
        
        # Mock the GCS service
        self.mock_gcs.upload_image.return_value = "gs://test-bucket/upconvert/test_key_123_processed.png"
        
        # Mock the client to fail
        self.mock_client.update_processing_result.return_value = False
        
        # Test data
        image_bytes = self.create_test_image_bytes()
        key = "test_key_123"
        scale_factor = 4.0
        
        # Run the test
        result = await self.processor.process_image_async(
            image_bytes=image_bytes,
            key=key,
            scale_factor=scale_factor
        )
        
        # Verify
        assert result is False
        self.mock_upscaler.upscale_image.assert_called_once()
        self.mock_gcs.upload_image.assert_called_once()
        self.mock_client.update_processing_result.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_processing_error(self):
        """Test error handling method."""
        # Mock the client
        self.mock_client.update_processing_result.return_value = True
        
        # Test data
        key = "test_key_123"
        error_message = "Test error message"
        
        # Run the test
        await self.processor._handle_processing_error(key, error_message)
        
        # Verify
        self.mock_client.update_processing_result.assert_called_once()
        
        # Check the call arguments
        call_args = self.mock_client.update_processing_result.call_args
        assert call_args[1]["key"] == key
        assert call_args[1]["status"] == "error"
        assert "metadata" in call_args[1]
        assert call_args[1]["metadata"]["error"] == error_message
        assert "error_timestamp" in call_args[1]["metadata"]
