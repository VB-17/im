"""FastAPI worker for upconvert processing."""

import os
import time
import logging
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from PIL import Image

from core.upscaler import FluxUpscaler
from core.background_processor import BackgroundProcessor
from core.exceptions import UpscaleException
from schemas.request import ProcessJobRequest, ErrorResponse
from lib.image_retrieval_client import ImageRetrievalClient
from lib.gcs_service import GCSService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variables for models
flux_upscaler: Optional[FluxUpscaler] = None
image_retrieval_client: Optional[ImageRetrievalClient] = None
gcs_service: Optional[GCSService] = None
background_processor: Optional[BackgroundProcessor] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize models and services on startup."""
    global flux_upscaler, image_retrieval_client, gcs_service, background_processor
    
    logger.info("Starting up Image Upconvert AI Worker...")

    # Initialize upscaler and load models
    try:
        flux_upscaler = FluxUpscaler()
        flux_upscaler.load_models()
        logger.info("Flux upscaler initialized and models preloaded")
    except Exception as e:
        logger.warning(f"Failed to initialize Flux upscaler: {e}")
    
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
    
    # Initialize background processor
    if flux_upscaler and image_retrieval_client and gcs_service:
        try:
            background_processor = BackgroundProcessor(
                upscaler=flux_upscaler,
                image_retrieval_client=image_retrieval_client,
                gcs_service=gcs_service
            )
            logger.info("Background processor initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize background processor: {e}")

    logger.info("Worker startup completed")
    
    yield
    
    flux_upscaler = None
    image_retrieval_client = None
    gcs_service = None
    background_processor = None

# Initialize FastAPI app
app = FastAPI(
    title="Image Upscale AI Worker",
    description="Worker for high-quality image upscaling using Flux ControlNet and Real-ESRGAN",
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

@app.post("/process-job")
async def worker_job(request: ProcessJobRequest):
    """
    Worker endpoint that is called by Cloud Tasks to process the image asynchronously.
    """
    image_path = request.image_path
    scale = request.scale
    key = request.key
    
    try:
        if not os.path.exists(image_path):
            raise HTTPException(status_code=400, detail=f"Image file not found: {image_path}")
        
        image = Image.open(image_path)

        success = await background_processor.process_image_async(
            image=image,
            key=request.key,
            scale_factor=request.scale
        )
        
        if success:
            return {"status": "completed", "key": key}
        else:
            raise HTTPException(status_code=500, detail=f"Processing failed for key {key}")

    except HTTPException:
        raise 
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
    finally:
        if os.path.exists(image_path):
            os.remove(image_path)

@app.get("/health")
async def health_check():
    """Health check endpoint for worker."""
    models_loaded = flux_upscaler is not None and flux_upscaler._is_loaded
    
    return {
        "status": "healthy",
        "service": "upconvert-worker",
        "version": "1.0.0",
        "models_loaded": models_loaded,
        "device": "cuda" if flux_upscaler and flux_upscaler.device == "cuda" else "cpu"
    }

@app.exception_handler(UpscaleException)
async def upscale_exception_handler(request, exc: UpscaleException):
    """Handle custom upscale exceptions."""
    error_response = ErrorResponse(
        detail=exc.message,
        error_code=f"UPSCALE_{exc.status_code}",
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S")
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.dict()
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "worker:app",
        host="0.0.0.0",
        port=8008,
        reload=True
    )
