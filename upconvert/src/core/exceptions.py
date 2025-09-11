"""Custom exception classes for the upscale API."""


class UpscaleException(Exception):
    """Base exception for all upscale-related errors."""
    
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class InvalidImageException(UpscaleException):
    """Raised when an invalid image is provided."""
    
    def __init__(self, message: str = "Invalid image provided"):
        super().__init__(message, status_code=400)


class UnsupportedFormatException(UpscaleException):
    """Raised when an unsupported image format is provided."""
    
    def __init__(self, message: str = "Unsupported file format"):
        super().__init__(message, status_code=415)


class FileSizeExceededException(UpscaleException):
    """Raised when file size exceeds the maximum limit."""
    
    def __init__(self, message: str = "File size exceeds maximum limit"):
        super().__init__(message, status_code=413)


class ProcessingException(UpscaleException):
    """Raised when image processing fails."""
    
    def __init__(self, message: str = "Failed to process image"):
        super().__init__(message, status_code=500)


class ModelLoadException(UpscaleException):
    """Raised when AI model fails to load."""
    
    def __init__(self, message: str = "Failed to load AI model"):
        super().__init__(message, status_code=500)