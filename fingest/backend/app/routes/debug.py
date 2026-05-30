"""
routes/debug.py
----------------
Debug-only endpoint — parses an uploaded file and returns the raw
extraction result WITHOUT storing anything to MongoDB or calling the AI.

Remove or disable this route before going to production.
Only enabled when APP_ENV=development.
"""

from fastapi import APIRouter, File, UploadFile, HTTPException
from pathlib import Path
from datetime import datetime
from loguru import logger

from app.config import get_settings
from app.parsers import get_parser
from app.utils import FileValidationError, validate_upload

settings = get_settings()
router = APIRouter()


@router.post(
    "/debug/parse",
    summary="[DEV ONLY] Parse a file and return raw extraction — no DB, no AI",
    tags=["Debug"],
)
async def debug_parse(
    file: UploadFile = File(...),
):
    if settings.app_env != "development":
        raise HTTPException(status_code=403, detail="Debug endpoint only available in development.")

    content = await file.read()

    try:
        safe_name = validate_upload(
            filename=file.filename or "upload",
            content=content,
            max_bytes=settings.max_upload_size_bytes,
        )
    except FileValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Save temporarily
    tmp_path = settings.upload_path / f"debug_{datetime.utcnow().strftime('%H%M%S')}_{safe_name}"
    tmp_path.write_bytes(content)

    try:
        parser = get_parser(tmp_path)

        # Expose raw text for diagnosis
        raw_text = getattr(parser, "_raw_text", "")
        raw_tables = getattr(parser, "_tables", [])

        metadata = parser.extract_metadata()
        transactions = parser.extract_transactions()

        # Show column info for Excel
        df_cols = []
        df_head = []
        if hasattr(parser, "_df") and parser._df is not None:
            df_cols = list(parser._df.columns)
            df_head = parser._df.head(5).fillna("").astype(str).values.tolist()

        return {
            "file": safe_name,
            "parser_type": type(parser).__name__,
            "metadata": metadata.model_dump(),
            "transaction_count": len(transactions),
            "transactions_preview": [t.model_dump() for t in transactions[:10]],
            "raw_text_snippet": raw_text[:800] if raw_text else None,
            "pdf_table_count": len(raw_tables) if raw_tables else None,
            "excel_columns": df_cols if df_cols else None,
            "excel_header_row": getattr(parser, "_header_row", None),
            "excel_rows_preview": df_head if df_head else None,
        }
    finally:
        try:
            tmp_path.unlink()
        except Exception:
            pass
