#!/usr/bin/env python3
"""Example usage of the Image Upscale AI API with Flux ControlNet."""

import requests
import time
from pathlib import Path

# API endpoint
API_URL = "http://localhost:8004"

def test_health():
    """Test API health."""
    response = requests.get(f"{API_URL}/health")
    print("Health Check:", response.json())
    return response.status_code == 200

def test_models():
    """Get available models."""
    response = requests.get(f"{API_URL}/models")
    print("Available Models:", response.json())
    return response.json()

def upscale_with_flux_controlnet(image_path: str, output_info: bool = True):
    """Upscale image using Flux ControlNet."""
    print(f"\n🔄 Upscaling with Flux ControlNet: {image_path}")
    
    with open(image_path, 'rb') as f:
        files = {'file': f}
        data = {'scale': 2.0}
        
        start_time = time.time()
        response = requests.post(f"{API_URL}/upconvert", files=files, data=data)
        end_time = time.time()
    
    if response.status_code == 200:
        result = response.json()
        if output_info:
            print(f"✅ Success!")
            print(f"   Processing key: {result['upconvert_image_key']}")
            print(f"   Total time: {end_time - start_time:.2f}s")
            print(f"   Use this key to check processing status via Image-retrieval API")
        return result
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"   {response.text}")
        return None



def download_image(download_url: str, output_path: str):
    """Download upscaled image."""
    response = requests.get(f"{API_URL}{download_url}")
    if response.status_code == 200:
        with open(output_path, 'wb') as f:
            f.write(response.content)
        print(f"📥 Downloaded to: {output_path}")
        return True
    else:
        print(f"❌ Download failed: {response.status_code}")
        return False

def main():
    """Main example function."""
    print("🚀 Image Upscale AI API Example")
    print("=" * 50)
    
    # Test health
    if not test_health():
        print("❌ API is not healthy. Make sure the server is running.")
        return
    
    # Get model info
    models = test_models()
    
    # Example image path (you can change this)
    example_image = "hello.jpg"
    
    if not Path(example_image).exists():
        print(f"❌ Example image '{example_image}' not found.")
        print("   Please provide a valid image file path.")
        return
    
    # Test Flux ControlNet upscaling
    flux_result = upscale_with_flux_controlnet(example_image)
    if flux_result:
        print("   Note: Processing is asynchronous. Use the key to check status.")
    
    print("\n🎉 Example completed!")
    print("   Check the generated image for quality.")

if __name__ == "__main__":
    main()
