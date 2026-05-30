"""
tax_engine/slabs/slab_engine.py
--------------------------------
Deterministic Indian income tax slab computation.
FY 2024-25 slabs for both old and new regime.
"""

from typing import List, Tuple


# ── FY 2024-25 New Regime Slabs ───────────────────────────────────────────────
# Budget 2024 revised new regime
NEW_REGIME_SLABS_FY2024_25: List[Tuple[float, float, float]] = [
    # (up_to, from, rate)
    (300000, 0, 0.0),
    (700000, 300000, 0.05),
    (1000000, 700000, 0.10),
    (1200000, 1000000, 0.15),
    (1500000, 1200000, 0.20),
    (float("inf"), 1500000, 0.30),
]

# Standard deduction under new regime FY2024-25: ₹75,000
NEW_REGIME_STANDARD_DEDUCTION = 75000

# ── FY 2024-25 Old Regime Slabs ───────────────────────────────────────────────
OLD_REGIME_SLABS_FY2024_25: List[Tuple[float, float, float]] = [
    (250000, 0, 0.0),
    (500000, 250000, 0.05),
    (1000000, 500000, 0.20),
    (float("inf"), 1000000, 0.30),
]

OLD_REGIME_STANDARD_DEDUCTION = 50000

# Rebate u/s 87A (FY2024-25)
REBATE_87A_NEW_REGIME = 25000    # if taxable income <= 7L
REBATE_87A_OLD_REGIME = 12500    # if taxable income <= 5L

CESS_RATE = 0.04                  # 4% health & education cess


def compute_slab_tax(income: float, slabs: List[Tuple[float, float, float]]) -> float:
    """Compute tax from slab table."""
    tax = 0.0
    for upper, lower, rate in slabs:
        if income <= lower:
            break
        taxable_in_slab = min(income, upper) - lower
        tax += taxable_in_slab * rate
    return tax


def apply_87a_rebate(tax: float, taxable_income: float, regime: str) -> float:
    """Apply Section 87A rebate."""
    if regime == "new" and taxable_income <= 700000:
        return max(0.0, tax - REBATE_87A_NEW_REGIME)
    if regime == "old" and taxable_income <= 500000:
        return max(0.0, tax - REBATE_87A_OLD_REGIME)
    return tax


def compute_surcharge(tax: float, gross_income: float) -> float:
    """Surcharge applies on high income."""
    if gross_income > 50000000:     # > 5 crore
        return tax * 0.25
    elif gross_income > 20000000:   # > 2 crore
        return tax * 0.25
    elif gross_income > 10000000:   # > 1 crore
        return tax * 0.15
    elif gross_income > 5000000:    # > 50 lakh
        return tax * 0.10
    return 0.0


def compute_tax(
    gross_income: float,
    deductions: float,
    regime: str,
    is_senior_citizen: bool = False,
    financial_year: str = "2024-25",
) -> dict:
    """
    Full tax computation for given income, deductions, and regime.
    Returns a detailed breakdown dict.
    """
    if regime == "new":
        # New regime: standard deduction only, no other deductions
        standard_deduction = NEW_REGIME_STANDARD_DEDUCTION
        taxable_income = max(0.0, gross_income - standard_deduction)
        slabs = NEW_REGIME_SLABS_FY2024_25
    else:
        # Old regime: standard deduction + all 80C/80D etc.
        standard_deduction = OLD_REGIME_STANDARD_DEDUCTION
        taxable_income = max(0.0, gross_income - standard_deduction - deductions)
        slabs = OLD_REGIME_SLABS_FY2024_25

    slab_tax = compute_slab_tax(taxable_income, slabs)
    slab_tax = apply_87a_rebate(slab_tax, taxable_income, regime)
    surcharge = compute_surcharge(slab_tax, gross_income)
    total_before_cess = slab_tax + surcharge
    cess = total_before_cess * CESS_RATE
    total_tax = total_before_cess + cess

    return {
        "regime": regime,
        "gross_income": round(gross_income, 2),
        "standard_deduction": round(standard_deduction, 2),
        "other_deductions": round(deductions, 2) if regime == "old" else 0.0,
        "taxable_income": round(taxable_income, 2),
        "slab_tax": round(slab_tax, 2),
        "surcharge": round(surcharge, 2),
        "cess": round(cess, 2),
        "total_tax": round(total_tax, 2),
    }
