"""
Google Cloud Storage Service for Nuritashi

This module provides GCS integration for storing processed images.
"""

import os
import io
import logging
from typing import Optional
from PIL import Image
from google.cloud import storage
from google.cloud.exceptions import GoogleCloudError

logger = logging.getLogger(__name__)


class GCSService:
    """Service for Google Cloud Storage operations"""
    
    def __init__(
        self, 
        bucket_name: Optional[str] = None,
        project_id: Optional[str] = None
    ):
        """
        Initialize GCS service.
        
        Args:
            bucket_name: GCS bucket name
            project_id: GCP project ID
        """
        self.bucket_name = bucket_name or os.getenv("GCS_BUCKET_NAME")
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        
        if not self.bucket_name:
            raise ValueError("GCS_BUCKET_NAME environment variable is required")
        
        try:
            self.client = storage.Client(project=self.project_id)
            self.bucket = self.client.bucket(self.bucket_name)
            
            
            logger.info(f"GCS service initialized with bucket: {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to initialize GCS service: {e}")
            raise
    
    def upload_image(
        self, 
        image: Image.Image, 
        key: str, 
        format: str = "PNG"
    ) -> Optional[str]:
        """
        Upload processed image to GCS.
        
        Args:
            image: PIL Image object
            key: Processing key for filename
            format: Image format (PNG, JPEG, etc.) - defaults to PNG if not specified
            
        Returns:
            str: GCS URL of uploaded image or None if failed
        """
        try:
            # Generate filename
            filename = f"nuritashi/{key}_processed.{format.lower()}"
            
            # Convert image to bytes
            img_buffer = io.BytesIO()
            image.save(img_buffer, format=format)
            img_buffer.seek(0)
            
            # Upload to GCS
            blob = self.bucket.blob(filename)
            blob.upload_from_file(img_buffer, content_type=f"image/{format.lower()}")
            
            # Generate GCS URL
            gcs_url = f"gs://{self.bucket_name}/{filename}"
            
            logger.info(f"Uploaded image to GCS: {gcs_url}")
            return gcs_url
            
        except GoogleCloudError as e:
            logger.error(f"GCS upload error: {e}")
            return None
        except Exception as e:
            logger.error(f"Image upload error: {e}")
            return None
    
    def delete_image(self, gcs_url: str) -> bool:
        """
        Delete image from GCS.
        
        Args:
            gcs_url: GCS URL of image to delete
            
        Returns:
            bool: True if successful
        """
        try:
            # Extract blob name from GCS URL
            if not gcs_url.startswith(f"gs://{self.bucket_name}/"):
                logger.error(f"Invalid GCS URL: {gcs_url}")
                return False
            
            blob_name = gcs_url.replace(f"gs://{self.bucket_name}/", "")
            blob = self.bucket.blob(blob_name)
            blob.delete()
            
            logger.info(f"Deleted image from GCS: {gcs_url}")
            return True
            
        except GoogleCloudError as e:
            logger.error(f"GCS delete error: {e}")
            return False
        except Exception as e:
            logger.error(f"Image delete error: {e}")
            return False
    
    def get_public_url(self, gcs_url: str) -> Optional[str]:
        """
        Get public URL for GCS object.
        
        Args:
            gcs_url: GCS URL (gs://bucket/path)
            
        Returns:
            str: Public HTTP URL or None if failed
        """
        try:
            # Extract blob name from GCS URL
            if not gcs_url.startswith(f"gs://{self.bucket_name}/"):
                logger.error(f"Invalid GCS URL: {gcs_url}")
                return None
            
            blob_name = gcs_url.replace(f"gs://{self.bucket_name}/", "")
            blob = self.bucket.blob(blob_name)
            
            # Generate public URL
            public_url = f"https://storage.googleapis.com/{self.bucket_name}/{blob_name}"
            return public_url
            
        except Exception as e:
            logger.error(f"Error generating public URL: {e}")
            return None
    
    def health_check(self) -> bool:
        """
        Check if GCS service is healthy.
        
        Returns:
            bool: True if service is healthy
        """
        try:
            # Try to list bucket (simple health check)
            list(self.bucket.list_blobs(max_results=1))
            return True
        except Exception as e:
            logger.error(f"GCS health check failed: {e}")
            return False
