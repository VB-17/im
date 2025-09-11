"""
Pydantic schemas for Nuritashi API requests and responses
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, Tuple, Dict, Any
from enum import Enum



class BackgroundType(str, Enum):
    """Background classification types"""
    SOLID = "solid"
    COMPLEX = "complex"


class FillDirection(str, Enum):
    """Fill direction types"""
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class AspectRatioAdjustmentRequest(BaseModel):
    """Request model for aspect ratio adjustment"""
    
    # Note: file parameter will be handled separately in FastAPI endpoint
    aspect_width: int = Field(
        ..., 
        description="印刷要件の幅(ピクセルサイズ)",
        example=1920,
        gt=0
    )
    aspect_height: int = Field(
        ..., 
        description="印刷要件の高さ(ピクセルサイズ)",
        example=1080,
        gt=0
    )
    mode: Optional[str] = Field(
        default="auto",
        description="塗り足し手法の選択",
        pattern="^(auto|openCV|GenerativeAI)$"
    )
    
class ProcessJobRequest(BaseModel):
    image_path: str
    key: str
    aspect_width: int
    aspect_height: int
    mode: Optional[str] = "auto"
    direction: Optional[str] = "center"



class AspectRatioAdjustmentResponse(BaseModel):
    """Response model for aspect ratio adjustment (async)"""
    
    nuritashi_image_key: str = Field(description="塗り足しをした画像がアップロードされたURLに対応したKey")
    
    class Config:
        schema_extra = {
            "example": {
                "nuritashi_image_key": "20250825T123045Z_ab12cd34"
            }
        }


class HealthResponse(BaseModel):
    """Health check response model"""
    
    status: str = Field(description="Service status")
    service: str = Field(description="Service name")
    version: Optional[str] = Field(description="API version")
    
    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "service": "nuritashi-api",
                "version": "1.0.0"
            }
        }
    
class ErrorResponse(BaseModel):
    """Error response model"""
    
    error: str = Field(description="Error type")
    message: str = Field(description="Error message")
    details: Optional[Dict[str, Any]] = Field(description="Additional error details")
    
    class Config:
        schema_extra = {
            "example": {
                "error": "InvalidImageFormatError",
                "message": "Unsupported image format: GIF. Supported formats: PNG, JPEG, JPG, BMP, TIFF, WEBP",
                "details": {
                    "supported_formats": ["PNG", "JPEG", "JPG", "BMP", "TIFF", "WEBP"]
                }
            }
        }

class Mode(str, Enum):
    AUTO = "auto"
    OPENCV = "openCV"
    GENERATIVE_AI = "GenerativeAI"

class Direction(str, Enum):
    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"

