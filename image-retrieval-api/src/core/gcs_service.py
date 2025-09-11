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
from urllib.parse import urlparse
import datetime as dt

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
        self.bucket_name = bucket_name 
        self.project_id = project_id
        
        if not self.bucket_name:
            raise ValueError("GCS_BUCKET_NAME environment variable is required")
        
        try:
            self.client = storage.Client(project=self.project_id)
            self.bucket = self.client.bucket(self.bucket_name)
            
            
            logger.info(f"GCS service initialized with bucket: {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to initialize GCS service: {e}")
            raise
    
   

    def generate_signed_url(self, gcs_url: str, expiration_hours: int = 1) -> str:
        """
        Convert a GCS URL to a signed URL valid for a given number of hours.
        Example input: "gs://my-bucket/path/to/object.png"
        """
        
        if not gcs_url:
          return None
        
        parsed = urlparse(gcs_url)
        if parsed.scheme != "gs":
            raise ValueError("URL must start with gs://")

        object_name = parsed.path.lstrip("/")

        blob = self.bucket.blob(object_name)

        signed_url = blob.generate_signed_url(
            version="v4",
            expiration=dt.timedelta(hours=expiration_hours),
            method="GET"
        )
        
        
        return signed_url


         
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
