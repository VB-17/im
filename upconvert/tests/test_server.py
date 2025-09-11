"""Tests for FastAPI server endpoints."""

import pytest
import io
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, MagicMock
from PIL import Image

from api.server import app


class TestServer:
    """Test cases for FastAPI server."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.client = TestClient(app)
    
    def create_test_image(self, width=100, height=100):
        """Create a test image file."""
        image = Image.new("RGB", (width, height), color="red")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        return ("test.png", buffer, "image/png")
    
    def test_root_endpoint(self):
        """Test root endpoint."""
        response = self.client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "models_loaded" in data
        assert "device" in data
    
    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = self.client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_models_endpoint(self):
        """Test models info endpoint."""
        response = self.client.get("/models")
        assert response.status_code == 200
        
        data = response.json()
        assert "available_models" in data
        assert "current_model" in data
        assert "device" in data
        assert "cuda_available" in data
    
    @patch('src.api.server.image_loader')
    def test_upconvert_endpoint_success(self, mock_loader):
        """Test successful upconvert endpoint."""
        # Mock the image loader
        mock_image = Image.new("RGB", (100, 100), color="red")
        mock_loader.load_image.return_value = mock_image
        
        # Create test image
        filename, file_data, content_type = self.create_test_image()
        
        # Make request
        response = self.client.post(
            "/upconvert",
            files={"file": (filename, file_data, content_type)},
            data={"scale": 4.0}
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert "upconvert_image_key" in data
        assert isinstance(data["upconvert_image_key"], str)
        assert len(data["upconvert_image_key"]) > 0
        # Check key format: YYYYMMDDTHHMMSSZ_<hash>
        key = data["upconvert_image_key"]
        assert "_" in key
        parts = key.split("_", 1)
        assert len(parts) == 2
        assert parts[0].endswith("Z")
        assert len(parts[1]) == 8
    
    def test_upconvert_endpoint_invalid_scale(self):
        """Test upconvert endpoint with invalid scale."""
        filename, file_data, content_type = self.create_test_image()
        
        response = self.client.post(
            "/upconvert",
            files={"file": (filename, file_data, content_type)},
            data={"scale": 0.5}  # Invalid scale (less than 1)
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_upconvert_endpoint_zero_scale(self):
        """Test upconvert endpoint with zero scale."""
        filename, file_data, content_type = self.create_test_image()
        
        response = self.client.post(
            "/upconvert",
            files={"file": (filename, file_data, content_type)},
            data={"scale": 0.0}  # Invalid scale (zero)
        )
        
        assert response.status_code == 422  # Validation error for zero scale
    
    def test_upconvert_endpoint_no_file(self):
        """Test upconvert endpoint without file."""
        response = self.client.post(
            "/upconvert",
            data={"scale": 4.0}
        )
        
        assert response.status_code == 422  # Missing required field
    
    def test_upconvert_endpoint_no_scale(self):
        """Test upconvert endpoint without scale."""
        filename, file_data, content_type = self.create_test_image()
        
        response = self.client.post(
            "/upconvert",
            files={"file": (filename, file_data, content_type)}
        )
        
        assert response.status_code == 422  # Missing required field
    
    @patch('src.api.server.image_loader')
    def test_upconvert_endpoint_model_not_available(self, mock_loader):
        """Test upconvert endpoint when model is not available."""
        # Mock the image loader to raise an exception
        mock_loader.load_image.side_effect = Exception("Model not available")
        
        filename, file_data, content_type = self.create_test_image()
        
        response = self.client.post(
            "/upconvert",
            files={"file": (filename, file_data, content_type)},
            data={"scale": 4.0}
        )
        
        assert response.status_code == 500
    
    
    @patch('src.api.server.API_KEY', 'test-key')
    def test_api_key_authentication_valid(self):
        """Test API key authentication with valid key."""
        response = self.client.get("/", headers={"X-API-Key": "test-key"})
        assert response.status_code == 200
    
    @patch('src.api.server.API_KEY', 'test-key')
    def test_api_key_authentication_invalid(self):
        """Test API key authentication with invalid key."""
        response = self.client.get("/", headers={"X-API-Key": "wrong-key"})
        assert response.status_code == 401
    
    @patch('src.api.server.API_KEY', None)
    def test_api_key_authentication_disabled(self):
        """Test API key authentication when disabled."""
        response = self.client.get("/")
        assert response.status_code == 200
