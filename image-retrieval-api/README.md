# Image Retrieval API

A key-based image retrieval API for managing and accessing processed images from various AI services. This API provides a centralized system for storing, retrieving, and managing processing results with automatic cleanup and multi-threading support.

## Overview

The Image Retrieval API serves as the central hub for accessing processed images and metadata from the Image Magic ecosystem. It provides key-based retrieval of processing results, automatic cleanup of expired records, and seamless integration with Google Cloud Storage.

This API is designed to work with AI services (like Nuritashi) that process images asynchronously. The typical flow is:

1. **AI Service** creates a job and returns a key immediately
2. **Background Processing** happens in the AI service
3. **Client** polls the Image Retrieval API using the key to get results

## Features

- **Key-based Retrieval**: Access processing results using unique keys
- **Asynchronous Processing**: Works with AI services for background processing
- **Multi-threading Support**: Handles concurrent requests efficiently
- **Automatic Cleanup**: 24-hour retention policy with background cleanup
- **Cloud Storage Integration**: Google Cloud Storage for image storage
- **Status Management**: Track processing status (processing, completed, error)
- **Metadata Storage**: Store and retrieve processing metadata
- **Health Monitoring**: Comprehensive health checks for all components
- **RESTful API**: Clean, well-documented REST endpoints
- **Cloud Run Ready**: Designed for deployment on Google Cloud Run

## Architecture

```mermaid
graph TD
    Client[クライアント] --> AI[AI Service<br/>Nuritashi等]
    AI --> ImageRetrieval[Image Retrieval API]
    ImageRetrieval --> CloudSQL[(Cloud SQL)]
    AI --> GCS[Google Cloud Storage]
    AI --> |結果更新| ImageRetrieval
    Client --> |キーで結果取得| ImageRetrieval
    
    subgraph "Cloud Run Services"
        AI
        ImageRetrieval
    end
    
    subgraph "Storage & Database"
        CloudSQL
        GCS
    end
```

## Project Structure

```plain
image-retrieval-api/
├── src/                        # Source code
│   ├── api/                    # FastAPI server implementation
│   │   └── server.py           # Endpoint definitions
│   │
│   ├── core/                   # Core modules
│   │   ├── __init__.py
│   │   ├── retrieval_service.py # Main business logic
│   │   └── storage_service.py   # Storage abstraction layer
│   │
│   ├── models/                 # Database models
│   │   ├── __init__.py
│   │   └── database.py         # SQLAlchemy models and DB manager
│   │
│   ├── schemas/                # Pydantic models
│   │   └── request.py          # Request/Response models
│   │
│   ├── utils/                  # Helper utilities
│   │   └── __init__.py
│   │
│   └── main.py                 # Application entry point
│
├── tests/                      # pytest test code
│   ├── test_retrieval_service.py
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

### 2. Configure environment variables

```bash
# Database Configuration
export CLOUD_SQL_INSTANCE_CONNECTION_NAME="project:region:instance"
export CLOUD_SQL_DATABASE_NAME="image_retrieval_db"
export CLOUD_SQL_USER="your-username"
export CLOUD_SQL_PASSWORD="your-password"

# API Configuration
export IMAGE_RETRIEVAL_HOST="0.0.0.0"
export IMAGE_RETRIEVAL_PORT="8006"
export IMAGE_RETRIEVAL_API_KEY="your-secret-key"  # optional

# Cleanup Configuration
export RETENTION_HOURS="24"  # hours to retain records
```

### 3. Start the server

```bash
# Start in development mode (with auto-reload enabled)
python -m src.main

# Or start directly with uvicorn
uvicorn src.api.server:app --host 0.0.0.0 --port 8006 --reload
```

The API will be available at `http://localhost:8006`

**Note:** Auto-reload is enabled by default for development. The server will automatically restart when code changes are detected.

## API Endpoints

### GET `/health`

Health check endpoint.

#### Response

```json
{
  "status": "healthy",
  "service": "image-retrieval-api",
  "version": "1.0.0",
  "database_status": "connected",
  "storage_status": "not_applicable"
}
```

### POST `/take-result`

Retrieve processing result by key.

#### Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `key` | string | Yes | Key corresponding to each process |

#### Response

| Field | Type | Description |
|-------|------|-------------|
| `status` | string | Processing status: `processing` / `completed` / `error` |
| `image_url` | string | URL of the processed image result |
| `metadata` | object | Metadata corresponding to each process |
| `created_at` | string | Timestamp when the record was created |
| `updated_at` | string | Timestamp when the record was last updated |

#### Example Request

```bash
curl -X POST "http://localhost:8006/take-result" \
  -F "key=20250825T123045Z_ab12cd34"
```

#### Example Response

```json
{
  "status": "completed",
  "image_url": "gs://your-bucket/20250825T123045Z_ab12cd34_processed.png",
  "metadata": {
    "background_type": "solid",
    "fill_direction": "horizontal",
    "processing_time_ms": 150.5
  },
  "created_at": "2025-01-25T12:30:45Z",
  "updated_at": "2025-01-25T12:31:15Z"
}
```

### POST `/create-result`

Create a new processing result record.

#### Request Body

```json
{
  "key": "20250825T123045Z_ab12cd34",
  "status": "processing",
  "image_url": null,
  "metadata": {
    "service": "nuritashi",
    "aspect_ratio": "16:9"
  }
}
```

### PUT `/update-result/{key}`

Update an existing processing result record.

#### Request Body

```json
{
  "status": "completed",
  "image_url": "gs://your-bucket/processed.png",
  "metadata": {
    "background_type": "solid",
    "fill_direction": "horizontal",
    "processing_time_ms": 150.5
  }
}
```

### DELETE `/delete-result/{key}`

Delete a processing result record.

### GET `/stats`

Get database statistics.

#### Response

```json
{
  "total_records": 150,
  "processing": 5,
  "completed": 140,
  "error": 5
}
```

## Database Schema

### ProcessingResult Table

| Field | Type | Description |
|-------|------|-------------|
| `key` | string | Primary key - unique identifier for each processing job |
| `status` | string | Processing status: `processing`, `completed`, `error` |
| `image_url` | text | URL(s) of processed images (JSON format for multiple images) |
| `meta_data` | json | Metadata corresponding to each process |
| `created_at` | datetime | Timestamp when the record was created |
| `updated_at` | datetime | Timestamp when the record was last updated |

## Processing Flow

### 1. Job Creation (Synchronous)

```mermaid
sequenceDiagram
    participant C as Client
    participant AI as AI Service
    participant I as Image Retrieval API
    participant DB as Cloud SQL

    C->>AI: 画像処理リクエスト
    AI->>I: ジョブ作成
    I->>DB: レコード作成 (status: processing)
    I->>AI: キー返却
    AI->>C: キー返却 (即座に)
```

- User sends processing request to AI service (Nuritashi, etc.)
- AI service creates record in Image Retrieval API
- Unique key is returned to the user immediately
- Status is set to `processing`

### 2. Background Processing (Asynchronous)

```mermaid
sequenceDiagram
    participant AI as AI Service
    participant GCS as Google Cloud Storage
    participant I as Image Retrieval API
    participant DB as Cloud SQL

    AI->>AI: 画像処理実行
    AI->>GCS: 結果保存
    AI->>I: 結果更新
    I->>DB: ステータス更新 (status: completed)
```

- AI service processes images in the background
- Results are stored in Google Cloud Storage
- Database records are updated with results and image URLs

### 3. Result Retrieval

```mermaid
sequenceDiagram
    participant C as Client
    participant I as Image Retrieval API
    participant DB as Cloud SQL

    C->>I: キーで結果取得
    I->>DB: ステータス確認
    I->>C: 結果返却
```

- Users retrieve results using the provided keys
- API returns processing status and image URLs
- Direct image download is available

### 4. Automatic Cleanup

- Background thread runs cleanup every hour
- Records older than 24 hours are automatically deleted
- Configurable retention period via `RETENTION_HOURS` environment variable
- Graceful shutdown with cleanup service termination

## Storage Backend

### Google Cloud Storage

- Scalable cloud storage
- Global CDN access
- Enterprise-grade reliability
- Direct integration with Cloud SQL

## Error Handling

### Common Error Responses

| Status Code | Error Type | Description |
|-------------|------------|-------------|
| `400 Bad Request` | Validation Error | Invalid request parameters |
| `401 Unauthorized` | Auth Error | Invalid or missing API key |
| `404 Not Found` | Key Not Found | Processing result not found |
| `500 Internal Server Error` | Server Error | Internal processing error |

### Example Error Response

```json
{
  "error": "KeyNotFoundError",
  "message": "Processing result with key 'invalid_key' not found",
  "details": {
    "key": "invalid_key",
    "suggestion": "Please check the key and try again"
  }
}
```

## Testing

### Running tests

```bash
# Run all tests
pytest

# Run a specific test file
pytest tests/test_retrieval_service.py

# Run with detailed output
pytest -v

# Run with coverage
pytest --cov=src
```

### Test coverage

```bash
pytest --cov=src tests/
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CLOUD_SQL_INSTANCE_CONNECTION_NAME` | Cloud SQL instance connection name | Required |
| `CLOUD_SQL_DATABASE_NAME` | Cloud SQL database name | Required |
| `CLOUD_SQL_USER` | Cloud SQL username | Required |
| `CLOUD_SQL_PASSWORD` | Cloud SQL password | Required |
| `IMAGE_RETRIEVAL_HOST` | Server host | `0.0.0.0` |
| `IMAGE_RETRIEVAL_PORT` | Server port | `8006` |
| `IMAGE_RETRIEVAL_API_KEY` | API authentication key | None (authentication disabled) |
| `RETENTION_HOURS` | Record retention period for auto cleanup | `24` |
| `DATABASE_ECHO` | Enable SQL logging | `false` |

### Database Configuration

#### Cloud SQL (PostgreSQL)
```bash
export CLOUD_SQL_INSTANCE_CONNECTION_NAME="project:region:instance"
export CLOUD_SQL_DATABASE_NAME="image_retrieval_db"
export CLOUD_SQL_USER="your-username"
export CLOUD_SQL_PASSWORD="your-password"
```

## Security

### API Key Authentication

If the `IMAGE_RETRIEVAL_API_KEY` environment variable is set, all endpoints require the `X-API-Key` header.

```bash
# Set API key
export IMAGE_RETRIEVAL_API_KEY="your-secret-key"

# Use in requests
curl -X POST \
  -H "X-API-Key: your-secret-key" \
  -F "key=20250825T123045Z_ab12cd34" \
  http://localhost:8006/take-result
```

### CORS Configuration

The API includes CORS middleware for cross-origin requests. Configure allowed origins in production.

## Performance

### Multi-threading Support

- FastAPI provides automatic async support
- Database operations are optimized with proper indexing
- Background cleanup runs in separate thread
- Storage operations are non-blocking

### Scalability

- Horizontal scaling with Cloud Run
- Database connection pooling
- Stateless design for easy deployment
- Cloud storage integration for large-scale deployments

## Monitoring

### Health Checks

The `/health` endpoint provides comprehensive health monitoring:

- Database connectivity
- Overall service status

### Metrics

- Processing result counts by status
- Cleanup operation metrics

## Dependencies

- **FastAPI**: Web framework
- **SQLAlchemy**: Database ORM
- **Pydantic**: Data validation
- **Uvicorn**: ASGI server
- **Google Cloud SQL Connector**: Cloud SQL connectivity
- **pg8000**: PostgreSQL driver
- **Google Cloud Storage**: Cloud storage client
- **pytest**: Testing framework

## Support

For issues and questions:
- Check API documentation at `/docs` when running the server
- Review test files for usage examples
- Open an issue on the repository

## License

This project is part of the Image Magic ecosystem and follows the same licensing terms.
