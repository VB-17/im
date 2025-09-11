from typing import Dict, Any
from sqlalchemy import Column, Integer, String, DateTime, JSON, func
from datetime import datetime, timedelta, timezone
from .base import Base

class ProcessingResult(Base):
  """
  SQLAlchemy ORM model for the processing_results table.
  """
  __tablename__ = "processing_results"
  
  key = Column(String(64), primary_key=True, unique=True, nullable=False, index=True)
  status = Column(String(20), nullable=False, default="processing")
  image_url = Column(String, nullable=True)
  meta_data = Column(JSON, nullable=True)

  created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
  updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
  
  def to_dict(self) -> Dict[str, Any]:
    return {
        "key": self.key,
        "status": self.status,
        "image_url": self.image_url,
        "meta_data": self.meta_data,
        "created_at": self.created_at.isoformat() if self.created_at else None,
        "updated_at": self.updated_at.isoformat() if self.updated_at else None,
    }

  def is_expired(self, retention_hours: int = 24) -> bool:
      if not self.created_at:
          return False
      return datetime.now(timezone.utc) > (self.created_at + timedelta(hours=retention_hours))

