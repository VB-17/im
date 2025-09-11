"""
Image Retrieval API Client for Upconvert

This module provides integration with the Image-retrieval API for managing processing results.
"""

import requests
import os
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class ImageRetrievalClient:
    """Client for interacting with Image-retrieval API"""
    
    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize Image Retrieval API client.
        
        Args:
            base_url: Base URL of Image-retrieval API
            api_key: API key for authentication
        """
        self.base_url = base_url or os.getenv("IMAGE_RETRIEVAL_API_URL", "http://localhost:8006")
        self.api_key = api_key or os.getenv("IMAGE_RETRIEVAL_API_KEY")
        self.session = requests.Session()
        
        # Set up authentication headers if API key is provided
        if self.api_key:
            self.session.headers.update({"X-API-Key": self.api_key})
    
    def create_processing_result(
        self, 
        key: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Create a new processing result record.
        
        Args:
            key: Unique processing key
            metadata: Initial metadata
            
        Returns:
            bool: True if successful
        """
        try:
            payload = {
                "key": key,
                "status": "processing",
                "image_url": None,
                "metadata": metadata or {}
            }
            
            response = self.session.post(
                f"{self.base_url}/create-result",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Created processing result for key: {key}")
                return True
            else:
                logger.error(f"Failed to create processing result: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating processing result: {e}")
            return False
    
    def update_processing_result(
        self, 
        key: str, 
        status: str,
        image_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update an existing processing result record.
        
        Args:
            key: Unique processing key
            status: Processing status ('completed', 'error')
            image_url: URL of processed image (for completed status)
            metadata: Updated metadata
            
        Returns:
            bool: True if successful
        """
        try:
            payload = {
                "status": status,
                "image_url": image_url,
                "metadata": metadata or {}
            }
            
            response = self.session.put(
                f"{self.base_url}/update-result/{key}",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Updated processing result for key: {key} (status: {status})")
                return True
            else:
                logger.error(f"Failed to update processing result: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error updating processing result: {e}")
            return False
    
    def get_processing_result(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Get processing result by key.
        
        Args:
            key: Unique processing key
            
        Returns:
            dict: Processing result data or None if not found
        """
        try:
            response = self.session.post(
                f"{self.base_url}/take-result",
                data={"key": key},
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                logger.warning(f"Processing result not found for key: {key}")
                return None
            else:
                logger.error(f"Failed to get processing result: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting processing result: {e}")
            return None
    
    def health_check(self) -> bool:
        """
        Check if Image-retrieval API is healthy.
        
        Returns:
            bool: True if API is healthy
        """
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Image-retrieval API health check failed: {e}")
            return False
