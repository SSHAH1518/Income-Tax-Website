"""
services/normalization_service.py
----------------------------------
Post-parse normalization pipeline:
- Compute financial_year and month from transaction date
- Detect recurring transactions (salary, SIP, EMI)
- Detect internal transfers
- Link merchant entities

All functions are pure/stateless — no DB calls here.
DB writes happen in the upload service after normalization.
"""

import re
from datetime import datetime
from typing import List, Optional
from loguru import logger

from app.schemas.transaction import ParsedTransaction, AIClassification
from app.utils.date_normalizer import normalize_date


# ── Financial year helpers ────────────────────────────────────────────────────

def compute_financial_year(date_str: str) -> str:
    """
    Compute Indian financial year from a YYYY-MM-DD date string.
    April → March is one FY.
    e.g. 2024-01-15 → "2023-24", 2024-06-01 → "2024-25"
    """
    try:
        dt = datetime.strptime(date_str[:10], "%Y-%m-%d")
        if dt.month >= 4:
            return f"{dt.year}-{str(dt.year + 1)[2:]}"
        else:
            return f"{dt.year - 1}-{str(dt.year)[2:]}"
    except (ValueError, AttributeError):
        return ""


def compute_month(date_str: str) -> str:
    """Return YYYY-MM from a YYYY-MM-DD string."""
    try:
        return date_str[:7]
    except Exception:
        return ""


# ── Recurring detection ───────────────────────────────────────────────────────

# Keywords that signal recurring transactions
SALARY_KEYWORDS = {"salary", "sal cr", "sal credit", "payroll"}
EMI_KEYWORDS = {"emi", "loan", "nach emi", "nach dr", "housing loan"}
SIP_KEYWORDS = {"sip", "mutual fund", "mirae", "hdfc mf", "axis mf", "sbi mf", "nippon"}
RENT_KEYWORDS = {"rent", "house rent", "rental"}
SUBSCRIPTION_KEYWORDS = {"netflix", "amazon prime", "hotstar", "spotify", "jio"}


def detect_recurring(description: str, event_subtype: str) -> bool:
    """Heuristic: mark as recurring if description or subtype matches known patterns."""
    desc_lower = description.lower()

    if event_subtype == "Salary":
        return True
    if any(kw in desc_lower for kw in SALARY_KEYWORDS):
        return True
    if any(kw in desc_lower for kw in EMI_KEYWORDS):
        return True
    if any(kw in desc_lower for kw in SIP_KEYWORDS):
        return True
    if any(kw in desc_lower for kw in RENT_KEYWORDS):
        return True
    if any(kw in desc_lower for kw in SUBSCRIPTION_KEYWORDS):
        return True

    return False


# ── Internal transfer detection ───────────────────────────────────────────────

SELF_TRANSFER_KEYWORDS = {
    "self transfer", "own account", "transfer to self",
    "atm withdrawal", "cash withdrawal", "cash deposit",
}

NEFT_IMPS_RTGS = {"neft", "imps", "rtgs", "upi"}


def detect_internal_transfer(description: str, debit: float, credit: float) -> bool:
    """
    Heuristic for self-transfers.
    More sophisticated matching would compare against all user accounts.
    """
    desc_lower = description.lower()
    return any(kw in desc_lower for kw in SELF_TRANSFER_KEYWORDS)


# ── Merchant name cleaning ────────────────────────────────────────────────────

# Patterns to extract merchant name from UPI description
UPI_PATTERNS = [
    re.compile(r"upi[/-][\w]+[/-]([\w\s]+)[/-]", re.IGNORECASE),
    re.compile(r"pay to ([\w\s]+)\b", re.IGNORECASE),
    re.compile(r"payt[/-]([\w\s]+)[/-]", re.IGNORECASE),
]


def extract_merchant_name(description: str) -> Optional[str]:
    """Attempt to extract a clean merchant name from the transaction description."""
    for pattern in UPI_PATTERNS:
        match = pattern.search(description)
        if match:
            name = match.group(1).strip()
            if len(name) > 2:
                return name.title()
    return None


# ── Main normalization function ───────────────────────────────────────────────

def normalize_transaction_metadata(
    txn: ParsedTransaction,
    classification: AIClassification,
    user_id: str,
    document_id: str,
    account_holder_name: str,
    account_no: str,
    bank_name: str,
    source_file: str,
) -> dict:
    """
    Build the full normalized_transactions document dict from parsed + classified data.
    Returns a dict ready for MongoDB insertion.
    """
    from datetime import datetime, timezone

    date_iso = normalize_date(txn.date)
    financial_year = compute_financial_year(date_iso)
    month = compute_month(date_iso)

    # Parse date to datetime object
    try:
        txn_datetime = datetime.strptime(date_iso, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        txn_datetime = datetime.now(timezone.utc)

    event_value = txn.credit if txn.credit > 0 else txn.debit
    is_recurring = detect_recurring(txn.description, classification.event_subtype)
    is_transfer = detect_internal_transfer(txn.description, txn.debit, txn.credit)

    return {
        "user_id": user_id,
        "document_id": document_id,
        "account_holder_name": account_holder_name,
        "account_no": account_no,
        "bank_name": bank_name,
        "transaction_date": txn_datetime,
        "description": txn.description,
        "cleaned_description": txn.description,
        "debit": txn.debit,
        "credit": txn.credit,
        "balance": txn.balance,
        "currency": "INR",
        "event_type": classification.event_type,
        "event_subtype": classification.event_subtype,
        "event_subtype_subtype": classification.event_subtype_subtype,
        "ai_confidence": classification.confidence,
        "classification_source": "ai",
        "human_verified": False,
        "is_recurring": is_recurring,
        "is_internal_transfer": is_transfer,
        "financial_year": financial_year,
        "month": month,
        "tags": [],
        "notes": "",
        "tax_relevant": True,
        "taxable_amount": event_value,
        "tds_deducted": 0.0,
        "source_file": source_file,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
