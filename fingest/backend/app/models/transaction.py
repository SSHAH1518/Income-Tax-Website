"""
models/transaction.py
---------------------
MongoDB document schemas for transactions.
Extends Stage 1 with user_id, merchant linking, recurring detection,
financial year, and tax metadata.
"""

from datetime import datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class ClassificationSource(str, Enum):
    ai = "ai"
    manual = "manual"
    rule = "rule"


class RawTransactionModel(BaseModel):
    """Maps to 'RawTransactions' collection — unchanged from Stage 1, user_id added."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    document_id: str
    account_holder_name: str
    account_no: str
    raw_date: str
    raw_description: str
    raw_debit: float
    raw_credit: float
    raw_balance: float
    source_file: str
    bank_name: str
    extraction_status: str = "extracted"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class NormalizedTransactionModel(BaseModel):
    """Maps to 'normalized_transactions' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    document_id: str

    # Account info
    account_holder_name: str
    account_no: str
    bank_name: str

    # Transaction data
    transaction_date: datetime
    value_date: Optional[datetime] = None
    description: str
    cleaned_description: str = ""
    merchant_id: Optional[str] = None

    debit: float = 0.0
    credit: float = 0.0
    balance: float = 0.0
    currency: str = "INR"

    # AI Classification
    event_type: str
    event_subtype: str
    event_subtype_subtype: str = "NA"
    ai_confidence: float
    classification_source: ClassificationSource = ClassificationSource.ai
    human_verified: bool = False

    # Pattern detection
    is_recurring: bool = False
    recurring_group_id: Optional[str] = None
    is_internal_transfer: bool = False
    transfer_pair_id: Optional[str] = None

    # Time dimensions (precomputed for fast aggregation)
    financial_year: str = ""          # e.g. "2024-25"
    month: str = ""                    # e.g. "2024-01"

    # Tags and notes
    tags: List[str] = []
    notes: str = ""

    # Tax metadata
    tax_relevant: bool = True
    taxable_amount: float = 0.0
    tds_deducted: float = 0.0

    # Traceability
    source_file: str
    raw_transaction_id: Optional[str] = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class MerchantEntityModel(BaseModel):
    """Maps to 'merchant_entities' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    canonical_name: str
    aliases: List[str] = []
    category: str = ""
    subcategory: str = ""
    is_upi: bool = False
    upi_handles: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
