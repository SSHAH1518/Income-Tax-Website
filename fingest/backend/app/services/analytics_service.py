"""
services/analytics_service.py
------------------------------
Analytics computation — runs inline after every upload.
No Celery/Redis required.
"""

from typing import Optional
from loguru import logger

from app.repositories.transaction_repository import TransactionRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    OverviewResponse, CashflowResponse, CashflowMonth,
    ExpenseBreakdownResponse, CategoryBreakdownItem,
)


class AnalyticsService:
    def __init__(
        self,
        txn_repo: TransactionRepository,
        analytics_repo: AnalyticsRepository,
    ):
        self.txn_repo = txn_repo
        self.analytics_repo = analytics_repo

    async def get_overview(self, user_id: str, financial_year: str) -> OverviewResponse:
        totals = await self.txn_repo.get_yearly_totals(user_id, financial_year)
        income = totals.get("total_income", 0.0)
        expense = totals.get("total_expense", 0.0)
        investments = totals.get("total_investment", 0.0)
        count = totals.get("count", 0)
        net = income - expense - investments
        savings_rate = (net / income * 100) if income > 0 else 0.0

        db = self.txn_repo.db
        doc_count = await db["uploaded_documents"].count_documents({"user_id": user_id})
        review_count = await db["ai_review_queue"].count_documents(
            {"user_id": user_id, "status": "pending"}
        )

        return OverviewResponse(
            financial_year=financial_year,
            total_income=round(income, 2),
            total_expense=round(expense, 2),
            total_investments=round(investments, 2),
            net_savings=round(net, 2),
            savings_rate=round(savings_rate, 1),
            transaction_count=count,
            documents_uploaded=doc_count,
            ai_review_pending=review_count,
        )

    async def get_cashflow(self, user_id: str, financial_year: str) -> CashflowResponse:
        monthly = await self.txn_repo.aggregate_by_month(user_id, financial_year)

        months = []
        yearly_income = 0.0
        yearly_expense = 0.0

        for m in monthly:
            income = m.get("total_income", 0.0)
            expense = m.get("total_expense", 0.0)
            inv = m.get("total_investment_debit", 0.0)
            yearly_income += income
            yearly_expense += expense
            months.append(CashflowMonth(
                month=m["_id"],
                total_income=round(income, 2),
                total_expense=round(expense, 2),
                total_investment_debit=round(inv, 2),
                net_cashflow=round(income - expense - inv, 2),
                transaction_count=m.get("transaction_count", 0),
            ))

        return CashflowResponse(
            financial_year=financial_year,
            months=months,
            yearly_income=round(yearly_income, 2),
            yearly_expense=round(yearly_expense, 2),
            yearly_net=round(yearly_income - yearly_expense, 2),
        )

    async def get_expense_breakdown(
        self,
        user_id: str,
        financial_year: str,
        month: Optional[str] = None,
    ) -> ExpenseBreakdownResponse:
        raw = await self.txn_repo.aggregate_expense_breakdown(user_id, financial_year, month)
        total = sum(r.get("total_amount", 0) for r in raw)
        breakdown = []
        for item in raw:
            amount = item.get("total_amount", 0.0)
            pct = (amount / total * 100) if total > 0 else 0.0
            breakdown.append(CategoryBreakdownItem(
                category=item["_id"].get("type", ""),
                subcategory=item["_id"].get("subtype", ""),
                amount=round(amount, 2),
                percentage=round(pct, 1),
                transaction_count=item.get("count", 0),
            ))

        return ExpenseBreakdownResponse(
            financial_year=financial_year,
            month=month,
            total_expense=round(total, 2),
            breakdown=breakdown,
        )

    async def recompute_cashflows(self, user_id: str, financial_year: str) -> None:
        """Recompute and upsert monthly cashflow snapshots."""
        monthly = await self.txn_repo.aggregate_by_month(user_id, financial_year)
        from datetime import datetime, timezone
        for m in monthly:
            data = {
                "user_id": user_id,
                "month": m["_id"],
                "financial_year": financial_year,
                "total_income": m.get("total_income", 0.0),
                "total_expense": m.get("total_expense", 0.0),
                "total_investment_debit": m.get("total_investment_debit", 0.0),
                "total_investment_credit": m.get("total_investment_credit", 0.0),
                "net_cashflow": (
                    m.get("total_income", 0.0)
                    - m.get("total_expense", 0.0)
                    - m.get("total_investment_debit", 0.0)
                ),
                "transaction_count": m.get("transaction_count", 0),
                "computed_at": datetime.now(timezone.utc),
            }
            await self.analytics_repo.upsert_month(user_id, m["_id"], data)
        logger.info(f"Cashflow snapshots updated: {user_id} / {financial_year}")
