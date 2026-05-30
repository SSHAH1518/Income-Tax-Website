"""schemas/analytics.py — Analytics API response schemas."""

from pydantic import BaseModel
from typing import List, Optional


class CashflowMonth(BaseModel):
    month: str
    total_income: float
    total_expense: float
    total_investment_debit: float
    net_cashflow: float
    transaction_count: int


class CashflowResponse(BaseModel):
    financial_year: str
    months: List[CashflowMonth]
    yearly_income: float
    yearly_expense: float
    yearly_net: float


class CategoryBreakdownItem(BaseModel):
    category: str
    subcategory: str
    amount: float
    percentage: float
    transaction_count: int


class ExpenseBreakdownResponse(BaseModel):
    financial_year: str
    month: Optional[str]
    total_expense: float
    breakdown: List[CategoryBreakdownItem]


class OverviewResponse(BaseModel):
    financial_year: str
    total_income: float
    total_expense: float
    total_investments: float
    net_savings: float
    savings_rate: float
    transaction_count: int
    documents_uploaded: int
    ai_review_pending: int


class TaxEstimateResponse(BaseModel):
    financial_year: str
    regime: str
    taxable_income: float
    estimated_tax: float
    tds_deducted: float
    net_payable: float
    recommended_regime: str
    savings_by_switching: float
