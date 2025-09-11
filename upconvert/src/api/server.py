"""FastAPI server with upscale endpoints."""

import os
import time
import logging
from typing import Optional
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, Header
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from lib.image_loader import ImageLoader
from core.exceptions import UpscaleException
from lib.key_generator import KeyGenerator
from lib.image_retrieval_client import ImageRetrievalClient
from lib.tasks_service import TasksService
from lib.gcs_service import GCSService
from schemas.request import (
    UpscaleRequest,
    UpscaleResponse,
    ImageSize,
    ErrorResponse,
    HealthResponse,
    ModelInfoResponse,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables for services
image_retrieval_client: Optional[ImageRetrievalClient] = None
gcs_service: Optional[GCSService] = None
tasks_service: Optional[TasksService] = None



# Configuration
API_KEY = os.getenv("UPSCALE_AI_API_KEY")
IMAGES_DIR = os.path.join(os.path.dirname(__file__), "images")
os.makedirs(IMAGES_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    global image_retrieval_client, gcs_service, tasks_service
    
    logger.info("Starting up Image Upconvert AI API...")
    
    # Initialize Image-retrieval API client
    try:
        image_retrieval_client = ImageRetrievalClient()
        if image_retrieval_client.health_check():
            logger.info("Image-retrieval API client initialized and healthy")
        else:
            logger.warning("Image-retrieval API is not healthy")
    except Exception as e:
        logger.warning(f"Failed to initialize Image-retrieval API client: {e}")
     
    # Initialize GCS service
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

    logger.info("API startup completed")
    
    yield
    
    image_retrieval_client = None
    gcs_service = None
    tasks_service = None


# Initialize FastAPI app
app = FastAPI(
    title="Image Upscale AI API",
    description="High-quality image upscaling using Flux ControlNet and Real-ESRGAN",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



def get_api_key(x_api_key: Optional[str] = Header(None)) -> Optional[str]:
    """Validate API key if authentication is enabled."""
    if API_KEY is None:
        return None  # No authentication required
    
    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    
    return x_api_key




@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint with health check."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        models_loaded=False,  # Models are loaded in worker
        device="unknown"  # Device info is in worker
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return await root()


@app.post("/upconvert", response_model=UpscaleResponse)
async def upconvert_image(
    file: UploadFile = File(..., description="Image file to upconvert"),
    scale: float = Form(..., description="Upscaling factor (scale >= 1)"),
):
    """
    Upconvert an image using AI models (async processing).
    
    This endpoint:
    1. Validates input and generates a unique processing key
    2. Starts background processing
    3. Returns the key immediately for status tracking
    """
    try:
        # Validate request parameters
        request_data = UpscaleRequest(scale=scale)
        
        # Read and validate image
        image_bytes = await file.read()
        pil_image = ImageLoader.load_from_bytes(image_bytes)
                
        # Generate unique processing key
        key = KeyGenerator.generate_key()
        
        initial_metadata = {
            "scale_factor": request_data.scale,
            "original_size": [pil_image.width, pil_image.height],
            "created_at": time.time()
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
            url=f'http://34.84.32.157:8008/process-job',
            json_payload={
                "image_path": image_path,
                "key": key,
                "scale": scale
            }
        )
      
        logger.info(f"Generated processing key: {key} for scale: {request_data.scale}")
        
        return UpscaleResponse(
            upconvert_image_key=key
        )
        
    except UpscaleException as e:
        logger.error(f"Upscale error: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Internal server error occurred"
        )

        


@app.exception_handler(UpscaleException)
async def upscale_exception_handler(request, exc: UpscaleException):
    """Handle custom upscale exceptions."""
    return ErrorResponse(
        detail=exc.message,
        error_code=f"UPSCALE_{exc.status_code}",
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S")
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
