"""
Retrieval Service for Image Retrieval API (Cloud SQL + GCS)

This module handles:
- Key-based processing job creation
- Status retrieval from DB
- Cleanup operations
- Storage coordination with GCS
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from core.db_service import DatabaseManager, ProcessingResult
from schemas.request import ProcessingStatus

logger = logging.getLogger(__name__)


class RetrievalService:
    """
    Core service for handling image retrieval operations.
    """

    def __init__(
        self,
        db_manager: DatabaseManager,
    ):
        """
        Initialize retrieval service.

        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager

    # ---------------------------------------------------------
    # Create a new job → save in DB
    # ---------------------------------------------------------
    def create_processing_result(
        self, 
        key: str, 
        status: str = ProcessingStatus.PROCESSING.value,
        image_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ProcessingResult:
        """
        Create a new processing result record.

        Args:
            key: Unique job key
            status: Processing status
            image_url: Image URL (optional)
            metadata: Additional metadata

        Returns:
            ProcessingResult instance
        """
        try:
            result = self.db_manager.create_result(
                key=key,
                status=status,
                image_url=image_url,
                meta_data=metadata,
            )
            logger.info(f"Created processing result for key {key} with status {status}")
            return result
        except Exception as e:
            logger.error(f"Failed to create processing result for key {key}: {e}")
            raise

    # ---------------------------------------------------------
    # Get processing result from DB
    # ---------------------------------------------------------
    def get_processing_result(self, key: str) -> Optional[ProcessingResult]:
        """
        Fetch processing result from DB.

        Args:
            key: Job ID

        Returns:
            ProcessingResult or None
        """
        try:
            result = self.db_manager.get_result(key)
            if result:
                logger.info(f"Retrieved processing result for {key}")
            else:
                logger.warning(f"No processing result found with key {key}")
            return result
        except Exception as e:
            logger.error(f"Failed to fetch processing result for key {key}: {e}")
            raise

    # ---------------------------------------------------------
    # Update processing result
    # ---------------------------------------------------------
    def update_processing_result(
        self,
        key: str,
        status: Optional[str] = None,
        image_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ProcessingResult:
        """
        Update processing result.

        Args:
            key: Job ID
            status: New status (optional)
            image_url: New image URL (optional)
            metadata: New metadata (optional)

        Returns:
            Updated ProcessingResult
        """
        try:
            result = self.db_manager.update_result(
                key=key,
                status=status,
                image_url=image_url,
                meta_data=metadata,
            )
            logger.info(f"Updated processing result for key {key}")
            return result
        except Exception as e:
            logger.error(f"Failed to update processing result for key {key}: {e}")
            raise

    # ---------------------------------------------------------
    # Delete processing result
    # ---------------------------------------------------------
    def delete_processing_result(self, key: str) -> bool:
        """
        Delete processing result.

        Args:
            key: Job ID

        Returns:
            True if deleted, False otherwise
        """
        try:
            result = self.db_manager.delete_result(key)
            logger.info(f"Deleted processing result for key {key}")
            return result
        except Exception as e:
            logger.error(f"Failed to delete processing result for key {key}: {e}")
            raise

    # ---------------------------------------------------------
    # Health check and stats
    # ---------------------------------------------------------
    def health_check(self) -> Dict[str, str]:
        """
        Health check for database.

        Returns:
            Dict[str, str] with component health
        """
        health_status = {"database": "unknown"}

        try:
            self.db_manager.get_stats()
            health_status["database"] = "healthy"
        except Exception as e:
            health_status["database"] = f"unhealthy: {e}"

        return health_status

    def get_database_stats(self) -> Dict[str, int]:
        """
        Get database statistics.

        Returns:
            Dict with processing result counts
        """
        try:
            return self.db_manager.get_stats()
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
            raise

    def cleanup_expired_records(self, retention_hours: int = 24) -> int:
        """
        Clean up expired records.

        Args:
            retention_hours: Hours to retain records

        Returns:
            Number of deleted records
        """
        try:
            deleted_count = self.db_manager.cleanup_expired_records(retention_hours)
            logger.info(f"Cleaned up {deleted_count} expired records")
            return deleted_count
        except Exception as e:
            logger.error(f"Failed to cleanup expired records: {e}")
            raise
