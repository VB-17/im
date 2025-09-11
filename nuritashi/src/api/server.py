"""
FastAPI server for Nuritashi API

This module provides the REST API endpoints for aspect ratio adjustment.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
from typing import Optional
from fastapi.security import APIKeyHeader

from lib.image_loader import ImageLoader
from lib.key_generator import KeyGenerator
from lib.gcs_service import GCSService
from lib.tasks_service import TasksService
from lib.image_retrieval_client import ImageRetrievalClient

from contextlib import asynccontextmanager

from core.exceptions import (
    NuritashiException,
    ImageProcessingError,
    InvalidImageFormatError,
    InvalidAspectRatioError,
    ImageTooLargeError,
    BackgroundProcessingError
)
from schemas.request import (
    AspectRatioAdjustmentResponse,
    HealthResponse,
    ErrorResponse,
    Mode,
    Direction
)


import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


gcs_service: Optional[GCSService] = None
image_retrieval_client: Optional[ImageRetrievalClient] = None
tasks_service: Optional[TasksService] = None

IMAGES_DIR = os.path.join(os.path.dirname(__file__), "images")
os.makedirs(IMAGES_DIR, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup"""
    global gcs_service, image_retrieval_client, tasks_service        
    logger.info("Starting up Nuritashi api")
    
    try:
        image_retrieval_client = ImageRetrievalClient()
        if image_retrieval_client.health_check():
            logger.info("Image retrieval client initialized")
        else:
            logger.warning("Image retrieval api is not healthy")
    except Exception as e: 
        logger.warning(f"Failed to initialize Image-retrieval API client: {e}")
    
    try:
        gcs_service = GCSService()
        if gcs_service.health_check():
            logger.info("GCS service initialized and healthy")
        else:
            logger.warning("GCS service is not healthy")
    except Exception as e:
        logger.warning(f"Failed to initialize GCS service: {e}")

    try:
        tasks_service = TasksService()
        logger.info("Cloud Tasks service initialized")
    except Exception as e:
        logger.warning(f"Failed to initialize Cloud Tasks service: {e}")

    logger.info("API startup done")
    
    yield
    
    image_retrieval_client = None
    gcs_service = None
    tasks_service = None

app = FastAPI(
    title="Nuritashi API",
    description="API for adjusting image aspect ratios by filling missing areas with background content",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    # Check service health
    gcs_healthy = gcs_service.health_check() if gcs_service else False
    retrieval_healthy = image_retrieval_client.health_check() if image_retrieval_client else False
    
    overall_status = "healthy" if (gcs_healthy and retrieval_healthy) else "degraded"
    
    return HealthResponse(
        status=overall_status,
        service="nuritashi-api",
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
API_KEY_ENV_NAME = "NURITASHI_API_KEY"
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

@app.post("/nuritashi", response_model=AspectRatioAdjustmentResponse)
async def adjust_aspect_ratio(
    file: UploadFile = File(..., description="入力画像ファイル（JPG, PNG, GIF, BMP）"),
    aspect_width: int = Form(..., description="印刷要件の幅(ピクセルサイズ)"),
    aspect_height: int = Form(..., description="印刷要件の高さ(ピクセルサイズ)"),
    mode: Optional[Mode] = Form("auto", description="塗り足し手法の選択 (auto, openCV, GenerativeAI)"),
    direction: Optional[Direction] = Form("center", description='Direction to extend the image in ("center", "left", "right", "top", "bottom")'),
    api_key: Optional[str] = Depends(get_api_key_protected)
):
    """
    Adjust image aspect ratio by filling missing areas with background content.
    
    This endpoint:
    1. Validates input and generates a unique processing key
    2. Creates a processing record in Image-retrieval API
    3. Starts background processing
    4. Returns the key immediately for status tracking
    """
    try:
        # Validate target dimensions
        if aspect_width <= 0 or aspect_height <= 0:
            raise InvalidAspectRatioError("Target width and height must be positive integers")
        
        # Validate mode
        if mode not in ["auto", "openCV", "GenerativeAI"]:
            raise InvalidAspectRatioError("Mode must be one of: auto, openCV, GenerativeAI")
        
    
        # Read and validate image
        image_bytes = await file.read()
        ImageLoader.load_from_bytes(image_bytes)
       
        
        # Generate unique processing key
        key = KeyGenerator.generate_key()
        
        # Check if services are available
        if not image_retrieval_client:
            raise HTTPException(
                status_code=503,
                detail="Processing services are not available. Please try again later."
            )
        
        # Create processing record
        initial_metadata = {
            "processing_mode": mode,
            "original_filename": file.filename
        }
        
        success = image_retrieval_client.create_processing_result(key, initial_metadata)
        if not success:
            raise HTTPException(
                status_code=503,
                detail="Failed to create processing record. Please try again later."
            )
        
        image_path = os.path.join(IMAGES_DIR, f"{key}.png")
        with open(image_path, "wb") as f:
            f.write(image_bytes)        
        
        tasks_service.create_task(
            url=f'http://34.84.32.157:8007/process-job',
            json_payload={
                "image_path": image_path,
                "key": key,
                "aspect_width": aspect_width,
                "aspect_height": aspect_height,
                "mode": mode,
                "direction": direction
            }
        )

        return AspectRatioAdjustmentResponse(
            nuritashi_image_key=key
        )
        
    except NuritashiException as e:
        # Handle custom exceptions
        error_response = ErrorResponse(
            error=type(e).__name__,
            message=str(e),
            details={}
        )
        raise HTTPException(status_code=400, detail=error_response.dict())
        
    except HTTPException:
        raise
        
    except Exception as e:
        # Handle unexpected errors
        error_response = ErrorResponse(
            error="InternalServerError",
            message="An unexpected error occurred during processing",
            details={"original_error": str(e)}
        )
        raise HTTPException(status_code=500, detail=error_response.dict())
    

@app.exception_handler(NuritashiException)
async def nuritashi_exception_handler(request, exc: NuritashiException):
    """Custom exception handler for Nuritashi exceptions"""
    error_response = ErrorResponse(
        error=type(exc).__name__,
        message=str(exc),
        details={}
    )
    return JSONResponse(
        status_code=400,
        content=error_response.dict()
    )

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
