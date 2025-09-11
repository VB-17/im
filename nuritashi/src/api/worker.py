"""
FastAPI worker for Nuritashi API

This module provides the worker endpoint for processing image aspect ratio adjustments.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import os
import logging
from PIL import Image
from typing import Optional

from core.background_processor import BackgroundProcessor
from core.exceptions import NuritashiException
from schemas.request import ProcessJobRequest, ErrorResponse
from lib.gcs_service import GCSService
from lib.image_retrieval_client import ImageRetrievalClient

from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

gcs_service: Optional[GCSService] = None
image_retrieval_client: Optional[ImageRetrievalClient] = None
background_processor: Optional[BackgroundProcessor] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup"""
    global gcs_service, image_retrieval_client, background_processor
    logger.info("Starting up Nuritashi worker")
    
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
    
    if image_retrieval_client and gcs_service:
        try: 
            background_processor = BackgroundProcessor(
                gcs_service=gcs_service,
                image_retrieval_client=image_retrieval_client,
            )
            logger.info("Background processor initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize background processor: {e}")
           
    logger.info("Worker startup done")
    
    yield
    
    image_retrieval_client = None
    gcs_service = None
    background_processor = None

app = FastAPI(
    title="Nuritashi Worker",
    description="Worker API for processing image aspect ratio adjustments",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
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
  key = request.key
  aspect_width = request.aspect_width
  aspect_height = request.aspect_height
  mode = request.mode
  direction = request.direction

  try:
      if not os.path.exists(image_path):
          raise HTTPException(status_code=400, detail=f"Image file not found: {image_path}")
      
      image = Image.open(image_path)

      success = await background_processor.process_image_async(
          image=image,
          key=key,
          aspect_width=aspect_width,
          aspect_height=aspect_height,
          mode=mode,
          direction=direction
      )
      
    
      os.remove(image_path)

      if success:
          return {"status": "completed", "key": key}
      else:
          raise HTTPException(status_code=500, detail=f"Processing failed for key {key}")

  except HTTPException:
      raise 
  except Exception as e:
      raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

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
      "worker:app",
      host="0.0.0.0",
      port=8007,
      reload=True
)