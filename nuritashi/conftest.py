"""
Pytest configuration and fixtures for Nuritashi API tests
"""

import pytest
import io
from PIL import Image
import numpy as np
from fastapi.testclient import TestClient
from api.server import app


@pytest.fixture
def client():
    """Create test client for FastAPI app"""
    return TestClient(app)


@pytest.fixture
def sample_image():
    """Create a sample test image"""
    # Create a simple test image (100x100, RGB)
    img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    image = Image.fromarray(img_array)
    
    # Convert to bytes
    img_bytes = io.BytesIO()
    image.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    return img_bytes.getvalue()


@pytest.fixture
def solid_color_image():
    """Create a solid color test image"""
    # Create a solid blue image (200x150)
    img_array = np.full((150, 200, 3), [0, 0, 255], dtype=np.uint8)
    image = Image.fromarray(img_array)
    
    # Convert to bytes
    img_bytes = io.BytesIO()
    image.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    return img_bytes.getvalue()


@pytest.fixture
def complex_image():
    """Create a complex test image with varied colors"""
    # Create a gradient image
    img_array = np.zeros((200, 300, 3), dtype=np.uint8)
    
    # Create horizontal gradient
    for x in range(300):
        img_array[:, x, 0] = int(255 * x / 300)  # Red gradient
        img_array[:, x, 1] = int(255 * (300 - x) / 300)  # Green gradient
        img_array[:, x, 2] = 128  # Blue constant
    
    image = Image.fromarray(img_array)
    
    # Convert to bytes
    img_bytes = io.BytesIO()
    image.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    return img_bytes.getvalue()


@pytest.fixture
def valid_aspect_ratios():
    """List of valid aspect ratio strings"""
    return ["16:9", "4:3", "1:1", "21:9", "3:2"]


@pytest.fixture
def invalid_aspect_ratios():
    """List of invalid aspect ratio strings"""
    return ["16", "16:9:3", "abc:def", "0:9", "16:0", "-1:9"]
