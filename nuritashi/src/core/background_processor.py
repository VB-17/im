"""
Background Processing Service for Nuritashi

This module handles background image processing and result management.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional
from PIL import Image
from io import BytesIO

from .image_processor import ImageProcessor
from lib.image_loader import ImageLoader

from lib.gcs_service import GCSService
from lib.image_retrieval_client import ImageRetrievalClient

from .exceptions import NuritashiException


logger = logging.getLogger(__name__)


class BackgroundProcessor:
    """Handle background image processing"""
    
    def __init__(
        self,
        gcs_service: GCSService,
        image_retrieval_client: ImageRetrievalClient,
    ):
        """
        Initialize background processor.
        
        Args:
            gcs_service: GCS service for image storage
            image_retrieval_client: Image-retrieval API client
        """
        self.gcs_service = gcs_service
        self.image_retrieval_client = image_retrieval_client
        self.processor = ImageProcessor(
            solid_std_threshold=12.0, 
            border_px=12, 
        )
    
        
    
    async def process_image_async(
        self,
        image: Image.Image,
        key: str,
        aspect_width: int,
        aspect_height: int,
        mode: str = "auto",
        direction: str = "center"
    ) -> bool:
        """
        Process image in background and update result.
        
        Args:
            image_bytes: PIL Image object
            key: Processing key
            aspect_ratio: Target aspect ratio string
            aspect_width: Target width in pixels
            aspect_height: Target height in pixels
            mode: Processing mode (auto, openCV, GenerativeAI)
            
        Returns:
            bool: True if processing completed successfully
        """
        try:
            logger.info(f"Starting background processing for key: {key}")
            
            original_format = image.format or "PNG"
            processing_time_ms = 0
            
            try:
                start_time = time.perf_counter()
                result = self.processor.process_image_with_target_dimensions(
                    image, aspect_width, aspect_height, mode, direction
                )
                processing_time_ms = int((time.perf_counter() - start_time) * 1000)
            except Exception as e:
                await self._handle_processing_error(key, f"Image processing failed: {str(e)}")
                return False
            
            try:
                gcs_url = self.gcs_service.upload_image(
                    image=result["processed_image"], 
                    key=key, 
                    format=original_format
                )
                
                if not gcs_url:
                    await self._handle_processing_error(key, "Failed to upload image to GCS")
                    return False
                    
            except Exception as e:
                await self._handle_processing_error(key, f"GCS upload failed: {str(e)}")
                return False
            
            # Prepare metadata
            metadata = {
                "original_size": result["original_size"],
                "target_size": result["target_size"],
                "processing_time_ms": processing_time_ms,
                "processing_mode": result.get("processing_mode", mode)
            }
            
            # Update processing result
            success = self.image_retrieval_client.update_processing_result(
                key=key,
                status="completed",
                image_url=gcs_url,
                metadata=metadata
            )
            
            if success:
                logger.info(f"Background processing completed for key: {key}")
                return True
            else:
                logger.error(f"Failed to update processing result for key: {key}")
                return False
                
        except Exception as e:
            logger.error(f"Unexpected error in background processing: {e}")
            await self._handle_processing_error(key, f"Unexpected error: {str(e)}")
            return False
    
    async def _handle_processing_error(self, key: str, error_message: str) -> None:
        """
        Handle processing errors by updating the result status.
        
        Args:
            key: Processing key
            error_message: Error message
        """
        try:
            error_metadata = {
                "service": "nuritashi",
                "error": error_message,
                "error_timestamp": time.time()
            }
            
            self.image_retrieval_client.update_processing_result(
                key=key,
                status="error",
                metadata=error_metadata
            )
            
            logger.error(f"Processing error for key {key}: {error_message}")
            
        except Exception as e:
            logger.error(f"Failed to update error status for key {key}: {e}")
