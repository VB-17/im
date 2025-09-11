# Nuritashi API

An API for automatically adjusting image aspect ratios by filling missing areas with background content. This service is designed for printing applications where user-uploaded images need to conform to specific aspect ratios required for different print products (T-shirts, mugs, jigsaw puzzles, etc.).

## Overview

When an image doesn't meet the aspect ratio required for printing, this API automatically fills the missing area by copying parts of the background, ensuring the final image maintains the required dimensions while preserving the original content.

**This API now operates asynchronously** - it returns a processing key immediately and processes the image in the background. Use the returned key to check processing status via the Image-retrieval API.

## Features

- **Asynchronous Processing**: Returns processing key immediately, processes image in background
- **Automatic Fill Direction Detection**: Determines whether to extend horizontally or vertically based on aspect ratio comparison
- **Background Classification**: Automatically classifies backgrounds as solid color or complex patterns
- **Smart Background Filling**: 
  - Solid backgrounds: Filled with average border color
  - Complex backgrounds: Extended using OpenCV-based techniques (with placeholder for future Stable Diffusion integration)
- **Multiple Processing Modes**: Support for auto, openCV, and GenerativeAI modes
- **GCS Integration**: Processed images are stored in Google Cloud Storage
- **Image-retrieval API Integration**: Seamless integration with result tracking system

## Background

The client offers a service that prints user-uploaded images onto items such as T-shirts and keychains. Printing has prescribed aspect ratios, but user images don't always satisfy those ratios. This API automatically processes user images so they conform to the aspect ratio required for printing.

## Algorithm Overview

```mermaid
flowchart TD
  A[Image INPUT] --> B{"Auto-detect fill direction (src ratio > target ratio?)"}
  B -->|Yes| C1[Fix width and determine canvas W×H]
  B -->|No| C2[Fix height and determine canvas W×H]
  C1 --> D{"Classify image type (border color variance = standard deviation)"}
  C2 --> D

  D -->|Low| E[Solid color: fill with average border color]
  D -->|High| F[Complex: naturalize background with OpenCV]

  E --> J[Place the original image at original size, centered]

  F --> J

  J --> K[Bleed-filled image OUTPUT PNG]
```

## Project Structure

```plain
nuritashi/
├── src/                        # Source code
│   ├── api/                    # FastAPI server implementation
│   │   └── server.py           # Endpoint definitions
│   │
│   ├── core/                   # Core modules
│   │   ├── __init__.py
│   │   ├── exceptions.py       # Custom exception classes
│   │   ├── image_loader.py     # Image loading and validation
│   │   └── aspect_ratio_processor.py  # Main processing logic
│   │
│   ├── schemas/                # Pydantic models
│   │   └── request.py          # Request/Response models
│   │
│   ├── utils/                  # Helper utilities
│   │   └── image_utils.py      # Image processing utilities
│   │
│   └── main.py                 # Application entry point
│
├── tests/                      # pytest test code
│   ├── test_aspect_ratio_processor.py
│   ├── test_image_loader.py
│   └── test_server.py
│
├── requirements.txt            # Dependencies
├── pytest.ini                 # pytest configuration
├── conftest.py                # pytest fixtures
└── README.md                  # This file
```

## Installation & Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the server

```bash
# Start in development mode
python src/main.py

# Or start directly with uvicorn
uvicorn src.api.server:app --host 0.0.0.0 --port 8005 --reload
```

The API will be available at `http://localhost:8005`

### 3. Configure API authentication (optional)

You can enable API authentication by setting the `NURITASHI_API_KEY` environment variable:

```bash
export NURITASHI_API_KEY="your-secret-key"
```

## API Endpoints

### POST `/nuritashi`

Main endpoint for adjusting image aspect ratios.

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | file | Yes | 入力画像ファイル（JPG, PNG, GIF, BMP） |
| `aspect_width` | int | Yes | 印刷要件の幅(ピクセルサイズ) |
| `aspect_height` | int | Yes | 印刷要件の高さ(ピクセルサイズ) |
| `mode` | string | No | 塗り足し手法の選択 (default="auto", "openCV", "GenerativeAI") |

#### Request Example

```bash
curl -X POST "http://localhost:8005/nuritashi" \
  -F "file=@your_image.jpg" \
  -F "aspect_width=1920" \
  -F "aspect_height=1080" \
  -F "mode=auto"
```

#### Response Example

```json
{
  "nuritashi_image_key": "20250825T123045Z_ab12cd34"
}
```

### GET `/health`

Health check endpoint

**Response:**
```json
{
  "status": "healthy",
  "service": "nuritashi-api",
  "version": "1.0.0"
}
```

## Processing Flow

### Asynchronous Processing

1. **Submit Request**: Client uploads image with target dimensions
2. **Immediate Response**: API returns `nuritashi_image_key` immediately
3. **Background Processing**: Image is processed asynchronously
4. **Status Tracking**: Use the key to check status via Image-retrieval API
5. **Result Retrieval**: Download processed image when complete

### Integration with Image-retrieval API

After receiving the `nuritashi_image_key`, use it to check processing status:

```bash
# Check processing status
curl -X POST "http://localhost:8006/take-result" \
  -F "key=20250825T123045Z_ab12cd34"
```

**Response when processing:**
```json
{
  "status": "processing",
  "image_url": null,
  "metadata": {
    "processing_mode": "auto",
    "original_filename": "image.jpg"
  },
  "created_at": "2025-01-25T12:30:45Z",
  "updated_at": "2025-01-25T12:30:45Z"
}
```

**Response when completed:**
```json
{
  "status": "completed",
  "image_url": "gs://your-bucket/nuritashi/20250825T123045Z_ab12cd34_processed.jpg",
  "metadata": {
    "original_size": [800, 600],
    "target_size": [1920, 1080],
    "processing_time_ms": 150.5,
    "processing_mode": "auto"
  },
  "created_at": "2025-01-25T12:30:45Z",
  "updated_at": "2025-01-25T12:31:15Z"
}
```

## Metadata Structure

### Processing Status (初期状態)

| Field | Type | Description |
|-------|------|-------------|
| `processing_mode` | string | 処理モード ("auto", "openCV", "GenerativeAI") |
| `original_filename` | string | 元のファイル名 |

### Completed Status (完了時)

| Field | Type | Description |
|-------|------|-------------|
| `original_size` | array | 元画像のサイズ [width, height] |
| `target_size` | array | 目標サイズ [width, height] |
| `processing_time_ms` | number | 処理時間（ミリ秒） |
| `processing_mode` | string | 実際に使用された処理モード |

### Metadata Examples

#### Processing Mode: `auto` (JPEG input)
```json
{
  "original_size": [800, 600],
  "target_size": [1920, 1080],
  "processing_time_ms": 150.5,
  "processing_mode": "auto"
}
```

#### Processing Mode: `openCV` (PNG input)
```json
{
  "original_size": [800, 600],
  "target_size": [1920, 1080],
  "processing_time_ms": 120.3,
  "processing_mode": "openCV"
}
```

#### Processing Mode: `GenerativeAI` (BMP input)
```json
{
  "original_size": [800, 600],
  "target_size": [1920, 1080],
  "processing_time_ms": 250.7,
  "processing_mode": "GenerativeAI"
}
```

## Output Format

The API preserves the original image format for the processed output:

| Input Format | Output Format | File Extension |
|--------------|---------------|----------------|
| JPEG/JPG | JPEG | `.jpg` |
| PNG | PNG | `.png` |
| BMP | BMP | `.bmp` |
| TIFF | TIFF | `.tiff` |
| WEBP | WEBP | `.webp` |

**Benefits:**
- **File Size Optimization**: JPEG inputs remain compressed, reducing storage costs
- **Quality Preservation**: PNG inputs maintain lossless quality
- **Format Consistency**: Users receive output in the same format they provided

## Algorithm Details

### Target Dimensions Processing

The algorithm uses the specified target dimensions directly as the canvas size:

```python
def calc_canvas_size_from_target_dimensions(target_width: int, target_height: int) -> Tuple[int, int]:
    """Use the specified target dimensions directly as canvas size."""
    return target_width, target_height
```

### Fill Direction Determination

The fill direction is determined by comparing the original image size with the target size:

```python
# Fill direction logic
if target_width > original_width:
    fill_direction = "horizontal"  # Extend horizontally
else:
    fill_direction = "vertical"    # Extend vertically
```

### Background Classification

The system analyzes border pixels to classify backgrounds based on the processing mode:

#### Mode: `auto`
```python
def classify_background_type(img: Image.Image):
    std_dev, _ = sample_border_stats(img)
    if std_dev < solid_std_threshold:
        return "solid"    # Fill with average border color
    else:
        return "complex"  # Use OpenCV-based extension
```

#### Mode: `openCV`
```python
# Force solid background processing
background_type = "solid"
```

#### Mode: `GenerativeAI`
```python
# Force complex background processing
background_type = "complex"
```

- **Solid backgrounds**: Low standard deviation (< 12.0) → Fill with average border color
- **Complex backgrounds**: High standard deviation (≥ 12.0) → Use OpenCV-based extension

### Fill Techniques

#### Solid Color Fill
For uniform backgrounds, the missing areas are filled with the average color of the border pixels, and the original image is centered on the new canvas.

#### Complex Background Fill
For varied backgrounds, the system uses OpenCV's border replication techniques. This is a placeholder for future Stable Diffusion integration for more sophisticated background generation.

## Testing

### Running tests

```bash
# Run all tests
pytest

# Run a specific test file
pytest tests/test_aspect_ratio_processor.py

# Run with detailed output
pytest -v

# Run with coverage
pytest --cov=src
```

### Test coverage

```bash
pytest --cov=src tests/
```

## Usage Examples

### Python

```python
import requests
import time

# Submit processing request
with open('image.png', 'rb') as f:
    files = {'file': f}
    data = {
        'aspect_width': 1920,
        'aspect_height': 1080,
        'mode': 'auto'
    }
    response = requests.post('http://localhost:8005/nuritashi', files=files, data=data)
    result = response.json()
    key = result['nuritashi_image_key']
    print(f"Processing key: {key}")

# Check processing status
def check_status(key, max_attempts=30, interval=2):
    for attempt in range(max_attempts):
        response = requests.post(
            'http://localhost:8006/take-result',
            data={'key': key}
        )
        result = response.json()
        
        if result['status'] == 'completed':
            print(f"Processing completed! Image URL: {result['image_url']}")
            return result
        elif result['status'] == 'error':
            print(f"Processing failed: {result.get('metadata', {}).get('error', 'Unknown error')}")
            return None
        
        print(f"Processing... (attempt {attempt + 1}/{max_attempts})")
        time.sleep(interval)
    
    print("Processing timeout")
    return None

# Check status
check_status(key)
```

### cURL

```bash
# Submit processing request
curl -X POST \
  -F "file=@/path/to/image.png" \
  -F "aspect_width=1920" \
  -F "aspect_height=1080" \
  -F "mode=auto" \
  http://localhost:8005/nuritashi

# Response: {"nuritashi_image_key": "20250825T123045Z_ab12cd34"}

# Check processing status
curl -X POST \
  -F "key=20250825T123045Z_ab12cd34" \
  http://localhost:8006/take-result

# With API authentication
curl -X POST \
  -H "X-API-Key: your-secret-key" \
  -F "file=@/path/to/image.png" \
  -F "aspect_width=1920" \
  -F "aspect_height=1080" \
  http://localhost:8005/nuritashi
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NURITASHI_API_KEY` | API authentication key | None (authentication disabled) |
| `NURITASHI_HOST` | Server host | 0.0.0.0 |
| `NURITASHI_PORT` | Server port | 8005 |
| `NURITASHI_RELOAD` | Enable auto-reload | true |
| `GCS_BUCKET_NAME` | Google Cloud Storage bucket name | Required |
| `GCP_PROJECT_ID` | Google Cloud Project ID | Required |
| `IMAGE_RETRIEVAL_API_URL` | Image-retrieval API URL | http://localhost:8006 |
| `IMAGE_RETRIEVAL_API_KEY` | Image-retrieval API key | None |

### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `aspect_width` | int | Yes | 印刷要件の幅(ピクセルサイズ) |
| `aspect_height` | int | Yes | 印刷要件の高さ(ピクセルサイズ) |
| `mode` | string | No | 塗り足し手法の選択 (default="auto") |

#### Processing Modes

| Mode | Description | Background Processing |
|------|-------------|----------------------|
| `auto` | 自動判定 | 背景タイプを自動分類して最適な手法を選択 |
| `openCV` | 強制単色塗り足し | 必ず単色背景として処理（平均色で塗り足し） |
| `GenerativeAI` | 強制複雑塗り足し | 必ず複雑背景として処理（OpenCV境界複製） |

## Error Handling

The API provides detailed error responses for various failure scenarios:

- **400 Bad Request**: Invalid parameters or image format
- **401 Unauthorized**: Missing or invalid API key (if authentication enabled)
- **422 Validation Error**: Request validation failures
- **500 Internal Server Error**: Unexpected processing errors

## Limitations

| Limitation | Description |
|------------|-------------|
| **Supported formats** | JPG, PNG, GIF, BMP, TIFF, WEBP |
| **Output format** | Preserves original format (JPEG→JPEG, PNG→PNG, etc.) |
| **Maximum file size** | 10MB |
| **Image dimensions** | 10x10 to 10000x10000 pixels |
| **Target dimensions** | 1x1 to 10000x10000 pixels |
| **Complex background processing** | Currently uses basic OpenCV techniques (GenerativeAI integration planned) |
| **Asynchronous processing** | Results are not immediately available; use polling to check status |
| **Processing modes** | `GenerativeAI` mode currently uses OpenCV fallback |

## Future Enhancements

- **GenerativeAI Integration**: Advanced background generation for complex images
- **Batch Processing**: Support for multiple images in a single request
- **Custom Fill Patterns**: User-defined background patterns
- **Quality Metrics**: Automatic quality assessment of processed images
- **Real-time Status Updates**: WebSocket support for real-time processing status

## Dependencies

- **FastAPI**: Web framework
- **Pillow**: Image processing
- **OpenCV**: Computer vision operations
- **NumPy**: Numerical computations
- **Pydantic**: Data validation
- **pytest**: Testing framework
- **requests**: HTTP client for Image-retrieval API integration
- **google-cloud-storage**: Google Cloud Storage integration

## Support

For issues and questions:
- Check API documentation at `/docs` when running the server
- Review test files for usage examples
- Open an issue on the repository
