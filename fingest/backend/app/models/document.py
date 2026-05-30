"""
models/document.py
------------------
MongoDB document schemas for uploaded statements and processing jobs.
"""

from datetime import datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class DocumentStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"
    reprocessing = "reprocessing"


class StatementPeriod(BaseModel):
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None


class ExtractionError(BaseModel):
    page: Optional[int] = None
    error_type: str
    message: str
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UploadedDocumentModel(BaseModel):
    """Maps to 'uploaded_documents' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    uploaded_by: str                      # may differ if consultant uploads for client

    file_name: str
    file_hash: str                        # SHA256 — used for deduplication
    file_size_bytes: int
    mime_type: str
    storage_path: str                     # local path or S3 URL

    bank_name: str = ""
    account_no: str = ""
    account_holder_name: str = ""
    statement_period: StatementPeriod = Field(default_factory=StatementPeriod)

    status: DocumentStatus = DocumentStatus.pending
    celery_task_id: Optional[str] = None
    transaction_count: int = 0
    extraction_errors: List[ExtractionError] = []

    version: int = 1                      # increments on reprocess
    tags: List[str] = []

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    processed_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class ProcessingJobModel(BaseModel):
    """Maps to 'processing_jobs' — tracks Celery task status."""
    id: Optional[str] = Field(default=None, alias="_id")
    document_id: str
    user_id: str
    celery_task_id: str
    status: str = "pending"              # pending|started|progress|completed|failed
    progress: int = 0                    # 0-100
    current_step: str = ""
    error_message: Optional[str] = None
    retry_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
