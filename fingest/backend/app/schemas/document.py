"""schemas/document.py — Document management API schemas."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.document import DocumentStatus


class DocumentResponse(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_size_bytes: int
    bank_name: str
    account_no: str
    account_holder_name: str
    status: DocumentStatus
    transaction_count: int
    tags: List[str]
    created_at: datetime
    processed_at: Optional[datetime] = None


class UploadInitResponse(BaseModel):
    """Returned immediately after upload — before processing completes."""
    document_id: str
    status: DocumentStatus
    message: str = "File uploaded. Processing started in background."


class JobStatusResponse(BaseModel):
    document_id: str
    celery_task_id: Optional[str]
    status: str
    progress: int
    current_step: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    items: List[DocumentResponse]
    total: int
    page: int
    page_size: int
