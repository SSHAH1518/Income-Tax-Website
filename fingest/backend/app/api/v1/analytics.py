"""api/v1/analytics.py — Analytics and dashboard endpoints."""

from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.core.dependencies import get_current_user, CurrentUser
from app.db.client import get_db
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.services.analytics_service import AnalyticsService
from app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _get_svc(db=Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(TransactionRepository(db), AnalyticsRepository(db))


def _current_fy() -> str:
    from datetime import datetime
    now = datetime.now()
    if now.month >= 4:
        return f"{now.year}-{str(now.year + 1)[2:]}"
    return f"{now.year - 1}-{str(now.year)[2:]}"


@router.get("/overview", response_model=ResponseEnvelope[dict])
async def get_overview(
    financial_year: str = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_get_svc),
):
    fy = financial_year or _current_fy()
    result = await svc.get_overview(current_user.user_id, fy)
    return ResponseEnvelope(data=result.model_dump())


@router.get("/cashflow", response_model=ResponseEnvelope[dict])
async def get_cashflow(
    financial_year: str = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_get_svc),
):
    fy = financial_year or _current_fy()
    result = await svc.get_cashflow(current_user.user_id, fy)
    return ResponseEnvelope(data=result.model_dump())


@router.get("/expense-breakdown", response_model=ResponseEnvelope[dict])
async def get_expense_breakdown(
    financial_year: str = Query(default=None),
    month: Optional[str] = Query(default=None),
    current_user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_get_svc),
):
    fy = financial_year or _current_fy()
    result = await svc.get_expense_breakdown(current_user.user_id, fy, month)
    return ResponseEnvelope(data=result.model_dump())
