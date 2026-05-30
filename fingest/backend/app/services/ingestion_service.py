"""
services/ingestion_service.py
------------------------------
Core ingestion pipeline — parse → normalize → classify → store.

Steps:
1. Parse file (PDF/Excel) → metadata + raw transactions
2. AI metadata fallback if regex returned nothing
3. Normalize each transaction (dates, descriptions, FY, recurring detection)
4. AI batch classification via Groq
5. Route low-confidence items to review queue
6. Store raw + normalized transactions in MongoDB
7. Update document status to completed
8. Trigger analytics recalculation (inline)
"""

from pathlib import Path
from datetime import datetime, timezone
from typing import Optional
from loguru import logger

from app.core.config import get_settings
from app.parsers import get_parser
from app.ai.classifier import classify_transactions_batch
from app.ai.metadata_extractor import extract_metadata_with_ai
from app.services.normalization_service import normalize_transaction_metadata
from app.utils.date_normalizer import normalize_date
from app.utils.text_cleaner import clean_description
from app.models.document import DocumentStatus
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.analytics_repository import AIReviewRepository

settings = get_settings()


class IngestionService:
    def __init__(
        self,
        txn_repo: TransactionRepository,
        doc_repo: DocumentRepository,
        review_repo: Optional[AIReviewRepository] = None,
    ):
        self.txn_repo = txn_repo
        self.doc_repo = doc_repo
        self.review_repo = review_repo

    async def process_document(
        self,
        doc_id: str,
        user_id: str,
        file_path: str,
    ) -> int:
        """
        Full pipeline. Returns number of transactions stored.
        """
        path = Path(file_path)
        logger.info(f"Processing document {doc_id}: {path.name}")

        # ── Step 1: Parse file ─────────────────────────────────────────────
        try:
            parser = get_parser(path)
            metadata, raw_transactions = parser.parse()
        except Exception as e:
            logger.error(f"Parse failed for {file_path}: {e}")
            await self.doc_repo.update_status(doc_id, DocumentStatus.failed)
            raise

        if not raw_transactions:
            logger.error(f"No transactions extracted from {path.name}")
            await self.doc_repo.update_status(doc_id, DocumentStatus.failed)
            raise ValueError("No transactions could be extracted from this file.")

        logger.info(f"Extracted {len(raw_transactions)} transactions from {path.name}")

        # ── Step 2: AI metadata fallback ───────────────────────────────────
        if not metadata.account_holder_name or not metadata.bank_name:
            raw_text = getattr(parser, "_raw_text", "")
            if raw_text:
                ai_meta = await extract_metadata_with_ai(raw_text)
                metadata.account_holder_name = (
                    metadata.account_holder_name or ai_meta["account_holder_name"]
                )
                metadata.account_no = metadata.account_no or ai_meta["account_no"]
                metadata.bank_name = metadata.bank_name or ai_meta["bank_name"]

        # Update document with extracted metadata
        await self.doc_repo.update_by_id(doc_id, {
            "bank_name": metadata.bank_name,
            "account_no": metadata.account_no,
            "account_holder_name": metadata.account_holder_name,
            "status": DocumentStatus.processing.value,
        })

        # ── Step 3: Normalize dates and clean descriptions ─────────────────
        for txn in raw_transactions:
            txn.date = normalize_date(txn.date)
            txn.description = clean_description(txn.description)

        # ── Step 4: AI classification via Groq ─────────────────────────────
        logger.info(f"Classifying {len(raw_transactions)} transactions with Groq...")
        classifications = await classify_transactions_batch(raw_transactions)

        # ── Step 5: Build documents ────────────────────────────────────────
        raw_docs = []
        normalized_docs = []
        review_items = []

        for txn, cls in zip(raw_transactions, classifications):
            # Raw document (immutable audit record)
            raw_doc = {
                "user_id": user_id,
                "document_id": doc_id,
                "account_holder_name": metadata.account_holder_name,
                "account_no": metadata.account_no,
                "raw_date": txn.date,
                "raw_description": txn.description,
                "raw_debit": txn.debit,
                "raw_credit": txn.credit,
                "raw_balance": txn.balance,
                "source_file": path.name,
                "bank_name": metadata.bank_name,
                "extraction_status": "extracted",
                "created_at": datetime.now(timezone.utc),
            }
            raw_docs.append(raw_doc)

            # Normalized document (working copy)
            norm_doc = normalize_transaction_metadata(
                txn=txn,
                classification=cls,
                user_id=user_id,
                document_id=doc_id,
                account_holder_name=metadata.account_holder_name,
                account_no=metadata.account_no,
                bank_name=metadata.bank_name,
                source_file=path.name,
            )
            normalized_docs.append(norm_doc)

            # Low-confidence → review queue
            if cls.confidence < settings.ai_review_confidence_threshold:
                review_items.append({
                    "user_id": user_id,
                    "document_id": doc_id,
                    "description": txn.description,
                    "amount": txn.credit if txn.credit > 0 else txn.debit,
                    "ai_classification": {
                        "event_type": cls.event_type,
                        "event_subtype": cls.event_subtype,
                        "confidence": cls.confidence,
                    },
                    "status": "pending",
                    "created_at": datetime.now(timezone.utc),
                })

        # ── Step 6: Store in MongoDB ───────────────────────────────────────
        stored_raw = await self.txn_repo.insert_raw_batch(raw_docs)
        stored_norm = await self.txn_repo.insert_normalized_batch(normalized_docs)
        logger.info(f"Stored: {stored_raw} raw, {stored_norm} normalized")

        if review_items and self.review_repo:
            await self.review_repo.collection.insert_many(review_items)
            logger.info(f"{len(review_items)} transactions sent to AI review queue")

        # ── Step 7: Mark document complete ─────────────────────────────────
        await self.doc_repo.update_status(
            doc_id,
            DocumentStatus.completed,
            transaction_count=stored_norm,
        )

        # ── Step 8: Recompute analytics inline ─────────────────────────────
        try:
            from app.services.analytics_service import AnalyticsService
            from app.repositories.analytics_repository import AnalyticsRepository
            from app.services.normalization_service import compute_financial_year

            db = self.txn_repo.db
            analytics_svc = AnalyticsService(
                self.txn_repo,
                AnalyticsRepository(db),
            )
            sample_date = raw_transactions[0].date if raw_transactions else ""
            fy = compute_financial_year(sample_date)
            if fy:
                await analytics_svc.recompute_cashflows(user_id, fy)
        except Exception as e:
            # Analytics failure must not fail the upload
            logger.warning(f"Analytics recompute failed (non-critical): {e}")

        logger.info(f"Document {doc_id} complete: {stored_norm} transactions")
        return stored_norm
