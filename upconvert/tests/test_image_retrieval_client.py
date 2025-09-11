"""Tests for image retrieval client functionality."""

import pytest
from unittest.mock import Mock, patch
import requests

from core.image_retrieval_client import ImageRetrievalClient


class TestImageRetrievalClient:
    """Test cases for ImageRetrievalClient class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.client = ImageRetrievalClient(
            base_url="http://test-api.com",
            api_key="test-key"
        )
    
    @patch('src.core.image_retrieval_client.requests.Session.post')
    def test_create_processing_result_success(self, mock_post):
        """Test successful processing result creation."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response
        
        # Test data
        key = "test_key_123"
        metadata = {"scale_factor": 2.0}
        
        # Run the test
        result = self.client.create_processing_result(key, metadata)
        
        # Verify
        assert result is True
        mock_post.assert_called_once()
        
        # Check the call arguments
        call_args = mock_post.call_args
        assert call_args[1]["json"]["key"] == key
        assert call_args[1]["json"]["status"] == "processing"
        assert call_args[1]["json"]["metadata"] == metadata
    
    @patch('src.core.image_retrieval_client.requests.Session.post')
    def test_create_processing_result_failure(self, mock_post):
        """Test processing result creation failure."""
        # Mock failed response
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response
        
        # Test data
        key = "test_key_123"
        metadata = {"scale_factor": 2.0}
        
        # Run the test
        result = self.client.create_processing_result(key, metadata)
        
        # Verify
        assert result is False
        mock_post.assert_called_once()
    
    @patch('src.core.image_retrieval_client.requests.Session.put')
    def test_update_processing_result_success(self, mock_put):
        """Test successful processing result update."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_put.return_value = mock_response
        
        # Test data
        key = "test_key_123"
        status = "completed"
        image_url = "http://example.com/image.png"
        metadata = {"processing_time": 15.5}
        
        # Run the test
        result = self.client.update_processing_result(key, status, image_url, metadata)
        
        # Verify
        assert result is True
        mock_put.assert_called_once()
        
        # Check the call arguments
        call_args = mock_put.call_args
        assert call_args[1]["json"]["status"] == status
        assert call_args[1]["json"]["image_url"] == image_url
        assert call_args[1]["json"]["metadata"] == metadata
    
    @patch('src.core.image_retrieval_client.requests.Session.post')
    def test_get_processing_result_success(self, mock_post):
        """Test successful processing result retrieval."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "key": "test_key_123",
            "status": "completed",
            "image_url": "http://example.com/image.png"
        }
        mock_post.return_value = mock_response
        
        # Test data
        key = "test_key_123"
        
        # Run the test
        result = self.client.get_processing_result(key)
        
        # Verify
        assert result is not None
        assert result["key"] == key
        assert result["status"] == "completed"
        mock_post.assert_called_once()
    
    @patch('src.core.image_retrieval_client.requests.Session.post')
    def test_get_processing_result_not_found(self, mock_post):
        """Test processing result not found."""
        # Mock not found response
        mock_response = Mock()
        mock_response.status_code = 404
        mock_post.return_value = mock_response
        
        # Test data
        key = "test_key_123"
        
        # Run the test
        result = self.client.get_processing_result(key)
        
        # Verify
        assert result is None
        mock_post.assert_called_once()
    
    @patch('src.core.image_retrieval_client.requests.Session.get')
    def test_health_check_success(self, mock_get):
        """Test successful health check."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        # Run the test
        result = self.client.health_check()
        
        # Verify
        assert result is True
        mock_get.assert_called_once()
    
    @patch('src.core.image_retrieval_client.requests.Session.get')
    def test_health_check_failure(self, mock_get):
        """Test health check failure."""
        # Mock failed response
        mock_response = Mock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        
        # Run the test
        result = self.client.health_check()
        
        # Verify
        assert result is False
        mock_get.assert_called_once()
    
    def test_initialization_with_api_key(self):
        """Test client initialization with API key."""
        client = ImageRetrievalClient(
            base_url="http://test-api.com",
            api_key="test-key"
        )
        
        assert client.base_url == "http://test-api.com"
        assert client.api_key == "test-key"
        assert "X-API-Key" in client.session.headers
        assert client.session.headers["X-API-Key"] == "test-key"
    
    def test_initialization_without_api_key(self):
        """Test client initialization without API key."""
        client = ImageRetrievalClient(
            base_url="http://test-api.com",
            api_key=None
        )
        
        assert client.base_url == "http://test-api.com"
        assert client.api_key is None
        assert "X-API-Key" not in client.session.headers
