"""
Database interfaces for Image Retrieval API

Implements CRUD operations for interacting with PostgreSQL using SQLAlchemy.
Keeps ProcessingResult as a lightweight container for API responses.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import logging
import sqlalchemy
from sqlalchemy.orm import sessionmaker

from models import Base, ProcessingResult

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Postgres manager implementation using SQLAlchemy.
    - Connection pooling
    - Safe parameterized queries
    """

    def __init__(
        self,
        *,
        db_host: str = "localhost",
        db_port: int = 5432,
        db_name: str = "image-retrieval",
        db_user: str,
        db_password: str,
        pool_min_size: int = 1,
        pool_max_size: int = 5,
    ) -> None:
        connection_string = f"postgresql+pg8000://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

        self.engine = sqlalchemy.create_engine(
            connection_string,
            pool_size=pool_min_size,
            max_overflow=pool_max_size,
        )

        # Create tables if not exist
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database engine initialized for PostgreSQL at %s:%s/%s", db_host, db_port, db_name)

        self.Session = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)

    def create_result(
        self,
        *,
        key: str,
        status: str = "processing",
        image_url: Optional[str] = None,
        meta_data: Optional[Dict[str, Any]] = None,
    ) -> ProcessingResult:
        logger.info("Creating/upserting result for key=%s", key)

        with self.Session() as session:
            existing = session.scalar(
                sqlalchemy.select(ProcessingResult).where(ProcessingResult.key == key)
            )

            if existing:
                existing.status = status
                existing.image_url = image_url
                existing.meta_data = meta_data
                session.commit()
                session.refresh(existing)
                return existing
            else:
                data = ProcessingResult(
                    key=key,
                    status=status,
                    image_url=image_url,
                    meta_data=meta_data,
                )
                session.add(data)
                session.commit()
                session.refresh(data)
                return data

    def get_result(self, key: str) -> Optional[ProcessingResult]:
        logger.debug("Fetching result for key=%s", key)
        with self.Session() as session:
            stmt = sqlalchemy.select(ProcessingResult).where(ProcessingResult.key == key)
            return session.scalar(stmt)

    def update_result(
        self,
        *,
        key: str,
        status: Optional[str] = None,
        image_url: Optional[str] = None,
        meta_data: Optional[Dict[str, Any]] = None,
    ) -> ProcessingResult:
        logger.info("Updating result for key=%s", key)
        with self.Session() as session:
            result = session.get(ProcessingResult, key)
            if not result:
                raise ValueError(f"No record found for key {key}")

            if status is not None:
                result.status = status
            if image_url is not None:
                result.image_url = image_url
            if meta_data is not None:
                result.meta_data = meta_data

            result.updated_at = datetime.now(timezone.utc)
            session.commit()
            session.refresh(result)
            return result

    def delete_result(self, key: str) -> bool:
        logger.warning("Deleting result for key=%s", key)
        with self.Session() as session:
            obj = session.get(ProcessingResult, key)
            if not obj:
                return False
            session.delete(obj)
            session.commit()
            return True


    def cleanup_expired_records(self, retention_hours: int = 24) -> int:
        logger.info("Cleaning up records older than %s hours", retention_hours)
        cutoff = datetime.now(timezone.utc) - timedelta(hours=retention_hours)
        with self.Session() as session:
            deleted = session.query(ProcessingResult).filter(
                ProcessingResult.created_at < cutoff
            ).delete(synchronize_session=False)
            session.commit()
            return deleted


    def get_stats(self) -> Dict[str, int]:
        logger.debug("Fetching stats from processing_results table")
        with self.Session() as session:
            total = session.query(ProcessingResult).count()
            processing = session.query(ProcessingResult).filter_by(status="processing").count()
            completed = session.query(ProcessingResult).filter_by(status="completed").count()
            error = session.query(ProcessingResult).filter_by(status="error").count()
        return {
            "total_records": total,
            "processing": processing,
            "completed": completed,
            "error": error,
        }
