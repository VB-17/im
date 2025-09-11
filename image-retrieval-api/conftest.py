"""
Pytest configuration and fixtures for Image Retrieval API tests
"""

import pytest
import tempfile
import os
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, Column, String, Text, JSON, DateTime
from sqlalchemy.orm import sessionmaker

from src.api.server import app
from src.models.database import DatabaseManager
from src.core.retrieval_service import RetrievalService
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


# Test database model
class ProcessingResult(Base):
    __tablename__ = "processing_results"
    
    key = Column(String, primary_key=True)
    status = Column(String, nullable=False)
    image_url = Column(Text, nullable=True)
    meta_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)


@pytest.fixture
def client():
    """Create test client for FastAPI app"""
    return TestClient(app)


@pytest.fixture
def temp_db():
    """Create temporary database for testing"""
    # Create in-memory SQLite database
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    def get_test_db():
        try:
            db = TestingSessionLocal()
            yield db
        finally:
            db.close()
    
    return get_test_db


@pytest.fixture
def temp_storage():
    """Create temporary storage directory for testing"""
    with tempfile.TemporaryDirectory() as temp_dir:
        storage_path = Path(temp_dir) / "storage"
        storage_path.mkdir()
        
        # Mock storage service
        class MockStorageService:
            def __init__(self, storage_type, config):
                self.storage_type = storage_type
                self.config = config
                self.storage_path = Path(config["storage_path"])
                self.storage_path.mkdir(exist_ok=True)
            
            def store_image(self, image_data, key, image_type="processed"):
                filename = f"{key}_{image_type}.png"
                file_path = self.storage_path / filename
                with open(file_path, "wb") as f:
                    f.write(image_data)
                return f"/storage/images/{filename}"
            
            def retrieve_image(self, image_url):
                filename = image_url.split("/")[-1]
                file_path = self.storage_path / filename
                if file_path.exists():
                    with open(file_path, "rb") as f:
                        return f.read()
                return None
            
            def health_check(self):
                return "healthy"
            
            def get_storage_info(self):
                return {
                    "storage_type": self.storage_type,
                    "storage_path": str(self.storage_path)
                }
        
        config = {"storage_path": str(storage_path)}
        storage_service = MockStorageService("local", config)
        
        yield storage_service


@pytest.fixture
def db_manager(temp_db):
    """Create database manager for testing"""
    # Mock the database manager to use test database
    class TestDatabaseManager:
        def __init__(self):
            self.get_session = temp_db
        
        def create_tables(self):
            pass
        
        def create_result(self, key, status, image_url=None, meta_data=None):
            from datetime import datetime
            
            session = self.get_session()
            result = ProcessingResult(
                key=key,
                status=status,
                image_url=image_url,
                meta_data=meta_data,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            session.add(result)
            session.commit()
            session.refresh(result)
            return result
        
        def get_result(self, key):
            session = self.get_session()
            return session.query(ProcessingResult).filter(ProcessingResult.key == key).first()
        
        def update_result(self, key, status=None, image_url=None, meta_data=None):
            from datetime import datetime
            
            session = self.get_session()
            result = session.query(ProcessingResult).filter(ProcessingResult.key == key).first()
            if not result:
                raise ValueError(f"Processing result with key '{key}' not found")
            
            if status is not None:
                result.status = status
            if image_url is not None:
                result.image_url = image_url
            if meta_data is not None:
                result.meta_data = meta_data
            
            result.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(result)
            return result
        
        def delete_result(self, key):
            session = self.get_session()
            result = session.query(ProcessingResult).filter(ProcessingResult.key == key).first()
            if result:
                session.delete(result)
                session.commit()
                return True
            return False
        
        def cleanup_expired_records(self, retention_hours=24):
            return 0  # Mock implementation
        
        def get_stats(self):
            session = self.get_session()
            total = session.query(ProcessingResult).count()
            return {
                'total_records': total,
                'processing': 0,
                'completed': 0,
                'error': 0
            }
    
    return TestDatabaseManager()


@pytest.fixture
def retrieval_service(db_manager):
    """Create retrieval service for testing"""
    return RetrievalService(db_manager)


@pytest.fixture
def sample_image_data():
    """Create sample image data for testing"""
    # Create a simple PNG image (1x1 pixel)
    return b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\nIDATx\x9cc```\x00\x00\x00\x04\x00\x01\xdd\x8d\xb4\x1c\x00\x00\x00\x00IEND\xaeB`\x82'


@pytest.fixture
def sample_metadata():
    """Create sample metadata for testing"""
    return {
        "num_colors": 4,
        "centers": [
            [53.24, 80.09, 67.20],
            [87.73, -86.18, 83.18],
            [32.30, 79.19, -107.86],
            [45.67, 12.34, -23.45]
        ],
        "processing_time_ms": 150.5
    }


@pytest.fixture
def sample_key():
    """Create sample key for testing"""
    return "20250825T123045Z_ab12cd34"
