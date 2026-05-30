"""
models/tax.py
-------------
MongoDB document schemas for tax computation and AIS reconciliation.
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict
from pydantic import BaseModel, Field
from enum import Enum


class TaxConfidence(str, Enum):
    estimate = "estimate"
    reviewed = "reviewed"
    final = "final"


class GrossIncomeBreakdown(BaseModel):
    salary: float = 0.0
    interest: float = 0.0
    dividend: float = 0.0
    rental: float = 0.0
    capital_gains_stcg: float = 0.0
    capital_gains_ltcg: float = 0.0
    other: float = 0.0

    @property
    def total(self) -> float:
        return (self.salary + self.interest + self.dividend +
                self.rental + self.capital_gains_stcg +
                self.capital_gains_ltcg + self.other)


class DeductionBreakdown(BaseModel):
    section_80c: float = 0.0
    section_80d: float = 0.0
    section_80ccd_1b: float = 0.0
    section_24b: float = 0.0
    hra_exemption: float = 0.0
    standard_deduction: float = 0.0
    other: float = 0.0

    @property
    def total(self) -> float:
        return (self.section_80c + self.section_80d + self.section_80ccd_1b +
                self.section_24b + self.hra_exemption + self.standard_deduction + self.other)


class TaxBreakdown(BaseModel):
    slab_tax: float = 0.0
    surcharge: float = 0.0
    cess: float = 0.0
    total_tax: float = 0.0
    tds_already_deducted: float = 0.0
    advance_tax_paid: float = 0.0
    net_payable: float = 0.0


class RegimeComparison(BaseModel):
    old_regime_tax: float = 0.0
    new_regime_tax: float = 0.0
    recommended_regime: str = "new"
    savings: float = 0.0


class TaxComputationModel(BaseModel):
    """Maps to 'tax_computations' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    financial_year: str
    regime: str = "new"
    computed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    gross_income: GrossIncomeBreakdown = Field(default_factory=GrossIncomeBreakdown)
    deductions: DeductionBreakdown = Field(default_factory=DeductionBreakdown)
    taxable_income: float = 0.0
    tax_breakdown: TaxBreakdown = Field(default_factory=TaxBreakdown)
    regime_comparison: RegimeComparison = Field(default_factory=RegimeComparison)

    confidence: TaxConfidence = TaxConfidence.estimate
    reviewed_by: Optional[str] = None
    notes: str = ""

    model_config = {"populate_by_name": True}


class AISEntryModel(BaseModel):
    """Maps to 'ais_entries' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    financial_year: str
    source: str = "AIS"                  # AIS | 26AS
    transaction_type: str                # SALARY | INTEREST | DIVIDEND etc.
    payer_name: str = ""
    payer_tan: str = ""
    amount: float
    tds_deducted: float = 0.0
    reported_date: Optional[datetime] = None
    reconciliation_status: str = "unmatched"  # matched|unmatched|disputed
    matched_transaction_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
