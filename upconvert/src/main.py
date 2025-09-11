#!/usr/bin/env python3
"""Main entry point for the Image Upscale AI API."""

import uvicorn
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add current directory to Python path since main.py is now in src/
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

if __name__ == "__main__":
    # Get configuration from environment variables
    ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    ENV_PATH = os.path.join(ROOT_DIR, ".env")
    load_dotenv(ENV_PATH)

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8004"))
    workers = int(os.getenv("WORKERS", "1"))
    reload = os.getenv("RELOAD", "true").lower() == "true"
    
    print(f"Starting Image Upscale AI API on {host}:{port}")
    print(f"Workers: {workers}, Reload: {reload}")
    print(f"API Documentation: http://{host}:{port}/docs")
    
    uvicorn.run(
        "api.server:app",
        host=host,
        port=port,
        workers=workers if not reload else 1,
        reload=reload,
        log_level="info"
    )
