"""
Background Processing Service for Upconvert

This module handles background image processing and result management.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional
from PIL import Image
from io import BytesIO

from core.upscaler import FluxUpscaler
from lib.image_loader import ImageLoader
from lib.image_retrieval_client import ImageRetrievalClient
from lib.gcs_service import GCSService
from core.exceptions import UpscaleException

logger = logging.getLogger(__name__)


class BackgroundProcessor:
    """Handle background image processing"""
    
    def __init__(
        self,
        upscaler: FluxUpscaler,
        image_retrieval_client: ImageRetrievalClient,
        gcs_service: GCSService
    ):
        """
        Initialize background processor.
        
        Args:
            upscaler: Flux upscaler for image processing
            image_retrieval_client: Image-retrieval API client
            gcs_service: GCS service for image storage
        """
        self.upscaler = upscaler
        self.image_retrieval_client = image_retrieval_client
        self.gcs_service = gcs_service
    
    async def process_image_async(
        self,
        image: Image.Image,
        key: str,
        scale_factor: float
    ) -> bool:
        """
        Process image in background and update result.
        
        Args:
            image_bytes: Original image bytes
            key: Processing key
            scale_factor: Scale factor for upscaling
            
        Returns:
            bool: True if processing completed successfully
        """
        try:
            logger.info(f"Starting background processing for key: {key}")
            
            original_format = image.format or "PNG"
            
            # Process image with upscaler
            try:
                start_time = time.time()
                upscaled_image = self.upscaler.upscale_image(
                    image=image,
                    scale_factor=scale_factor
                )
                processing_time_ms = (time.time() - start_time) * 1000 
                
                # Calculate new dimensions
                original_size = (image.width, image.height)
                target_size = (upscaled_image.width, upscaled_image.height)
                
            except Exception as e:
                await self._handle_processing_error(key, f"Image upscaling failed: {str(e)}")
                return False
            
            # Upload processed image to GCS
            try:
                gcs_url = self.gcs_service.upload_image(
                    upscaled_image, 
                    key, 
                    format=original_format
                )
                
                if not gcs_url:
                    await self._handle_processing_error(key, "Failed to upload image to GCS")
                    return False
                    
            except Exception as e:
                await self._handle_processing_error(key, f"GCS upload failed: {str(e)}")
                return False
            
            # Prepare metadata according to specified structure
            try:
                metadata = {
                    "original_size": list(original_size),
                    "target_size": list(target_size),
                    "processing_time_ms": processing_time_ms
                }
                
                # Update processing result with GCS URL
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
                await self._handle_processing_error(key, f"Result update failed: {str(e)}")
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
