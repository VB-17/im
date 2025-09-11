"""
Main entry point for UPCONVERT Worker

This module starts the FastAPI worker server.
"""

import uvicorn
import os
from api.worker import app
from dotenv import load_dotenv

import sys
from pathlib import Path

current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

if __name__ == "__main__":
  ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
  ENV_PATH = os.path.join(ROOT_DIR, ".env")
  load_dotenv(ENV_PATH)

  # Get configuration from environment variables
  host = os.getenv("UPCONVERT_WORKER_HOST", "0.0.0.0")
  port = int(os.getenv("UPCONVERT_WORKER_PORT", "8008"))
  reload = os.getenv("UPCONVERT_WORKER_RELOAD", "true").lower() == "true"
  
  print(f"Starting UPCONVERT Worker server...")
  print(f"Host: {host}")
  print(f"Port: {port}")
  print(f"Reload: {reload}")
  print(f"Image-retrieval API URL: {os.getenv('IMAGE_RETRIEVAL_API_URL', 'http://localhost:8006')}")
  print(f"GCS Bucket: {os.getenv('GCS_BUCKET_NAME', 'not_configured')}")
  print(f"Documentation: http://{host}:{port}/docs")
  
  uvicorn.run(
      "api.worker:app",
      host=host,
      port=port,
      reload=reload
  )
