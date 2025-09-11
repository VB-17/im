"""
Pydantic schemas for Image Retrieval API requests and responses
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, Union, List
from enum import Enum
from datetime import datetime


class ProcessingStatus(str, Enum):
    """Processing status enumeration"""
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class ImageRetrievalRequest(BaseModel):
    """Request model for image retrieval"""
    
    key: str = Field(
        ..., 
        description="Key corresponding to each process",
        example="20250825T123045Z_ab12cd34"
    )
    
    @validator('key')
    def validate_key(cls, v):
        """Validate key format"""
        if not v or len(v.strip()) == 0:
            raise ValueError("Key cannot be empty")
        if len(v) > 64:
            raise ValueError("Key cannot exceed 64 characters")
        return v.strip()


class ImageRetrievalResponse(BaseModel):
    """Response model for image retrieval"""
    
    status: ProcessingStatus = Field(
        description="Processing status: processing / completed / error"
    )
    image_url: Optional[str] = Field(
        description="URL of the processed image result (for small point detection, thin line detection, upconversion, nuritashi). If multiple images are processed by one API, they are saved in JSON structure. (Note: For color count, no image URL is stored.)"
    )

    metadata: Optional[Dict[str, Any]] = Field(
        description="Metadata corresponding to each process"
    )
    created_at: Optional[datetime] = Field(
        description="Timestamp when the record was created"
    )
    updated_at: Optional[datetime] = Field(
        description="Timestamp when the record was last updated"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "status": "completed",
                "image_url": "https://storage.googleapis.com/my-bucket-name/path/to/object.txt",
                "metadata": {
                    "num_colors": 4,
                    "centers": [
                        [53.24, 80.09, 67.20],
                        [87.73, -86.18, 83.18]
                    ]
                },
                "created_at": "2025-01-25T12:30:45Z",
                "updated_at": "2025-01-25T12:31:15Z"
            }
        }


class ProcessingResultCreateRequest(BaseModel):
    """Request model for creating a processing result"""
    
    key: str = Field(
        ..., 
        description="Unique key for the processing job",
        example="20250825T123045Z_ab12cd34"
    )
    status: ProcessingStatus = Field(
        default=ProcessingStatus.PROCESSING,
        description="Initial processing status"
    )
    image_url: Optional[str] = Field(
        description="URL of processed image(s)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        description="Metadata dictionary"
    )


class ProcessingResultUpdateRequest(BaseModel):
    """Request model for updating a processing result"""
    
    status: Optional[ProcessingStatus] = Field(
        description="New processing status"
    )
    image_url: Optional[str] = Field(
        description="New image URL"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        description="New metadata"
    )


class HealthResponse(BaseModel):
    """Health check response model"""
    
    status: str = Field(description="Service status")
    service: str = Field(description="Service name")
    version: Optional[str] = Field(description="API version")
    database_status: Optional[str] = Field(description="Database connection status")
    storage_status: Optional[str] = Field(description="Storage service status")
    
    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "service": "image-retrieval-api",
                "version": "1.0.0",
                "database_status": "connected",
                "storage_status": "available"
            }
        }


class ErrorResponse(BaseModel):
    """Error response model"""
    
    error: str = Field(description="Error type")
    message: str = Field(description="Error message")
    details: Optional[Dict[str, Any]] = Field(description="Additional error details")
    
    class Config:
        schema_extra = {
            "example": {
                "error": "KeyNotFoundError",
                "message": "Processing result with key 'invalid_key' not found",
                "details": {
                    "key": "invalid_key",
                    "suggestion": "Please check the key and try again"
                }
            }
        }


class DatabaseStatsResponse(BaseModel):
    """Database statistics response model"""
    
    total_records: int = Field(description="Total number of records")
    processing: int = Field(description="Number of records in processing status")
    completed: int = Field(description="Number of records in completed status")
    error: int = Field(description="Number of records in error status")
    
    class Config:
        schema_extra = {
            "example": {
                "total_records": 150,
                "processing": 5,
                "completed": 140,
                "error": 5
            }
        }


class CleanupResponse(BaseModel):
    """Cleanup operation response model"""
    
    deleted_count: int = Field(description="Number of records deleted")
    retention_hours: int = Field(description="Retention period in hours")
    message: str = Field(description="Cleanup operation message")
    
    class Config:
        schema_extra = {
            "example": {
                "deleted_count": 25,
                "retention_hours": 24,
                "message": "Successfully cleaned up expired records"
            }
        }


class StorageInfoResponse(BaseModel):
    """Storage service information response model"""
    
    storage_type: str = Field(description="Type of storage backend")
    storage_path: Optional[str] = Field(description="Storage path (for local storage)")
    available_space: Optional[int] = Field(description="Available space in bytes")
    config: Dict[str, Any] = Field(description="Storage configuration")
    
    class Config:
        schema_extra = {
            "example": {
                "storage_type": "local",
                "storage_path": "./storage",
                "available_space": 1073741824,
                "config": {
                    "storage_path": "./storage"
                }
            }
        }
