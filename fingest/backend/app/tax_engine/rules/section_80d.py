"""tax_engine/rules/section_80d.py — Section 80D (health insurance) detection."""

from typing import List
from app.tax_engine.rules.base_rule import BaseTaxRule, DeductionResult, DeductionLineItem

HEALTH_INSURANCE_KEYWORDS = [
    "health insurance", "mediclaim", "medical insurance",
    "star health", "hdfc ergo health", "icici lombard health",
    "max bupa", "aditya birla health", "niva bupa",
]


class Section80DRule(BaseTaxRule):
    section = "80D"
    max_deduction = 25000.0  # ₹25k self+family; ₹50k if senior citizen

    def apply(self, transactions: List[dict], user_profile: dict = None) -> DeductionResult:
        total = 0.0
        items = []

        # Check if senior citizen for higher limit
        is_senior = (user_profile or {}).get("is_senior_citizen", False)
        self.max_deduction = 50000.0 if is_senior else 25000.0

        for txn in transactions:
            desc = txn.get("description", "").lower()
            amount = txn.get("debit", 0.0)
            if not amount:
                continue
            if any(kw in desc for kw in HEALTH_INSURANCE_KEYWORDS):
                total += amount
                items.append(DeductionLineItem(
                    description="Health Insurance Premium",
                    amount=amount,
                    section="80D",
                    transaction_date=str(txn.get("transaction_date", "")),
                ))

        capped = self._cap(total)
        return DeductionResult(
            section="80D",
            detected_amount=round(total, 2),
            capped_amount=round(capped, 2),
            max_allowed=self.max_deduction,
            line_items=items,
        )
