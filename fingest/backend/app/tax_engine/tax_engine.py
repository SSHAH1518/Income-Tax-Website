"""
tax_engine/tax_engine.py
-------------------------
Main tax computation orchestrator.
Aggregates income from transactions, detects deductions, computes tax for both regimes.
"""

from typing import List
from loguru import logger

from app.tax_engine.slabs.slab_engine import compute_tax
from app.tax_engine.rules.section_80c import Section80CRule
from app.tax_engine.rules.section_80d import Section80DRule
from app.models.tax import (
    TaxComputationModel, GrossIncomeBreakdown, DeductionBreakdown,
    TaxBreakdown, RegimeComparison, TaxConfidence,
)


class TaxEngine:
    def __init__(self, financial_year: str = "2024-25"):
        self.financial_year = financial_year
        self.rules = [
            Section80CRule(),
            Section80DRule(),
        ]

    def compute(
        self,
        user_id: str,
        transactions: List[dict],
        tds_deducted: float = 0.0,
        user_profile: dict = None,
    ) -> TaxComputationModel:
        """
        Full tax computation from transaction list.
        Returns a TaxComputationModel ready for MongoDB storage.
        """
        # ── Step 1: Aggregate income ──────────────────────────────────────────
        income = self._aggregate_income(transactions)

        # ── Step 2: Detect deductions ─────────────────────────────────────────
        deductions = self._detect_deductions(transactions, user_profile)

        # ── Step 3: Compute both regimes ──────────────────────────────────────
        gross = income.total
        total_deductions = deductions.total

        old = compute_tax(gross, total_deductions, "old", financial_year=self.financial_year)
        new = compute_tax(gross, 0, "new", financial_year=self.financial_year)

        recommended = "new" if new["total_tax"] <= old["total_tax"] else "old"
        savings = abs(old["total_tax"] - new["total_tax"])

        # ── Step 4: Build result ──────────────────────────────────────────────
        chosen = new  # default to new regime for display
        net_payable = max(0.0, chosen["total_tax"] - tds_deducted)

        result = TaxComputationModel(
            user_id=user_id,
            financial_year=self.financial_year,
            regime="new",
            gross_income=income,
            deductions=deductions,
            taxable_income=chosen["taxable_income"],
            tax_breakdown=TaxBreakdown(
                slab_tax=chosen["slab_tax"],
                surcharge=chosen["surcharge"],
                cess=chosen["cess"],
                total_tax=chosen["total_tax"],
                tds_already_deducted=tds_deducted,
                net_payable=net_payable,
            ),
            regime_comparison=RegimeComparison(
                old_regime_tax=old["total_tax"],
                new_regime_tax=new["total_tax"],
                recommended_regime=recommended,
                savings=round(savings, 2),
            ),
            confidence=TaxConfidence.estimate,
        )
        logger.info(
            f"Tax computed for {user_id} / {self.financial_year}: "
            f"new={new['total_tax']:.0f}, old={old['total_tax']:.0f}, "
            f"recommended={recommended}"
        )
        return result

    def _aggregate_income(self, transactions: List[dict]) -> GrossIncomeBreakdown:
        income = GrossIncomeBreakdown()
        for txn in transactions:
            event_type = txn.get("event_type", "")
            subtype = txn.get("event_subtype", "")
            credit = txn.get("credit", 0.0)

            if event_type != "Income":
                continue
            if subtype == "Salary":
                income.salary += credit
            elif subtype == "Interest":
                income.interest += credit
            elif subtype == "Dividend":
                income.dividend += credit
            else:
                income.other += credit

        # Round all fields
        income.salary = round(income.salary, 2)
        income.interest = round(income.interest, 2)
        income.dividend = round(income.dividend, 2)
        income.other = round(income.other, 2)
        return income

    def _detect_deductions(
        self, transactions: List[dict], user_profile: dict = None
    ) -> DeductionBreakdown:
        deductions = DeductionBreakdown()
        for rule in self.rules:
            result = rule.apply(transactions, user_profile)
            if rule.section == "80C":
                deductions.section_80c = result.capped_amount
            elif rule.section == "80D":
                deductions.section_80d = result.capped_amount
        return deductions
