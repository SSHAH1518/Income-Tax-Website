"""api/v1/transactions.py — Transaction management endpoints."""

from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional
from loguru import logger

from app.core.dependencies import get_current_user, CurrentUser
from app.db.client import get_db
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.analytics_repository import AuditRepository
from app.schemas.transaction import TransactionUpdateRequest
from app.schemas.common import ResponseEnvelope, PaginatedResponse

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=ResponseEnvelope[dict])
async def list_transactions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    financial_year: Optional[str] = Query(default=None),
    month: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    bank_name: Optional[str] = Query(default=None),
    account_no: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    human_verified: Optional[bool] = Query(default=None),
    is_recurring: Optional[bool] = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    repo = TransactionRepository(db)
    filters = {
        "financial_year": financial_year,
        "month": month,
        "event_type": event_type,
        "bank_name": bank_name,
        "account_no": account_no,
        "search": search,
        "human_verified": human_verified,
        "is_recurring": is_recurring,
    }
    # Remove None values
    filters = {k: v for k, v in filters.items() if v is not None}

    docs, total = await repo.find_by_user_paginated(
        current_user.user_id, page=page, page_size=page_size, filters=filters
    )
    return ResponseEnvelope(data={
        "items": docs,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@router.get("/{transaction_id}", response_model=ResponseEnvelope[dict])
async def get_transaction(
    transaction_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    repo = TransactionRepository(db)
    txn = await repo.find_by_id(transaction_id)
    if not txn or txn.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    return ResponseEnvelope(data=txn.model_dump())


@router.patch("/{transaction_id}", response_model=ResponseEnvelope[dict])
async def update_transaction(
    transaction_id: str,
    body: TransactionUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    """Manual correction of AI classification."""
    repo = TransactionRepository(db)
    txn = await repo.find_by_id(transaction_id)
    if not txn or txn.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    before = txn.model_dump()

    update_data = body.model_dump(exclude_none=True)
    if update_data:
        from datetime import datetime, timezone
        update_data["updated_at"] = datetime.now(timezone.utc)
        if any(k in update_data for k in ["event_type", "event_subtype", "event_subtype_subtype"]):
            update_data["classification_source"] = "manual"
            update_data["human_verified"] = True

        await repo.update_by_id(transaction_id, update_data)

    # Write audit log
    audit_repo = AuditRepository(db)
    await audit_repo.log(
        actor_id=current_user.user_id,
        actor_role=current_user.role,
        action="TRANSACTION_CORRECTED",
        resource_type="transaction",
        resource_id=transaction_id,
        before={k: before.get(k) for k in ["event_type", "event_subtype"]},
        after=update_data,
    )

    return ResponseEnvelope(data={}, message="Transaction updated.")


@router.get("/export/csv", tags=["Transactions"])
async def export_transactions_csv(
    financial_year: Optional[str] = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    """Export all transactions as CSV."""
    from fastapi.responses import StreamingResponse
    import csv
    import io

    repo = TransactionRepository(db)
    filters = {"financial_year": financial_year} if financial_year else {}
    docs, _ = await repo.find_by_user_paginated(
        current_user.user_id, page=1, page_size=10000, filters=filters
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Date", "Description", "Debit", "Credit", "Balance",
        "Category", "Subcategory", "Bank", "Account No",
        "Financial Year", "AI Confidence", "Human Verified",
    ])
    for txn in docs:
        writer.writerow([
            str(txn.get("transaction_date", ""))[:10],
            txn.get("description", ""),
            txn.get("debit", 0),
            txn.get("credit", 0),
            txn.get("balance", 0),
            txn.get("event_type", ""),
            txn.get("event_subtype", ""),
            txn.get("bank_name", ""),
            txn.get("account_no", ""),
            txn.get("financial_year", ""),
            txn.get("ai_confidence", 0),
            txn.get("human_verified", False),
        ])

    output.seek(0)
    filename = f"transactions_{financial_year or 'all'}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
