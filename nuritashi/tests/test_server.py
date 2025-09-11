"""
Tests for FastAPI server endpoints
"""

import pytest
from fastapi.testclient import TestClient
from api.server import app


class TestServer:
    """Test cases for FastAPI server"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "docs" in data
        assert "version" in data
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "nuritashi-api"
        assert data["version"] == "1.0.0"
    
    def test_adjust_aspect_ratio_success(self, client, solid_color_image):
        """Test successful aspect ratio adjustment"""
        files = {"file": ("test.png", solid_color_image, "image/png")}
        data = {"aspect_ratio": "16:9"}
        
        response = client.post("/adjust_aspect_ratio", files=files, data=data)
        assert response.status_code == 200
        
        result = response.json()
        assert result["success"] == True
        assert result["background_type"] in ["solid", "complex"]
        assert result["fill_direction"] in ["horizontal", "vertical"]
        assert "original_size" in result
        assert "canvas_size" in result
        assert "aspect_ratio" in result
        assert "processing_time_ms" in result
        assert "image_data" in result
    
    def test_adjust_aspect_ratio_invalid_aspect_ratio(self, client, sample_image):
        """Test aspect ratio adjustment with invalid aspect ratio"""
        files = {"file": ("test.png", sample_image, "image/png")}
        data = {"aspect_ratio": "invalid"}
        
        response = client.post("/adjust_aspect_ratio", files=files, data=data)
        assert response.status_code == 400
        
        error = response.json()
        assert "detail" in error
    
    def test_adjust_aspect_ratio_missing_file(self, client):
        """Test aspect ratio adjustment without file"""
        data = {"aspect_ratio": "16:9"}
        
        response = client.post("/adjust_aspect_ratio", data=data)
        assert response.status_code == 422  # Validation error
    
    def test_adjust_aspect_ratio_missing_aspect_ratio(self, client, sample_image):
        """Test aspect ratio adjustment without aspect ratio"""
        files = {"file": ("test.png", sample_image, "image/png")}
        
        response = client.post("/adjust_aspect_ratio", files=files)
        assert response.status_code == 422  # Validation error
    
    def test_adjust_aspect_ratio_with_parameters(self, client, complex_image):
        """Test aspect ratio adjustment with custom parameters"""
        files = {"file": ("test.png", complex_image, "image/png")}
        data = {
            "aspect_ratio": "4:3",
            "solid_std_threshold": 15.0,
            "border_px": 20
        }
        
        response = client.post("/adjust_aspect_ratio", files=files, data=data)
        assert response.status_code == 200
        
        result = response.json()
        assert result["success"] == True
        assert result["aspect_ratio"] == [4, 3]
    
    def test_adjust_aspect_ratio_different_formats(self, client, valid_aspect_ratios):
        """Test aspect ratio adjustment with different valid aspect ratios"""
        # Create a simple test image
        from PIL import Image
        import io
        
        img = Image.new('RGB', (100, 100), color='red')
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        for aspect_ratio in valid_aspect_ratios:
            files = {"file": ("test.png", img_bytes.getvalue(), "image/png")}
            data = {"aspect_ratio": aspect_ratio}
            
            response = client.post("/adjust_aspect_ratio", files=files, data=data)
            assert response.status_code == 200
            
            result = response.json()
            assert result["success"] == True
            assert result["aspect_ratio"] == [int(x) for x in aspect_ratio.split(':')]
