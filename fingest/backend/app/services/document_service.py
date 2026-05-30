"""
services/document_service.py
-----------------------------
Document upload orchestration — runs fully inline (no Celery/Redis required).

Flow:
1. Validate file (extension, magic bytes, size)
2. Compute SHA256 hash → check for duplicate
3. Save file to disk
4. Create uploaded_documents record (status=processing)
5. Run ingestion pipeline inline (parse → classify → store)
6. Return completed document record
"""

from pathlib import Path
from datetime import datetime, timezone

from fastapi import UploadFile, HTTPException
from loguru import logger

from app.core.config import get_settings
from app.services.dedup_service import compute_file_hash
from app.models.document import UploadedDocumentModel, DocumentStatus
from app.repositories.document_repository import DocumentRepository
from app.utils.file_validator import validate_upload

settings = get_settings()


class DocumentService:
    def __init__(self, doc_repo: DocumentRepository):
        self.doc_repo = doc_repo

    async def handle_upload(
        self,
        file: UploadFile,
        user_id: str,
        uploaded_by: str,
    ) -> UploadedDocumentModel:
        """
        Validates, deduplicates, saves, and processes synchronously.
        Returns the completed document record.
        """
        # Read content
        content = await file.read()

        # Validate
        try:
            safe_name = validate_upload(
                filename=file.filename or "upload",
                content=content,
                max_bytes=settings.max_upload_size_bytes,
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

        # Dedup check
        file_hash = compute_file_hash(content)
        existing = await self.doc_repo.find_by_hash(file_hash, user_id)
        if existing:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"This document was already uploaded on "
                    f"{existing.created_at.strftime('%d %b %Y')}. "
                    f"Document ID: {existing.id}"
                ),
            )

        # Save file to disk
        saved_path = self._save_file(content, safe_name)
        logger.info(f"File saved: {saved_path}")

        # Create DB record
        doc = UploadedDocumentModel(
            user_id=user_id,
            uploaded_by=uploaded_by,
            file_name=safe_name,
            file_hash=file_hash,
            file_size_bytes=len(content),
            mime_type=file.content_type or "application/octet-stream",
            storage_path=str(saved_path),
            status=DocumentStatus.processing,
        )
        doc_id = await self.doc_repo.insert_one(doc.model_dump(exclude={"id"}))
        doc.id = doc_id

        # Run ingestion inline (synchronous — no Celery needed)
        await self._process_inline(doc_id, user_id, str(saved_path))

        # Reload from DB to get final status and transaction count
        updated = await self.doc_repo.find_by_id(doc_id)
        return updated or doc

    def _save_file(self, content: bytes, safe_name: str) -> Path:
        upload_dir = settings.upload_path
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        dest = upload_dir / f"{timestamp}_{safe_name}"
        dest.write_bytes(content)
        return dest

    async def _process_inline(self, doc_id: str, user_id: str, file_path: str) -> None:
        """Run the full ingestion pipeline in the current request context."""
        try:
            from app.services.ingestion_service import IngestionService
            from app.db.client import get_db
            from app.repositories.transaction_repository import TransactionRepository
            from app.repositories.analytics_repository import AIReviewRepository

            db = get_db()
            txn_repo = TransactionRepository(db)
            review_repo = AIReviewRepository(db)
            svc = IngestionService(txn_repo, self.doc_repo, review_repo)
            await svc.process_document(doc_id, user_id, file_path)
        except Exception as e:
            logger.error(f"Inline processing failed for {doc_id}: {e}")
            await self.doc_repo.update_status(doc_id, DocumentStatus.failed)
