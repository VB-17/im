"""Pydantic models for API requests and responses."""

from typing import Optional, Literal
from pydantic import BaseModel, Field, validator


class ImageSize(BaseModel):
    """Image dimensions model."""
    width: int = Field(..., description="Image width in pixels")
    height: int = Field(..., description="Image height in pixels")
    
class ProcessJobRequest(BaseModel):
    image_path: str
    key: str
    scale: int


class UpscaleRequest(BaseModel):
    """Request model for upscaling parameters."""
    scale: float = Field(
        ...,
        ge=1,
        description="Upscaling factor (scale >= 1)"
    )


class UpscaleResponse(BaseModel):
    """Response model for upscaling results (async)."""
    upconvert_image_key: str = Field(..., description="Unique key for tracking upconvert processing job")
    
    class Config:
        json_schema_extra = {
            "example": {
                "upconvert_image_key": "20250825T123045Z_ab12cd34"
            }
        }


class ErrorResponse(BaseModel):
    """Error response model."""
    detail: str = Field(..., description="Error message")
    error_code: Optional[str] = Field(None, description="Error code")
    timestamp: Optional[str] = Field(None, description="Error timestamp")


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    models_loaded: bool = Field(..., description="Whether AI models are loaded")
    device: str = Field(..., description="Device being used (cuda/cpu)")


class ModelInfoResponse(BaseModel):
    """Model information response."""
    available_models: list[str] = Field(..., description="List of available models")
    current_model: str = Field(..., description="Currently loaded model")
    device: str = Field(..., description="Device being used")
    cuda_available: bool = Field(..., description="Whether CUDA is available")
    model_details: dict = Field(..., description="Detailed model information")