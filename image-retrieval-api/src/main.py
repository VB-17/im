"""
Main entry point for Image Retrieval API

This module starts the FastAPI server and initializes the database and auto cleanup service.
"""

import uvicorn
import os
import logging
import signal
import sys
from typing import Optional
from api.server import app
from core.db_service import DatabaseManager
from core.auto_cleanup import AutoCleanupService
from dotenv import load_dotenv
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global cleanup service instance
cleanup_service: Optional[AutoCleanupService] = None

def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    logger.info(f"Received signal {signum}, shutting down...")
    if cleanup_service:
        cleanup_service.stop()
    sys.exit(0)

def main():
    """Main application entry point."""
    global cleanup_service
    
    ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    ENV_PATH = os.path.join(ROOT_DIR, ".env")
    load_dotenv(ENV_PATH)

    host = os.getenv("IMAGE_RETRIEVAL_HOST", "0.0.0.0")
    port = int(os.getenv("IMAGE_RETRIEVAL_PORT", "8006"))
    reload = True
    retention_hours = int(os.getenv("RETENTION_HOURS", "24"))

    db_host = os.getenv("POSTGRES_HOST", "localhost")
    db_port = int(os.getenv("POSTGRES_PORT", 5432))
    db_name = os.getenv("POSTGRES_DB", "image-retrieval")
    db_user = os.getenv("POSTGRES_USER")
    db_password = os.getenv("POSTGRES_PASSWORD")

    print(f"Starting Image Retrieval API server...")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Reload: {reload}")
    print(f"Database Name: {db_name}")
    print(f"Retention Hours: {retention_hours}")
    print(f"API Key Authentication: {'Enabled' if os.getenv('IMAGE_RETRIEVAL_API_KEY') else 'Disabled'}")
    print(f"Documentation: http://{host}:{port}/docs")

    required_vars = ["POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required environment variables: {missing_vars}")
        print(f"Error: Missing required environment variables: {missing_vars}")
        print("Please set the following environment variables:")
        for var in missing_vars:
            print(f"  - {var}")
        sys.exit(1)
    
    try:
        # Initialize database manager
        db_manager = DatabaseManager(
            db_host=db_host,
            db_port=db_port,
            db_name=db_name,
            db_user=db_user,
            db_password=db_password,
        )
        
        cleanup_service = AutoCleanupService(
            db_manager=db_manager,
            retention_hours=retention_hours
        )
        cleanup_service.start()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        uvicorn.run(
            "api.server:app",
            host=host,
            port=port,
            reload=reload
        )
        
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        if cleanup_service:
            cleanup_service.stop()
        sys.exit(1)
    finally:
        if cleanup_service:
            cleanup_service.stop()

if __name__ == "__main__":
    main()
