"""Tests for GCS service functionality."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import io

from core.gcs_service import GCSService


class TestGCSService:
    """Test cases for GCSService class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_bucket = Mock()
        self.mock_client = Mock()
        self.mock_client.bucket.return_value = self.mock_bucket
        
        with patch('core.gcs_service.storage.Client', return_value=self.mock_client):
            self.gcs_service = GCSService(
                bucket_name="test-bucket",
                project_id="test-project"
            )
    
    def create_test_image(self, width=100, height=100):
        """Create a test image."""
        return Image.new("RGB", (width, height), color="red")
    
    def test_initialization_success(self):
        """Test successful GCS service initialization."""
        with patch('core.gcs_service.storage.Client') as mock_client_class:
            mock_client = Mock()
            mock_bucket = Mock()
            mock_client.bucket.return_value = mock_bucket
            mock_client_class.return_value = mock_client
            
            service = GCSService(
                bucket_name="test-bucket",
                project_id="test-project"
            )
            
            assert service.bucket_name == "test-bucket"
            assert service.project_id == "test-project"
            assert service.bucket == mock_bucket
    
    def test_initialization_without_bucket_name(self):
        """Test initialization failure without bucket name."""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(ValueError, match="GCS_BUCKET_NAME environment variable is required"):
                GCSService()
    
    @patch('core.gcs_service.storage.Client')
    def test_upload_image_success(self, mock_client_class):
        """Test successful image upload."""
        # Mock GCS client and bucket
        mock_client = Mock()
        mock_bucket = Mock()
        mock_blob = Mock()
        mock_client.bucket.return_value = mock_bucket
        mock_bucket.blob.return_value = mock_blob
        mock_client_class.return_value = mock_client
        
        service = GCSService(bucket_name="test-bucket")
        
        # Test data
        image = self.create_test_image()
        key = "test_key_123"
        
        # Run the test
        result = service.upload_image(image, key, "PNG")
        
        # Verify
        assert result == "gs://test-bucket/upconvert/test_key_123_processed.png"
        mock_bucket.blob.assert_called_once_with("upconvert/test_key_123_processed.png")
        mock_blob.upload_from_file.assert_called_once()
    
    @patch('core.gcs_service.storage.Client')
    def test_upload_image_failure(self, mock_client_class):
        """Test image upload failure."""
        # Mock GCS client to raise exception
        mock_client = Mock()
        mock_bucket = Mock()
        mock_bucket.blob.side_effect = Exception("Upload failed")
        mock_client.bucket.return_value = mock_bucket
        mock_client_class.return_value = mock_client
        
        service = GCSService(bucket_name="test-bucket")
        
        # Test data
        image = self.create_test_image()
        key = "test_key_123"
        
        # Run the test
        result = service.upload_image(image, key, "PNG")
        
        # Verify
        assert result is None
    
    def test_delete_image_success(self):
        """Test successful image deletion."""
        # Mock blob deletion
        mock_blob = Mock()
        self.mock_bucket.blob.return_value = mock_blob
        
        # Test data
        gcs_url = "gs://test-bucket/upconvert/test_key_123_processed.png"
        
        # Run the test
        result = self.gcs_service.delete_image(gcs_url)
        
        # Verify
        assert result is True
        self.mock_bucket.blob.assert_called_once_with("upconvert/test_key_123_processed.png")
        mock_blob.delete.assert_called_once()
    
    def test_delete_image_invalid_url(self):
        """Test image deletion with invalid URL."""
        # Test data
        invalid_url = "gs://other-bucket/path/image.png"
        
        # Run the test
        result = self.gcs_service.delete_image(invalid_url)
        
        # Verify
        assert result is False
    
    def test_get_public_url_success(self):
        """Test successful public URL generation."""
        # Test data
        gcs_url = "gs://test-bucket/upconvert/test_key_123_processed.png"
        
        # Run the test
        result = self.gcs_service.get_public_url(gcs_url)
        
        # Verify
        expected_url = "https://storage.googleapis.com/test-bucket/upconvert/test_key_123_processed.png"
        assert result == expected_url
    
    def test_get_public_url_invalid_url(self):
        """Test public URL generation with invalid URL."""
        # Test data
        invalid_url = "gs://other-bucket/path/image.png"
        
        # Run the test
        result = self.gcs_service.get_public_url(invalid_url)
        
        # Verify
        assert result is None
    
    def test_health_check_success(self):
        """Test successful health check."""
        # Mock bucket list operation
        self.mock_bucket.list_blobs.return_value = []
        
        # Run the test
        result = self.gcs_service.health_check()
        
        # Verify
        assert result is True
        self.mock_bucket.list_blobs.assert_called_once_with(max_results=1)
    
    def test_health_check_failure(self):
        """Test health check failure."""
        # Mock bucket list operation to raise exception
        self.mock_bucket.list_blobs.side_effect = Exception("Health check failed")
        
        # Run the test
        result = self.gcs_service.health_check()
        
        # Verify
        assert result is False
