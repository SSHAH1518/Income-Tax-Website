"""api/v1/tax.py — Tax estimation and computation endpoints."""

from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.core.dependencies import get_current_user, CurrentUser
from app.db.client import get_db
from app.repositories.transaction_repository import TransactionRepository
from app.tax_engine.tax_engine import TaxEngine
from app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/tax", tags=["Tax"])


def _current_fy() -> str:
    from datetime import datetime
    now = datetime.now()
    if now.month >= 4:
        return f"{now.year}-{str(now.year + 1)[2:]}"
    return f"{now.year - 1}-{str(now.year)[2:]}"


@router.get("/estimate", response_model=ResponseEnvelope[dict])
async def estimate_tax(
    financial_year: str = Query(default=None),
    regime: str = Query(default="new", pattern="^(old|new)$"),
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Estimate tax liability for the given financial year.
    Aggregates income from normalized_transactions and applies tax rules.
    """
    fy = financial_year or _current_fy()
    repo = TransactionRepository(db)

    # Fetch all transactions for this FY
    docs, _ = await repo.find_by_user_paginated(
        current_user.user_id,
        page=1,
        page_size=10000,
        filters={"financial_year": fy},
    )

    engine = TaxEngine(financial_year=fy)
    result = engine.compute(
        user_id=current_user.user_id,
        transactions=docs,
    )
    result.regime = regime

    return ResponseEnvelope(
        data=result.model_dump(),
        message=f"Tax estimate for {fy} ({regime} regime). This is an estimate only."
    )


@router.get("/regime-comparison", response_model=ResponseEnvelope[dict])
async def compare_regimes(
    financial_year: str = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    """Compare old vs new regime tax liability side by side."""
    fy = financial_year or _current_fy()
    repo = TransactionRepository(db)

    docs, _ = await repo.find_by_user_paginated(
        current_user.user_id, page=1, page_size=10000,
        filters={"financial_year": fy},
    )

    engine = TaxEngine(financial_year=fy)
    result = engine.compute(current_user.user_id, docs)

    return ResponseEnvelope(data={
        "financial_year": fy,
        "old_regime": {
            "taxable_income": result.tax_breakdown.slab_tax,
            "total_tax": result.regime_comparison.old_regime_tax,
        },
        "new_regime": {
            "taxable_income": result.taxable_income,
            "total_tax": result.regime_comparison.new_regime_tax,
        },
        "recommended": result.regime_comparison.recommended_regime,
        "savings_by_switching": result.regime_comparison.savings,
    })
