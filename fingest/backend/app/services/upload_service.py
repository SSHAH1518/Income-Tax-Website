"""
services/upload_service.py
---------------------------
Core orchestration service for the upload flow:

1. Validate file (extension, magic bytes, size)
2. Save to disk with sanitized name
3. Detect file type → select parser
4. Extract metadata (account holder, account number, bank)
5. Extract raw transactions
6. Normalize dates + clean descriptions
7. Classify transactions with AI
8. Build RawTransaction and NormalizedTransaction documents
9. Store in MongoDB
10. Return upload response with preview
"""

from pathlib import Path
from datetime import datetime

from fastapi import UploadFile, HTTPException
from loguru import logger

from app.config import get_settings
from app.parsers import get_parser
from app.ai.classifier import classify_transactions_batch
from app.ai.metadata_extractor import extract_metadata_with_ai
from app.schemas import (
    AccountMetadata,
    ParsedTransaction,
    AIClassification,
    RawTransactionCreate,
    NormalizedTransactionCreate,
    TransactionPreview,
    UploadResponse,
)
from app.services.transaction_repository import TransactionRepository
from app.utils import (
    validate_upload,
    FileValidationError,
    normalize_date,
    clean_description,
)

settings = get_settings()


class UploadService:
    """
    Stateless orchestration service — one instance per request.
    Injected with a TransactionRepository for DB writes.
    """

    def __init__(self, repo: TransactionRepository):
        self.repo = repo

    async def process_upload(self, file: UploadFile) -> UploadResponse:
        """Main entry point. Runs the full 10-step pipeline."""

        # ── 1. Read content ─────────────────────────────────
        content = await file.read()

        # ── 2. Validate (extension, magic bytes, size) ───────
        try:
            safe_name = validate_upload(
                filename=file.filename or "upload",
                content=content,
                max_bytes=settings.max_upload_size_bytes,
            )
        except FileValidationError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # ── 3. Save to disk ───────────────────────────────────
        saved_path = self._save_file(content, safe_name)
        logger.info(f"File saved: {saved_path}")

        try:
            # ── 4. Parse ──────────────────────────────────────
            parser = get_parser(saved_path)
            metadata, raw_transactions = parser.parse()
            logger.info(
                f"Parsed {len(raw_transactions)} transactions | "
                f"Holder: '{metadata.account_holder_name}' | "
                f"Bank: {metadata.bank_name}"
            )

            # ── 4b. AI metadata fallback ──────────────────
            # If regex couldn't extract name/bank, ask the AI.
            # We send only a small header excerpt — never the full document.
            if not metadata.account_holder_name or not metadata.bank_name:
                raw_text = getattr(parser, '_raw_text', '')
                if raw_text:
                    ai_meta = await extract_metadata_with_ai(raw_text)
                    metadata.account_holder_name = (
                        metadata.account_holder_name or ai_meta['account_holder_name']
                    )
                    metadata.account_no = (
                        metadata.account_no or ai_meta['account_no']
                    )
                    metadata.bank_name = (
                        metadata.bank_name or ai_meta['bank_name']
                    )

            if not raw_transactions:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "No transactions could be extracted from this file. "
                        "Please ensure it is a valid bank statement with a "
                        "recognizable transaction table."
                    ),
                )

            # ── 5. Normalize dates + clean descriptions ────────
            for txn in raw_transactions:
                txn.date = normalize_date(txn.date)
                txn.description = clean_description(txn.description)

            # ── 6. AI Classification ───────────────────────────
            classifications = await classify_transactions_batch(raw_transactions)

            # ── 7. Build DB documents ──────────────────────────
            raw_docs = self._build_raw_documents(
                raw_transactions, metadata, saved_path.name
            )
            normalized_docs = self._build_normalized_documents(
                raw_transactions, classifications, metadata, saved_path.name
            )

            # ── 8. Store in MongoDB ────────────────────────────
            stored_raw = await self.repo.insert_raw_transactions(raw_docs)
            stored_norm = await self.repo.insert_normalized_transactions(normalized_docs)

            # ── 9. Build preview ───────────────────────────────
            preview = self._build_preview(
                raw_transactions, classifications, metadata, limit=50
            )

            return UploadResponse(
                success=True,
                message=f"Successfully processed {len(raw_transactions)} transactions.",
                account_metadata=metadata,
                total_transactions=len(raw_transactions),
                stored_raw=stored_raw,
                stored_normalized=stored_norm,
                preview=preview,
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.exception(f"Upload processing failed: {e}")
            raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

    # ─────────────────────────────────────────────
    # Private helpers
    # ─────────────────────────────────────────────

    def _save_file(self, content: bytes, safe_name: str) -> Path:
        """Write file content to the uploads directory with a timestamp prefix."""
        upload_dir = settings.upload_path
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        dest = upload_dir / f"{timestamp}_{safe_name}"
        dest.write_bytes(content)
        return dest

    def _build_raw_documents(
        self,
        transactions: list[ParsedTransaction],
        metadata: AccountMetadata,
        source_file: str,
    ) -> list[RawTransactionCreate]:
        return [
            RawTransactionCreate(
                account_holder_name=metadata.account_holder_name,
                account_no=metadata.account_no,
                raw_date=txn.date,
                raw_description=txn.description,
                raw_debit=txn.debit,
                raw_credit=txn.credit,
                raw_balance=txn.balance,
                source_file=source_file,
                bank_name=metadata.bank_name,
                extraction_status="extracted",
            )
            for txn in transactions
        ]

    def _build_normalized_documents(
        self,
        transactions: list[ParsedTransaction],
        classifications: list[AIClassification],
        metadata: AccountMetadata,
        source_file: str,
    ) -> list[NormalizedTransactionCreate]:
        docs = []
        for txn, cls in zip(transactions, classifications):
            event_value = txn.credit if txn.credit > 0 else txn.debit
            docs.append(NormalizedTransactionCreate(
                account_holder_name=metadata.account_holder_name,
                account_no=metadata.account_no,
                transaction_date=txn.date,
                description=txn.description,
                event_type=cls.event_type,
                event_subtype=cls.event_subtype,
                event_subtype_subtype=cls.event_subtype_subtype,
                event_value=event_value,
                balance=txn.balance,
                source_file=source_file,
                bank_name=metadata.bank_name,
                ai_confidence=cls.confidence,
            ))
        return docs

    def _build_preview(
        self,
        transactions: list[ParsedTransaction],
        classifications: list[AIClassification],
        metadata: AccountMetadata,
        limit: int = 50,
    ) -> list[TransactionPreview]:
        previews = []
        for txn, cls in list(zip(transactions, classifications))[:limit]:
            previews.append(TransactionPreview(
                account_holder_name=metadata.account_holder_name,
                date=txn.date,
                description=txn.description,
                debit=txn.debit,
                credit=txn.credit,
                balance=txn.balance,
                event_type=cls.event_type,
                event_subtype=cls.event_subtype,
                ai_confidence=cls.confidence,
            ))
        return previews
