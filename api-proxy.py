"""
API Proxy for Nuritashi, Upconvert, and Detect Line and Point AI Services

This proxy forwards requests to nuritashi, upconvert, and detect-line-and-point-ai APIs with key-based authentication.
"""

import os
import httpx
import logging
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
PROXY_API_KEY = os.getenv("PROXY_API_KEY")
SERVICE_API_KEY = os.getenv("SERVICE_API_KEY")  # Shared API key for all services
NURITASHI_BASE_URL = os.getenv("NURITASHI_BASE_URL", "http://localhost:8000")
UPCONVERT_BASE_URL = os.getenv("UPCONVERT_BASE_URL", "http://localhost:8004")
DETECT_LINE_AND_POINT_AI_BASE_URL = os.getenv("DETECT_LINE_AND_POINT_AI_BASE_URL", "http://localhost:8006")

# Initialize FastAPI app
app = FastAPI(
    title="Image Processing API Proxy",
    description="Proxy for Nuritashi (aspect ratio adjustment), Upconvert (image upscaling), and Detect Line and Point AI services",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTTP client for forwarding requests
http_client: Optional[httpx.AsyncClient] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize HTTP client on startup"""
    global http_client
    logger.info("Starting API Proxy...")
    
    # Initialize HTTP client with timeout
    http_client = httpx.AsyncClient(timeout=30.0)
    logger.info("HTTP client initialized")
    
    yield
    
    # Cleanup
    if http_client:
        await http_client.aclose()
        http_client = None
    logger.info("API Proxy shutdown complete")

# API Key authentication
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def get_api_key(api_key: Optional[str] = Depends(api_key_header)) -> Optional[str]:
    """Validate API key if authentication is enabled."""
    if PROXY_API_KEY is None:
        return None  # No authentication required
    
    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="API key required. Please provide X-API-Key header."
        )
    
    if api_key != PROXY_API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )
    
    return api_key

@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "Image Processing API Proxy",
        "version": "1.0.0",
        "endpoints": {
            "nuritashi": "/nuritashi",
            "upconvert": "/upconvert",
            "detect_line_and_point_ai": "/detect-line-and-point-ai",
            "health": "/health",
            "nuritashi_health": "/nuritashi/health",
            "upconvert_health": "/upconvert/health",
            "detect_line_and_point_ai_health": "/detect-line-and-point-ai/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for the proxy."""
    return {
        "status": "healthy",
        "service": "api-proxy",
        "version": "1.0.0"
    }

@app.get("/nuritashi/health")
async def nuritashi_health_check():
    """Health check for nuritashi service."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{NURITASHI_BASE_URL}/health")
            return response.json()
    except Exception as e:
        logger.error(f"Failed to check nuritashi health: {e}")
        raise HTTPException(status_code=503, detail="Nuritashi service unavailable")

@app.get("/upconvert/health")
async def upconvert_health_check():
    """Health check for upconvert service."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{UPCONVERT_BASE_URL}/health")
            return response.json()
    except Exception as e:
        logger.error(f"Failed to check upconvert health: {e}")
        raise HTTPException(status_code=503, detail="Upconvert service unavailable")

@app.get("/detect-line-and-point-ai/health")
async def detect_line_and_point_ai_health_check():
    """Health check for Detect Line and Point AI service."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{DETECT_LINE_AND_POINT_AI_BASE_URL}/health")
            return response.json()
    except Exception as e:
        logger.error(f"Failed to check detect-line-and-point-ai health: {e}")
        raise HTTPException(status_code=503, detail="Detect Line and Point AI service unavailable")

async def forward_request(request: Request, target_url: str, proxy_api_key: Optional[str] = None):
    """
    Generic function to forward any HTTP request to a target service.
    
    Args:
        request: The incoming request
        target_url: The target service URL
        proxy_api_key: API key for the proxy authentication
    """
    try:
        # Get the raw request body
        body = await request.body()
        
        # Get headers and remove host-related headers
        headers = dict(request.headers)
        headers.pop("host", None)
        headers.pop("content-length", None)
        
        # Add shared service API key if provided (for internal usage)
        if SERVICE_API_KEY:
            headers["X-API-Key"] = SERVICE_API_KEY
        
        # Forward request to target service using shared http client
        global http_client
        if http_client is None:
            http_client = httpx.AsyncClient(timeout=30.0)

        response = await http_client.request(
            method=request.method,
            url=target_url,
            content=body,
            headers=headers,
            params=request.query_params
        )
        
        # Return the response as-is
        return JSONResponse(
            content=response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
            status_code=response.status_code,
            headers=dict(response.headers)
        )
            
    except httpx.RequestError as e:
        logger.error(f"Request error to target service: {e}")
        raise HTTPException(status_code=503, detail="Failed to connect to target service")
    except Exception as e:
        logger.error(f"Unexpected error in proxy: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.api_route("/nuritashi", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def proxy_nuritashi(
    request: Request,
    api_key: Optional[str] = Depends(get_api_key)
):
    """
    Proxy endpoint for nuritashi service.
    
    Forwards all HTTP methods to the nuritashi service.
    Uses shared SERVICE_API_KEY for internal service authentication.
    """
    return await forward_request(request, f"{NURITASHI_BASE_URL}/nuritashi", api_key)

@app.api_route("/upconvert", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def proxy_upconvert(
    request: Request,
    api_key: Optional[str] = Depends(get_api_key)
):
    """
    Proxy endpoint for upconvert service.
    
    Forwards all HTTP methods to the upconvert service.
    Uses shared SERVICE_API_KEY for internal service authentication.
    """
    return await forward_request(request, f"{UPCONVERT_BASE_URL}/upconvert", api_key)

@app.api_route("/detect-line-and-point-ai", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
async def proxy_detect_line_and_point_ai(
    request: Request,
    api_key: Optional[str] = Depends(get_api_key)
):
    """
    Proxy endpoint for Detect Line and Point AI service.
    
    Forwards all HTTP methods to the detect-line-and-point-ai service.
    Uses shared SERVICE_API_KEY for internal service authentication.
    """
    return await forward_request(request, f"{DETECT_LINE_AND_POINT_AI_BASE_URL}/detect-line-and-point-ai", api_key)

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True
    )

