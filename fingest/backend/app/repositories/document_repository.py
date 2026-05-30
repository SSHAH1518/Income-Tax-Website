"""repositories/document_repository.py — Document and job data access."""

from typing import Optional, List
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import DESCENDING

from app.repositories.base import BaseRepository
from app.models.document import UploadedDocumentModel, ProcessingJobModel, DocumentStatus


class DocumentRepository(BaseRepository[UploadedDocumentModel]):
    collection_name = "uploaded_documents"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, UploadedDocumentModel)

    async def find_by_hash(self, file_hash: str, user_id: str) -> Optional[UploadedDocumentModel]:
        """Deduplication check — same file uploaded by same user."""
        return await self.find_one({"file_hash": file_hash, "user_id": user_id})

    async def find_by_user(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
    ) -> List[UploadedDocumentModel]:
        return await self.find_many(
            {"user_id": user_id},
            sort=[("created_at", DESCENDING)],
            skip=skip,
            limit=limit,
        )

    async def count_by_user(self, user_id: str) -> int:
        return await self.count({"user_id": user_id})

    async def update_status(
        self,
        doc_id: str,
        status: DocumentStatus,
        transaction_count: int = 0,
        error_message: Optional[str] = None,
    ) -> None:
        update = {"status": status.value}
        if transaction_count:
            update["transaction_count"] = transaction_count
        if status == DocumentStatus.completed:
            from datetime import datetime, timezone
            update["processed_at"] = datetime.now(timezone.utc)
        await self.update_by_id(doc_id, update)


class ProcessingJobRepository(BaseRepository[ProcessingJobModel]):
    collection_name = "processing_jobs"

    def __init__(self, db: AsyncIOMotorDatabase):
        super().__init__(db, ProcessingJobModel)

    async def find_by_document(self, document_id: str) -> Optional[ProcessingJobModel]:
        return await self.find_one({"document_id": document_id})

    async def update_progress(
        self,
        document_id: str,
        progress: int,
        step: str,
        status: str = "started",
    ) -> None:
        from datetime import datetime, timezone
        await self.update_one(
            {"document_id": document_id},
            {
                "progress": progress,
                "current_step": step,
                "status": status,
                "updated_at": datetime.now(timezone.utc),
            }
        )
