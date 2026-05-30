"""tax_engine/rules/base_rule.py — Abstract base for all tax deduction rules."""

from abc import ABC, abstractmethod
from typing import List
from pydantic import BaseModel


class DeductionLineItem(BaseModel):
    description: str
    amount: float
    section: str
    transaction_date: str = ""


class DeductionResult(BaseModel):
    section: str
    detected_amount: float
    capped_amount: float           # after applying statutory limit
    max_allowed: float
    line_items: List[DeductionLineItem] = []
    confidence: float = 1.0        # 1.0 = rule-based certainty


class BaseTaxRule(ABC):
    section: str = ""
    max_deduction: float = 0.0
    financial_year: str = ""

    @abstractmethod
    def apply(self, transactions: List[dict], user_profile: dict = None) -> DeductionResult:
        """
        Scan transactions and return detected deduction amount.
        transactions: list of normalized_transaction dicts.
        """
        ...

    def _cap(self, amount: float) -> float:
        if self.max_deduction > 0:
            return min(amount, self.max_deduction)
        return amount
