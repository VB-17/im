import numpy as np
from PIL import Image, ImageFilter
from typing import Tuple
import io

def calc_canvas_size_from_original(img: Image.Image, aspect: Tuple[int, int]) -> Tuple[int, int]:
    """
    Calculate the new canvas size needed to fit the image at the target aspect ratio.
    
    Args:
        img: Original PIL Image
        aspect: Target aspect ratio as (width, height) tuple
        
    Returns:
        Tuple of (width, height) for the new canvas
    """
    aw, ah = aspect
    w0, h0 = img.size
    src_ratio = w0 / h0
    dst_ratio = aw / ah
    
    if src_ratio > dst_ratio:
        # Image is wider than target - fix width, extend height
        W = w0
        H = int(round(W * ah / aw))
    else:
        # Image is taller than target - fix height, extend width
        H = h0
        W = int(round(H * aw / ah))
    
    return W, H

def sample_border_stats(img: Image.Image, border_px: int = 12):
    """
    Sample border pixels to calculate color statistics.
    
    Args:
        img: PIL Image to analyze
        border_px: Width of border to sample in pixels
        
    Returns:
        Tuple of (standard_deviation, mean_color)
    """
    arr = np.array(img.convert("RGB"))
    h, w, _ = arr.shape
    
    # Ensure border width is reasonable
    b = max(2, min(border_px, min(h, w) // 10))
    
    # Sample from all four borders
    top = arr[0:b, :, :]
    bottom = arr[h-b:h, :, :]
    left = arr[:, 0:b, :]
    right = arr[:, w-b:w, :]
    
    # Combine all border pixels
    border = np.concatenate([
        top.reshape(-1, 3), 
        bottom.reshape(-1, 3), 
        left.reshape(-1, 3), 
        right.reshape(-1, 3)
    ], axis=0)
    
    std = border.std(axis=0).mean()
    mean = tuple(border.mean(axis=0).astype(np.uint8).tolist())
    
    return float(std), mean

def classify_background_type(img: Image.Image, solid_std_thr: float = 12.0) -> str:
    """
    Classify whether the background is solid color or complex.
    
    Args:
        img: PIL Image to classify
        solid_std_thr: Threshold for considering background as solid color
        
    Returns:
        "solid" or "complex"
    """
    std, _ = sample_border_stats(img)
    
    if std < solid_std_thr:
        return "solid"
    return "complex"

def fill_solid_background(img: Image.Image, canvas_size: Tuple[int, int]) -> Image.Image:
    """
    Fill missing areas with solid background color.
    
    Args:
        img: Original image
        canvas_size: Target canvas size (width, height)
        
    Returns:
        New image with solid color fill
    """
    W, H = canvas_size
    _, mean_color = sample_border_stats(img)
    
    bg = Image.new("RGB", (W, H), mean_color)
    
    orig_w, orig_h = img.size
    x_offset = (W - orig_w) // 2
    y_offset = (H - orig_h) // 2
    
    if img.mode == 'RGBA':
        bg.paste(img, (x_offset, y_offset), img)
    else:
        bg.paste(img, (x_offset, y_offset))
    
    return bg

def fill_complex_background(img: Image.Image, canvas_size: Tuple[int, int]) -> Image.Image:
    """
    Fill missing areas for complex backgrounds by stretching the original image 
    and then placing the original image centered on top.
    
    Args:
        img: Original image
        canvas_size: Target canvas size (width, height)
        
    Returns:
        New image with stretched background and original image centered
    """
    W, H = canvas_size
    orig_w, orig_h = img.size
    
    stretched_bg = img.resize((W, H), Image.LANCZOS)
    
    x_offset = (W - orig_w) // 2
    y_offset = (H - orig_h) // 2
    
    if img.mode == 'RGBA':
        stretched_bg.paste(img, (x_offset, y_offset), img)
    else:
        stretched_bg.paste(img, (x_offset, y_offset))
    
    return stretched_bg

def adjust_aspect_ratio(img: Image.Image, target_aspect: Tuple[int, int], 
                       solid_std_threshold: float = 12.0) -> Image.Image:
    """
    Main function to adjust image aspect ratio by filling missing areas.
    
    Args:
        img: Original PIL Image
        target_aspect: Target aspect ratio as (width, height) tuple
        solid_std_threshold: Threshold for classifying background as solid
        
    Returns:
        Processed image with adjusted aspect ratio
    """
    # Calculate required canvas size
    canvas_size = calc_canvas_size_from_original(img, target_aspect)
    
    # Classify background type
    bg_type = classify_background_type(img, solid_std_threshold)
    
    print(f"Original size: {img.size}")
    print(f"Target canvas size: {canvas_size}")
    print(f"Background type: {bg_type}")
    
    # Apply appropriate fill technique
    if bg_type == "solid":
        result = fill_solid_background(img, canvas_size)
    else:
        result = fill_complex_background(img, canvas_size)
    
    return result

def process_image_file(input_path: str, output_path: str, 
                      target_aspect: Tuple[int, int]) -> None:
    """
    Process an image file and save the result.
    
    Args:
        input_path: Path to input image
        output_path: Path for output image
        target_aspect: Target aspect ratio as (width, height) tuple
    """
    try:
        # Load image
        img = Image.open(input_path)
        
        # Process image
        result = adjust_aspect_ratio(img, target_aspect)
        
        # Save result
        result.save(output_path, "PNG")
        print(f"Processed image saved to: {output_path}")
        
    except Exception as e:
        print(f"Error processing image: {e}")

# Example usage
if __name__ == "__main__":
    # Example: Process image for T-shirt printing (1:1 aspect ratio)
    input_image_path = "input_image.jpg"
    output_image_path = "output_image.png"
    
    # Common aspect ratios for different products:
    ASPECT_RATIOS = {
        "square": (1, 1),          # T-shirts, square prints
        "portrait": (3, 4),        # Portrait prints
        "landscape": (4, 3),       # Landscape prints
        "wide": (16, 9),           # Wide format
        "tall": (9, 16),           # Tall format
        "postcard": (4, 6),        # Postcard format
    }
    
    # Example usage for different print formats
    """
    # For T-shirt (square)
    process_image_file(input_image_path, "tshirt_output.png", ASPECT_RATIOS["square"])
    
    # For mug (portrait)
    process_image_file(input_image_path, "mug_output.png", ASPECT_RATIOS["portrait"])
    
    # For puzzle (landscape)
    process_image_file(input_image_path, "puzzle_output.png", ASPECT_RATIOS["landscape"])
    """
    
    # Test with in-memory processing
    def test_with_sample_image():
        """Create a test image and process it"""
        # Create a sample image with solid background
        test_img = Image.new("RGB", (400, 600), (255, 200, 200))  # Light red background
        
        # Add some content in the center
        from PIL import ImageDraw
        draw = ImageDraw.Draw(test_img)
        draw.rectangle([150, 250, 250, 350], fill=(0, 0, 255))  # Blue rectangle
        draw.text((180, 290), "TEST", fill=(255, 255, 255))
        
        # Process for square aspect ratio
        result = adjust_aspect_ratio(test_img, (1, 1))
        
        print(f"Test result size: {result.size}")
        return result
    
    # Uncomment to run test
    # test_result = test_with_sample_image()
    # test_result.save("test_output.png")
    
    
if __name__ == "__main__":
  import os
  path = os.getcwd()

  input_image_path = os.path.join(path, 'test/before-1.jpg')
  output_image_path = os.path.join(path, 'test/after-4.jpg')

  process_image_file(input_image_path, output_image_path, (1, 3))  