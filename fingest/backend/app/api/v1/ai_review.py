"""api/v1/ai_review.py — AI review queue endpoints."""

from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.core.dependencies import get_current_user, CurrentUser
from app.db.client import get_db
from app.repositories.analytics_repository import AIReviewRepository, AuditRepository
from app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/ai", tags=["AI Review"])


class CorrectionRequest(BaseModel):
    event_type: str
    event_subtype: str
    event_subtype_subtype: str = "NA"


@router.get("/review-queue", response_model=ResponseEnvelope[dict])
async def get_review_queue(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    repo = AIReviewRepository(db)
    items, total = await repo.get_pending(current_user.user_id, page, page_size)
    return ResponseEnvelope(data={
        "items": [i.model_dump() for i in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    })


@router.post("/review-queue/{item_id}/correct", response_model=ResponseEnvelope[dict])
async def correct_classification(
    item_id: str,
    body: CorrectionRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    repo = AIReviewRepository(db)
    item = await repo.find_by_id(item_id)
    if not item or item.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Review item not found.")

    correction = body.model_dump()
    await repo.mark_reviewed(item_id, correction, current_user.user_id)

    # Apply correction to the actual transaction
    if item.transaction_id:
        from app.repositories.transaction_repository import TransactionRepository
        txn_repo = TransactionRepository(db)
        await txn_repo.update_by_id(item.transaction_id, {
            "event_type": body.event_type,
            "event_subtype": body.event_subtype,
            "event_subtype_subtype": body.event_subtype_subtype,
            "classification_source": "manual",
            "human_verified": True,
        })

    # Audit log
    audit = AuditRepository(db)
    await audit.log(
        actor_id=current_user.user_id,
        actor_role=current_user.role,
        action="AI_CLASSIFICATION_CORRECTED",
        resource_type="ai_review_queue",
        resource_id=item_id,
        before=item.ai_classification,
        after=correction,
    )

    return ResponseEnvelope(data={}, message="Classification corrected.")


@router.post("/review-queue/{item_id}/skip", response_model=ResponseEnvelope[dict])
async def skip_review(
    item_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    repo = AIReviewRepository(db)
    await repo.update_by_id(item_id, {"status": "skipped"})
    return ResponseEnvelope(data={}, message="Item skipped.")
