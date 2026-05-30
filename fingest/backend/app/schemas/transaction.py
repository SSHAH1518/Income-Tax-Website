"""schemas/transaction.py — Transaction API schemas (Phase 2 extended)."""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    income = "Income"
    expense = "Expense"
    investment_debit = "Investment Debit"
    investment_credit = "Investment Credit"


class EventSubtype(str, Enum):
    salary = "Salary"
    dividend = "Dividend"
    interest = "Interest"
    any_expense = "Any Expense"
    icici_demat = "ICICI Demat"
    axis_demat = "Axis Demat"
    mutual_funds = "Mutual Funds"
    bonds_fd = "Bonds/FD's"


class EventSubtypeSubtype(str, Enum):
    fds = "FD's"
    bonds = "Bonds"
    na = "NA"


class TransactionResponse(BaseModel):
    id: str
    user_id: str
    account_holder_name: str
    account_no: str
    bank_name: str
    transaction_date: datetime
    description: str
    cleaned_description: str
    debit: float
    credit: float
    balance: float
    event_type: str
    event_subtype: str
    event_subtype_subtype: str
    ai_confidence: float
    classification_source: str
    human_verified: bool
    is_recurring: bool
    is_internal_transfer: bool
    financial_year: str
    month: str
    tags: List[str]
    notes: str
    source_file: str
    created_at: datetime


class TransactionUpdateRequest(BaseModel):
    event_type: Optional[str] = None
    event_subtype: Optional[str] = None
    event_subtype_subtype: Optional[str] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None
    is_internal_transfer: Optional[bool] = None


# Stage 1 backward-compatible schemas
class AccountMetadata(BaseModel):
    account_holder_name: str = ""
    account_no: str = ""
    bank_name: str = ""


class ParsedTransaction(BaseModel):
    date: str = ""
    description: str = ""
    debit: float = 0.0
    credit: float = 0.0
    balance: float = 0.0


class AIClassification(BaseModel):
    event_type: str = "Expense"
    event_subtype: str = "Any Expense"
    event_subtype_subtype: str = "NA"
    confidence: float = 0.0


class RawTransactionCreate(BaseModel):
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


class NormalizedTransactionCreate(BaseModel):
    account_holder_name: str
    account_no: str
    transaction_date: str
    description: str
    event_type: str
    event_subtype: str
    event_subtype_subtype: str
    event_value: float
    balance: float
    source_file: str
    bank_name: str
    ai_confidence: float


class TransactionPreview(BaseModel):
    account_holder_name: str
    date: str
    description: str
    debit: float
    credit: float
    balance: float
    event_type: str
    event_subtype: str
    ai_confidence: float


class UploadResponse(BaseModel):
    success: bool
    message: str
    account_metadata: AccountMetadata
    total_transactions: int
    stored_raw: int
    stored_normalized: int
    preview: List[TransactionPreview]


class PaginatedTransactions(BaseModel):
    total: int
    page: int
    page_size: int
    transactions: List[dict]


class NormalizedTransactionResponse(BaseModel):
    id: str = Field(alias="_id")
    account_holder_name: str
    account_no: str
    transaction_date: str
    description: str
    event_type: str
    event_subtype: str
    event_subtype_subtype: str
    event_value: float
    balance: float
    source_file: str
    bank_name: str
    ai_confidence: float

    model_config = {"populate_by_name": True}


class RawTransactionResponse(BaseModel):
    id: str = Field(alias="_id")
    account_holder_name: str
    account_no: str

    model_config = {"populate_by_name": True}
