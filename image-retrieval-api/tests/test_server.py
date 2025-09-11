"""
Tests for FastAPI server endpoints
"""

import pytest
from fastapi.testclient import TestClient
from src.schemas.request import ProcessingStatus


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
        assert data["status"] in ["healthy", "degraded", "unhealthy"]
        assert data["service"] == "image-retrieval-api"
        assert data["version"] == "1.0.0"
    
    def test_take_result_success(self, client, retrieval_service, sample_key, sample_metadata):
        """Test successful result retrieval"""
        # Create a result first
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.COMPLETED,
            image_url="/storage/images/test.png",
            metadata=sample_metadata
        )
        
        # Retrieve the result
        response = client.post("/take-result", data={"key": sample_key})
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        assert data["image_url"] == "/storage/images/test.png"
        assert data["metadata"] == sample_metadata
        assert "created_at" in data
        assert "updated_at" in data
    
    def test_take_result_not_found(self, client):
        """Test result retrieval with non-existent key"""
        response = client.post("/take-result", data={"key": "nonexistent_key"})
        assert response.status_code == 404
        
        data = response.json()
        assert "error" in data
        assert "not found" in data["message"].lower()
    
    def test_take_result_missing_key(self, client):
        """Test result retrieval without key"""
        response = client.post("/take-result")
        assert response.status_code == 422  # Validation error
    
    def test_create_result_success(self, client, sample_key):
        """Test creating a processing result"""
        request_data = {
            "key": sample_key,
            "status": "processing"
        }
        
        response = client.post("/create-result", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Processing result created successfully"
        assert data["key"] == sample_key
    
    def test_update_result_success(self, client, retrieval_service, sample_key, sample_metadata):
        """Test updating a processing result"""
        # Create a result first
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.PROCESSING
        )
        
        # Update the result
        request_data = {
            "status": "completed",
            "image_url": "/storage/images/test.png",
            "metadata": sample_metadata
        }
        
        response = client.put(f"/update-result/{sample_key}", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Processing result updated successfully"
        assert data["key"] == sample_key
    
    def test_update_result_not_found(self, client):
        """Test updating a non-existent result"""
        request_data = {
            "status": "completed"
        }
        
        response = client.put("/update-result/nonexistent_key", json=request_data)
        assert response.status_code == 404
    
    def test_delete_result_success(self, client, retrieval_service, sample_key):
        """Test deleting a processing result"""
        # Create a result first
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.COMPLETED
        )
        
        # Delete the result
        response = client.delete(f"/delete-result/{sample_key}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Processing result deleted successfully"
        assert data["key"] == sample_key
    
    def test_delete_result_not_found(self, client):
        """Test deleting a non-existent result"""
        response = client.delete("/delete-result/nonexistent_key")
        assert response.status_code == 404
    
    def test_get_database_stats(self, client, retrieval_service, sample_key):
        """Test getting database statistics"""
        # Create some results
        retrieval_service.create_processing_result(
            key=f"{sample_key}_1",
            status=ProcessingStatus.PROCESSING
        )
        retrieval_service.create_processing_result(
            key=f"{sample_key}_2",
            status=ProcessingStatus.COMPLETED
        )
        
        response = client.get("/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_records" in data
        assert "processing" in data
        assert "completed" in data
        assert "error" in data
        assert data["total_records"] >= 2
    
    def test_cleanup_expired_records(self, client):
        """Test cleanup of expired records"""
        response = client.post("/cleanup", params={"retention_hours": 24})
        assert response.status_code == 200
        
        data = response.json()
        assert "deleted_count" in data
        assert "retention_hours" in data
        assert "message" in data
        assert data["retention_hours"] == 24
    
    # Storage endpoints may not be implemented
    # def test_get_storage_info(self, client):
    #     """Test getting storage information"""
    #     pass
    
    # Storage methods are not implemented in RetrievalService
    # def test_download_image_success(self, client, retrieval_service, sample_key, sample_image_data):
    #     """Test downloading an image"""
    #     pass
    
    def test_download_image_not_found(self, client):
        """Test downloading image with non-existent key"""
        response = client.get("/download/nonexistent_key")
        assert response.status_code == 404
    
    def test_download_image_not_ready(self, client, retrieval_service, sample_key):
        """Test downloading image that's not ready"""
        # Create a result that's still processing
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.PROCESSING
        )
        
        response = client.get(f"/download/{sample_key}")
        assert response.status_code == 400
        assert "not ready" in response.json()["detail"].lower()
