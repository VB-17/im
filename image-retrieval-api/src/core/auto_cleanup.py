"""
Auto Cleanup Service for Image Retrieval API

This module provides automatic cleanup of expired processing results.
Runs in a background thread and deletes records older than the specified retention period.
"""

import threading
import time
import logging
from typing import Optional
from core.db_service import DatabaseManager

logger = logging.getLogger(__name__)


class AutoCleanupService:
    """
    Automatic cleanup service that runs in a background thread.
    
    Deletes processing results older than the specified retention period.
    Runs cleanup every hour by default.
    """

    def __init__(
        self, 
        db_manager: DatabaseManager, 
        retention_hours: int = 24,
        cleanup_interval: int = 3600
    ):
        """
        Initialize auto cleanup service.

        Args:
            db_manager: Database manager instance
            retention_hours: Hours to retain records (default: 24)
            cleanup_interval: Cleanup interval in seconds (default: 3600 = 1 hour)
        """
        self.db_manager = db_manager
        self.retention_hours = retention_hours
        self.cleanup_interval = cleanup_interval
        self.running = False
        self.cleanup_thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Start the auto cleanup service."""
        if self.running:
            logger.warning("Auto cleanup service is already running")
            return

        self.running = True
        self.cleanup_thread = threading.Thread(
            target=self._cleanup_loop, 
            daemon=True,
            name="AutoCleanupThread"
        )
        self.cleanup_thread.start()
        logger.info(f"Auto cleanup service started (retention: {self.retention_hours}h, interval: {self.cleanup_interval}s)")

    def stop(self) -> None:
        """Stop the auto cleanup service."""
        if not self.running:
            return

        self.running = False
        if self.cleanup_thread and self.cleanup_thread.is_alive():
            self.cleanup_thread.join(timeout=5)
        logger.info("Auto cleanup service stopped")

    def _cleanup_loop(self) -> None:
        """Main cleanup loop that runs in background thread."""
        logger.info("Auto cleanup loop started")
        
        while self.running:
            try:
                # Perform cleanup
                deleted_count = self.db_manager.cleanup_expired_records(self.retention_hours)
                
                if deleted_count > 0:
                    logger.info(f"Auto cleanup: deleted {deleted_count} expired records (older than {self.retention_hours}h)")
                else:
                    logger.debug("Auto cleanup: no expired records found")

                # Wait for next cleanup cycle
                self._wait_for_interval()

            except Exception as e:
                logger.error(f"Auto cleanup error: {e}")
                # Wait shorter interval on error to retry sooner
                self._wait_for_interval(300)  # 5 minutes

        logger.info("Auto cleanup loop ended")

    def _wait_for_interval(self, custom_interval: Optional[int] = None) -> None:
        """Wait for the specified interval, checking running status periodically."""
        interval = custom_interval or self.cleanup_interval
        check_interval = min(60, interval // 10)  # Check every minute or 1/10 of interval
        
        for _ in range(0, interval, check_interval):
            if not self.running:
                break
            time.sleep(check_interval)

    def get_status(self) -> dict:
        """Get current status of the cleanup service."""
        return {
            "running": self.running,
            "retention_hours": self.retention_hours,
            "cleanup_interval": self.cleanup_interval,
            "thread_alive": self.cleanup_thread.is_alive() if self.cleanup_thread else False
        }
