# Image Upconvert AI
An API that upconverts images using Flux ControlNet for high-resolution output.

**This API now operates asynchronously** - it returns a processing key immediately and processes the image in the background. Use the returned key to check processing status via the Image-retrieval API.

---

## 📦 Project Structure
```plain
upconvert/
├── docs/                       # Documentation
│   └── class_diagram.md
│
├── src/                        # Source code
│   ├── api/                    # FastAPI server implementation
│   │   └── server.py           # Endpoint definitions
│   │
│   ├── core/                   # Core modules
│   │   ├── __init__.py
│   │   ├── exceptions.py       # Common exception classes
│   │   ├── image_loader.py     # Image loading utilities
│   │   ├── upscaler.py         # Flux ControlNet upscaling
│   │   ├── key_generator.py    # Unique key generation
│   │   ├── image_retrieval_client.py  # Image-retrieval API client
│   │   ├── background_processor.py    # Background processing
│   │   └── gcs_service.py      # Google Cloud Storage service
│   │
│   ├── schemas/                # Pydantic models
│   │   └── request.py          # Request/Response models
│   │
│   ├── utils/                  # Helper utilities
│   │   ├── __init__.py
│   │   └── image_utils.py      # Image preprocessing/analysis utilities
│   │
│   └── main.py                 # Application entry point
│
├── tests/                      # pytest test code
│   ├── test_image_loader.py
│   ├── test_upscaler.py
│   ├── test_server.py
│   ├── test_background_processor.py
│   ├── test_image_retrieval_client.py
│   └── test_gcs_service.py
│
├── pytest.ini                  # pytest config
├── requirements.txt            # Dependencies
└── README.md                   # This file
```

---

## 🌐 API Specification

### Endpoint
- Method: **POST**
- Path: `/upconvert`
- Description: Upload an image and upconvert it using Flux ControlNet for high-resolution output (async processing).

### Processing Flow
1. **Immediate Response**: API returns `upconvert_image_key` immediately
2. **Background Processing**: Image upconversion happens asynchronously
3. **Status Tracking**: Use the key to check status via Image-retrieval API
4. **Result Access**: Access processed images through Image-retrieval API

### Parameters
| Name      | Type             | Required | Description                                    |
|-----------|------------------|----------|------------------------------------------------|
| `file`    | form-data (file) | Yes      | Input image file (e.g., .png / .jpg / .jpeg)   |
| `scale`   | form-data (float)| Yes      | Upscaling factor (scale >= 1)                  |


### Response Fields Explanation

| Field | Type | Description |
|-------|------|-------------|
| `upconvert_image_key` | string | Unique key for tracking upconvert processing job |

## ✅ Response Example (200 OK)
```json
{
  "upconvert_image_key": "20250825T123045Z_ab12cd34"
}
```

### Error Responses

#### 400 Bad Request
```json
{
  "detail": "Invalid scale factor. Must be 2, 3, or 4."
}
```

#### 413 Payload Too Large
```json
{
  "detail": "File size exceeds maximum limit of 100MB."
}
```

#### 415 Unsupported Media Type
```json
{
  "detail": "Unsupported file format. Supported formats: png, jpg, jpeg"
}
```

#### 500 Internal Server Error
```json
{
  "detail": "Failed to process image. Please try again."
}
```

---

## 🔒 API Key Authentication (Optional)
If the environment variable `UPSCALE_AI_API_KEY` is set, all endpoints require the header `X-API-Key` to match the configured value. If the environment variable is not set, authentication is disabled and requests work without the header.

- Example (macOS/Linux):
  ```bash
  export UPSCALE_AI_API_KEY="your-secret-key"
  cd src
  python main.py
  ```

- Request example (curl):
  ```bash
  curl -X POST \
    -H "X-API-Key: your-secret-key" \
    -F "scale=2.0" \
    -F "file=@/path/to/image.png" \
    http://localhost:8004/upconvert
  ```

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.8+
- CUDA-compatible GPU (recommended for faster processing)
- At least 4GB RAM

### Installation
```bash
# Clone the repository
git clone <repository-url>
cd upconvert

# Install dependencies
pip install -r requirements.txt

# Install Real-ESRGAN
pip install realesrgan

# For GPU support (optional but recommended)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Running the API
```bash
# Development mode (using main.py)
cd src
python main.py

# Or using uvicorn directly
uvicorn api.server:app --reload --host 0.0.0.0 --port 8004

# Production mode
uvicorn api.server:app --host 0.0.0.0 --port 8004 --workers 4
```

---

## 🔧 Configuration

### Environment Variables
- `UPSCALE_AI_API_KEY`: API key for authentication (optional)
- `UPSCALE_MAX_FILE_SIZE`: Maximum file size in MB (default: `100`)
- `UPSCALE_SUPPORTED_FORMATS`: Comma-separated list of supported formats (default: `png,jpg,jpeg`)
- `GCS_BUCKET_NAME`: Google Cloud Storage bucket name (required for image storage)
- `GCP_PROJECT_ID`: Google Cloud Project ID (required for GCS)
- `IMAGE_RETRIEVAL_API_URL`: Image-retrieval API URL (default: `http://localhost:8001`)
- `HOST`: Server host (default: `0.0.0.0`)
- `PORT`: Server port (default: `8004`)
- `WORKERS`: Number of workers (default: `1`)
- `RELOAD`: Enable auto-reload in development (default: `false`)

### Model
- Uses Flux ControlNet for high-quality image upconversion

---



---

## 🧪 Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_upscaler.py

# Run with coverage
pytest --cov=src tests/
```

---

## 📝 Usage Examples

### Python Client
```python
import requests

# Upload and upconvert image
with open('input_image.jpg', 'rb') as f:
    files = {'file': f}
    data = {'scale': 2.0}
    response = requests.post('http://localhost:8004/upconvert', files=files, data=data)
    
result = response.json()
print(f"Processing key: {result['upconvert_image_key']}")
print("Use this key to check processing status via Image-retrieval API")
```

### JavaScript/Node.js Client
```javascript
const FormData = require('form-data');
const fs = require('fs');

const form = new FormData();
form.append('file', fs.createReadStream('input_image.jpg'));
form.append('scale', '2.0');

fetch('http://localhost:8004/upconvert', {
  method: 'POST',
  body: form
})
.then(response => response.json())
.then(data => {
  console.log('Processing key:', data.upconvert_image_key);
  console.log('Use this key to check processing status via Image-retrieval API');
});
```

---

## 🔍 API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8004/docs
- **ReDoc**: http://localhost:8004/redoc

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

---

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Check the documentation at `/docs` endpoint
- Review the test files for usage examples 