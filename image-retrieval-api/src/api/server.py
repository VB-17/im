"""
FastAPI server for Image Retrieval API

This module provides the REST API endpoints for retrieving processed images
and managing processing results with key-based access.
"""

from fastapi import FastAPI, HTTPException, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
import uvicorn
import os
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from core.retrieval_service import RetrievalService
from core.gcs_service import GCSService
from core.db_service import DatabaseManager
from schemas.request import (
    ImageRetrievalResponse,
    ProcessingResultCreateRequest,
    ProcessingResultUpdateRequest,
    HealthResponse,
    ErrorResponse,
    DatabaseStatsResponse,
    ProcessingStatus
)


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Image Retrieval API",
    description="API for retrieving processed images and managing processing results with key-based access",
    version="1.0.0"
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Key authentication (optional)
API_KEY_ENV_NAME = "IMAGE_RETRIEVAL_API_KEY"
EXPECTED_API_KEY = os.getenv(API_KEY_ENV_NAME)
API_KEY_HEADER_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=False)

def get_api_key_protected(api_key_value: Optional[str] = Depends(api_key_header)) -> None:
    """
    API key validation (only if environment variable is set).
    If not set, authentication is disabled.
    """
    expected_key = os.getenv(API_KEY_ENV_NAME)
    if not expected_key:
        # Authentication disabled
        return
    
    if not api_key_value:
        raise HTTPException(
            status_code=401,
            detail=f"API key required. Please provide {API_KEY_HEADER_NAME} header."
        )
    
    if api_key_value != expected_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )

# Dependency injection for services
def get_retrieval_service() -> RetrievalService:
    """Get retrieval service instance"""
    # Initialize services
    db_manager = DatabaseManager(
        db_host=os.getenv("POSTGRES_HOST", "localhost"),
        db_port=int(os.getenv("POSTGRES_PORT", 5432)),
        db_name=os.getenv("POSTGRES_DB", "image-retrieval"),
        db_user=os.getenv("POSTGRES_USER"),
        db_password=os.getenv("POSTGRES_PASSWORD"),
    )

    return RetrievalService(db_manager=db_manager)

def get_gcs_service() -> GCSService:
    """Get GCS service"""
    
    return GCSService(
        bucket_name=os.getenv("GCS_BUCKET_NAME"),
        project_id=os.getenv("GCP_PROJECT_ID")
    )
    
    

@app.get("/health", response_model=HealthResponse)
async def health_check(api_key: Optional[str] = Depends(get_api_key_protected)):
    """Health check endpoint"""
    try:
        retrieval_service = get_retrieval_service()
        health_status = retrieval_service.health_check()
        
        # Determine overall status
        overall_status = "healthy"
        if any("unhealthy" in status for status in health_status.values()):
            overall_status = "degraded"
        
        return HealthResponse(
            status=overall_status,
            service="image-retrieval-api",
            version="1.0.0",
            database_status=health_status.get('database', 'unknown'),
            storage_status="not_applicable"
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            service="image-retrieval-api",
            version="1.0.0",
            database_status="error",
            storage_status="error"
        )

@app.get("/take-result/{key}", response_model=ImageRetrievalResponse)
async def take_result(
    key: str,
    retrieval_service: RetrievalService = Depends(get_retrieval_service),
    gcs_service: GCSService = Depends(get_gcs_service),
    api_key: Optional[str] = Depends(get_api_key_protected)
):
    """
    Retrieve processing result by key.
    
    This endpoint returns the processed image and its processing status
    based on the provided key.
    """
    try:        
        # Get processing result
        result = retrieval_service.get_processing_result(key)
        if not result:
            raise HTTPException(
                status_code=404,
                detail=f"Processing result with key '{key}' not found"
            )
            
        signed_url = gcs_service.generate_signed_url(result.image_url, 24)
        
        response = ImageRetrievalResponse(
            status=ProcessingStatus(result.status),
            image_url=signed_url,
            metadata=result.meta_data,
            created_at=result.created_at,
            updated_at=result.updated_at
        )
        
        logger.info(f"Retrieved result for key: {key}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving result for key {key}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.post("/create-result")
async def create_processing_result(
    request: ProcessingResultCreateRequest,
    retrieval_service: RetrievalService =  Depends(get_retrieval_service),
    api_key: Optional[str] = Depends(get_api_key_protected)
):
    """
    Create a new processing result record.
    
    This endpoint is typically used by other services to register
    processing jobs.
    """
    try:
        
        retrieval_service.create_processing_result(
            key=request.key,
            status=request.status,
            image_url=request.image_url,
            metadata=request.metadata
        )
        
        logger.info(f"Created processing result with key: {request.key}")
        return {"message": "Processing result created successfully", "key": request.key}
        
    except Exception as e:
        logger.error(f"Error creating processing result: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.put("/update-result/{key}")
async def update_processing_result(
    key: str,
    request: ProcessingResultUpdateRequest,
    retrieval_service: RetrievalService = Depends(get_retrieval_service),
    api_key: Optional[str] = Depends(get_api_key_protected)
):
    """
    Update an existing processing result record.
    
    This endpoint is typically used by other services to update
    processing status and results.
    """
    try:
        retrieval_service.update_processing_result(
            key=key,
            status=request.status,
            image_url=request.image_url,
            metadata=request.metadata
        )
        
        logger.info(f"Updated processing result with key: {key}")
        return {"message": "Processing result updated successfully", "key": key}
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating processing result: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.delete("/delete-result/{key}")
async def delete_processing_result(
    key: str,
    retrieval_service: RetrievalService = Depends(get_retrieval_service),
    api_key: Optional[str] = Depends(get_api_key_protected)
):
    """
    Delete a processing result record and associated images.
    """
    try:        
        success = retrieval_service.delete_processing_result(key)
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Processing result with key '{key}' not found"
            )
        
        logger.info(f"Deleted processing result with key: {key}")
        return {"message": "Processing result deleted successfully", "key": key}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting processing result: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

@app.get("/stats", response_model=DatabaseStatsResponse)
async def get_database_stats(api_key: Optional[str] = Depends(get_api_key_protected)):
    """Get database statistics"""
    try:
        retrieval_service = get_retrieval_service()
        stats = retrieval_service.get_database_stats()
        
        return DatabaseStatsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )



@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Custom HTTP exception handler"""
    error_response = ErrorResponse(
        error=exc.__class__.__name__,
        message=exc.detail,
        details={"status_code": exc.status_code}
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.dict()
    )

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
