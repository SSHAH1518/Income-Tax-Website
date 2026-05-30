"""
tasks/classification_tasks.py
------------------------------
Celery task: process an uploaded document (parse → classify → store).
Runs asynchronously — HTTP request returns immediately.
"""

import asyncio
from loguru import logger
from app.tasks.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="tasks.process_document",
    max_retries=3,
    default_retry_delay=60,
)
def process_document_task(self, document_id: str, user_id: str):
    """
    Background task to process an uploaded bank statement.
    Uses asyncio.run() since Motor is async but Celery is sync.
    """
    try:
        return asyncio.run(_run_ingestion(document_id, user_id))
    except Exception as exc:
        logger.error(f"Task failed for doc {document_id}: {exc}")
        raise self.retry(exc=exc)


async def _run_ingestion(document_id: str, user_id: str) -> dict:
    """Async ingestion pipeline invoked from Celery task."""
    from app.db.client import connect_db, get_db
    from app.repositories.document_repository import DocumentRepository
    from app.repositories.transaction_repository import TransactionRepository
    from app.repositories.analytics_repository import AIReviewRepository
    from app.services.ingestion_service import IngestionService
    from app.models.document import DocumentStatus

    # Celery workers need their own DB connection
    await connect_db()
    db = get_db()

    doc_repo = DocumentRepository(db)
    txn_repo = TransactionRepository(db)
    review_repo = AIReviewRepository(db)

    # Get document to find file path
    doc = await doc_repo.find_by_id(document_id)
    if not doc:
        raise ValueError(f"Document {document_id} not found")

    svc = IngestionService(txn_repo, doc_repo, review_repo)
    count = await svc.process_document(document_id, user_id, doc.storage_path)
    return {"document_id": document_id, "transactions_stored": count}
