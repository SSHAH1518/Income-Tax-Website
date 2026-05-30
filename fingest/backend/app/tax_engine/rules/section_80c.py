"""tax_engine/rules/section_80c.py — Section 80C deduction detection."""

import re
from typing import List
from app.tax_engine.rules.base_rule import BaseTaxRule, DeductionResult, DeductionLineItem

# Keywords that signal 80C-eligible payments
SECTION_80C_KEYWORDS = {
    "lic": "LIC Premium",
    "life insurance": "Life Insurance Premium",
    "elss": "ELSS",
    "ppf": "PPF Contribution",
    "public provident": "PPF Contribution",
    "nsc": "NSC",
    "national savings": "NSC",
    "sukanya": "Sukanya Samriddhi",
    "tuition fee": "Tuition Fee",
    "school fee": "Tuition Fee",
    "home loan": "Home Loan Principal",
    "housing loan principal": "Home Loan Principal",
    "principal repayment": "Home Loan Principal",
    "tax saver fd": "Tax Saver FD",
    "5 year fd": "Tax Saver FD",
    "ulip": "ULIP",
}


class Section80CRule(BaseTaxRule):
    section = "80C"
    max_deduction = 150000.0  # ₹1.5 lakh

    def apply(self, transactions: List[dict], user_profile: dict = None) -> DeductionResult:
        total = 0.0
        items = []

        for txn in transactions:
            desc = txn.get("description", "").lower()
            debit = txn.get("debit", 0.0)
            credit = txn.get("credit", 0.0)

            # 80C payments are debits (outflows)
            amount = debit if debit > 0 else credit

            for keyword, label in SECTION_80C_KEYWORDS.items():
                if keyword in desc and amount > 0:
                    total += amount
                    items.append(DeductionLineItem(
                        description=label,
                        amount=amount,
                        section="80C",
                        transaction_date=str(txn.get("transaction_date", "")),
                    ))
                    break  # Don't double-count same transaction

        capped = self._cap(total)
        return DeductionResult(
            section="80C",
            detected_amount=round(total, 2),
            capped_amount=round(capped, 2),
            max_allowed=self.max_deduction,
            line_items=items,
        )
