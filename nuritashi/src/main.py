"""
Main entry point for Nuritashi API

This module starts the FastAPI server.
"""

import uvicorn
import os
from api.server import app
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
    host = os.getenv("NURITASHI_HOST", "0.0.0.0")
    port = int(os.getenv("NURITASHI_PORT", "8005"))
    reload = os.getenv("NURITASHI_RELOAD", "true").lower() == "true"
    
    print(f"Starting Nuritashi API server...")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Reload: {reload}")
    print(f"API Key Authentication: {'Enabled' if os.getenv('NURITASHI_API_KEY') else 'Disabled'}")
    print(f"Image-retrieval API URL: {os.getenv('IMAGE_RETRIEVAL_API_URL', 'http://localhost:8006')}")
    print(f"GCS Bucket: {os.getenv('GCS_BUCKET_NAME', 'not_configured')}")
    print(f"Documentation: http://{host}:{port}/docs")
    
    uvicorn.run(
        "api.server:app",
        host=host,
        port=port,
        reload=reload
    )
