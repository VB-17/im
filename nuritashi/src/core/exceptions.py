"""
Custom exceptions for Nuritashi API
"""


class NuritashiException(Exception):
    """Base exception for Nuritashi API"""
    pass


class ImageProcessingError(NuritashiException):
    """Raised when image processing fails"""
    pass


class InvalidImageFormatError(NuritashiException):
    """Raised when image format is not supported"""
    pass


class InvalidAspectRatioError(NuritashiException):
    """Raised when aspect ratio format is invalid"""
    pass


class ImageTooLargeError(NuritashiException):
    """Raised when image dimensions exceed limits"""
    pass


class BackgroundProcessingError(NuritashiException):
    """Raised when background processing fails"""
    pass
