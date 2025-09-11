"""
Tests for RetrievalService
"""

import pytest
from datetime import datetime
from src.core.retrieval_service import RetrievalService
from src.schemas.request import ProcessingStatus


class TestRetrievalService:
    """Test cases for RetrievalService"""
    
    def test_create_processing_result(self, retrieval_service, sample_key):
        """Test creating a processing result"""
        result = retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.PROCESSING
        )
        
        assert result.key == sample_key
        assert result.status == ProcessingStatus.PROCESSING.value
        assert result.image_url is None
        assert result.meta_data is None
    
    def test_get_processing_result(self, retrieval_service, sample_key):
        """Test getting a processing result"""
        # Create a result first
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.PROCESSING
        )
        
        # Get the result
        result = retrieval_service.get_processing_result(sample_key)
        
        assert result is not None
        assert result.key == sample_key
        assert result.status == ProcessingStatus.PROCESSING.value
    
    def test_get_nonexistent_result(self, retrieval_service):
        """Test getting a non-existent result"""
        result = retrieval_service.get_processing_result("nonexistent_key")
        assert result is None
    
    def test_update_processing_result(self, retrieval_service, sample_key, sample_metadata):
        """Test updating a processing result"""
        # Create a result first
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.PROCESSING
        )
        
        # Update the result
        result = retrieval_service.update_processing_result(
            key=sample_key,
            status=ProcessingStatus.COMPLETED,
            image_url="/storage/images/test.png",
            metadata=sample_metadata
        )
        
        assert result.status == ProcessingStatus.COMPLETED.value
        assert result.image_url == "/storage/images/test.png"
        assert result.meta_data == sample_metadata
    
    def test_update_nonexistent_result(self, retrieval_service):
        """Test updating a non-existent result"""
        with pytest.raises(ValueError, match="Processing result with key 'nonexistent_key' not found"):
            retrieval_service.update_processing_result(
                key="nonexistent_key",
                status=ProcessingStatus.COMPLETED
            )
    
    # Storage methods are not implemented in RetrievalService
    # def test_store_and_retrieve_image(self, retrieval_service, sample_key, sample_image_data):
    #     """Test storing and retrieving an image"""
    #     pass
    
    def test_delete_processing_result(self, retrieval_service, sample_key):
        """Test deleting a processing result"""
        # Create a result first
        retrieval_service.create_processing_result(
            key=sample_key,
            status=ProcessingStatus.COMPLETED
        )
        
        # Delete the result
        success = retrieval_service.delete_processing_result(sample_key)
        
        assert success is True
        
        # Verify it's deleted
        result = retrieval_service.get_processing_result(sample_key)
        assert result is None
    
    def test_delete_nonexistent_result(self, retrieval_service):
        """Test deleting a non-existent result"""
        success = retrieval_service.delete_processing_result("nonexistent_key")
        assert success is False
    
    def test_get_database_stats(self, retrieval_service, sample_key):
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
        
        stats = retrieval_service.get_database_stats()
        
        assert 'total_records' in stats
        assert stats['total_records'] >= 2
    
    def test_health_check(self, retrieval_service):
        """Test health check"""
        health_status = retrieval_service.health_check()
        
        assert 'database' in health_status
        assert health_status['database'] == 'healthy'
    
    # Storage methods are not implemented in RetrievalService
    # def test_get_storage_info(self, retrieval_service):
    #     """Test getting storage information"""
    #     pass
