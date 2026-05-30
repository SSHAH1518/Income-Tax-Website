"""
routes/transactions.py
-----------------------
FastAPI route handlers for the transaction API.

Endpoints:
- POST /upload         — Upload and process a bank statement
- GET  /transactions   — Paginated transaction list
- GET  /transactions/{account_holder_name} — Transactions by account
- GET  /health         — Health check
"""

from fastapi import APIRouter, Depends, File, UploadFile, Query, HTTPException
from loguru import logger

from app.db import get_db
from app.services import UploadService, TransactionRepository
from app.schemas import UploadResponse, PaginatedTransactions

router = APIRouter()


def get_repo():
    """Dependency: create TransactionRepository with live DB."""
    db = get_db()
    return TransactionRepository(db)


# ─────────────────────────────────────────────
# POST /upload
# ─────────────────────────────────────────────

@router.post(
    "/upload",
    response_model=UploadResponse,
    summary="Upload and process a bank statement",
    tags=["Upload"],
)
async def upload_statement(
    file: UploadFile = File(..., description="PDF, XLS, or XLSX bank statement"),
    repo: TransactionRepository = Depends(get_repo),
):
    """
    Upload a bank statement file.

    The system will:
    1. Extract account metadata (holder name, account number, bank)
    2. Extract transaction rows
    3. Classify each transaction using AI
    4. Store raw + normalized data in MongoDB
    5. Return a preview of processed transactions
    """
    service = UploadService(repo)
    return await service.process_upload(file)


# ─────────────────────────────────────────────
# GET /transactions
# ─────────────────────────────────────────────

@router.get(
    "/transactions",
    response_model=PaginatedTransactions,
    summary="Fetch all transactions (paginated)",
    tags=["Transactions"],
)
async def list_transactions(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Results per page"),
    repo: TransactionRepository = Depends(get_repo),
):
    """Return paginated normalized transactions from the Income collection."""
    return await repo.get_transactions_paginated(page=page, page_size=page_size)


# ─────────────────────────────────────────────
# GET /transactions/{account_holder_name}
# ─────────────────────────────────────────────

@router.get(
    "/transactions/{account_holder_name}",
    response_model=PaginatedTransactions,
    summary="Fetch transactions by account holder",
    tags=["Transactions"],
)
async def get_transactions_by_account(
    account_holder_name: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    repo: TransactionRepository = Depends(get_repo),
):
    """Return all transactions for a specific account holder (case-insensitive match)."""
    return await repo.get_transactions_by_account(
        account_holder_name=account_holder_name,
        page=page,
        page_size=page_size,
    )


# ─────────────────────────────────────────────
# GET /health
# ─────────────────────────────────────────────

@router.get(
    "/health",
    summary="Health check",
    tags=["System"],
)
async def health_check():
    """Returns system status. Verifies MongoDB connectivity."""
    try:
        db = get_db()
        await db.command("ping")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return {
        "status": "ok",
        "database": db_status,
        "version": "1.0.0",
    }
