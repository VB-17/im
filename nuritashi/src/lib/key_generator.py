"""
Key Generator for Nuritashi API

This module provides unique key generation for tracking processing jobs.
"""

import time
import hashlib
import random
import string
from datetime import datetime, timezone


class KeyGenerator:
    """Generate unique keys for processing jobs"""
    
    @staticmethod
    def generate_key() -> str:
        """
        Generate a unique key for processing jobs.
        
        Format: YYYYMMDDTHHMMSSZ_<random_hash>
        Example: 20250825T123045Z_ab12cd34
        
        Returns:
            str: Unique processing key
        """
        # Get current timestamp in UTC
        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y%m%dT%H%M%SZ")
        
        # Generate random hash (8 characters)
        random_hash = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
        
        return f"{timestamp}_{random_hash}"
    
    @staticmethod
    def generate_key_with_content(content: bytes) -> str:
        """
        Generate a key based on content hash for deduplication.
        
        Args:
            content: Image content bytes
            
        Returns:
            str: Content-based unique key
        """
        # Get current timestamp
        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y%m%dT%H%M%SZ")
        
        # Generate hash from content
        content_hash = hashlib.md5(content).hexdigest()[:8]
        
        return f"{timestamp}_{content_hash}"
    
    @staticmethod
    def is_valid_key(key: str) -> bool:
        """
        Validate key format.
        
        Args:
            key: Key to validate
            
        Returns:
            bool: True if key format is valid
        """
        try:
            # Check format: YYYYMMDDTHHMMSSZ_<hash>
            if not key or '_' not in key:
                return False
            
            parts = key.split('_', 1)
            if len(parts) != 2:
                return False
            
            timestamp_part = parts[0]
            hash_part = parts[1]
            
            # Validate timestamp format
            if len(timestamp_part) != 16 or not timestamp_part.endswith('Z'):
                return False
            
            # Validate hash part (8 characters, alphanumeric)
            if len(hash_part) != 8 or not hash_part.isalnum():
                return False
            
            # Try to parse timestamp
            datetime.strptime(timestamp_part, "%Y%m%dT%H%M%SZ")
            
            return True
            
        except (ValueError, AttributeError):
            return False
