"""
tests/test_schemas.py
----------------------
Tests for Pydantic schema validation, defaults, and enum enforcement.
"""

import pytest
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.schemas.transaction import (
    AccountMetadata,
    ParsedTransaction,
    AIClassification,
    RawTransactionCreate,
    NormalizedTransactionCreate,
    TransactionPreview,
    UploadResponse,
    EventType,
    EventSubtype,
    EventSubtypeSubtype,
)


class TestAccountMetadata:

    def test_defaults_to_empty_strings(self):
        meta = AccountMetadata()
        assert meta.account_holder_name == ""
        assert meta.account_no == ""
        assert meta.bank_name == ""

    def test_populated(self):
        meta = AccountMetadata(
            account_holder_name="Somin Shah",
            account_no="XXXX1234",
            bank_name="HDFC",
        )
        assert meta.account_holder_name == "Somin Shah"
        assert meta.account_no == "XXXX1234"
        assert meta.bank_name == "HDFC"


class TestParsedTransaction:

    def test_defaults(self):
        txn = ParsedTransaction()
        assert txn.date == ""
        assert txn.description == ""
        assert txn.debit == 0.0
        assert txn.credit == 0.0
        assert txn.balance == 0.0

    def test_debit_transaction(self):
        txn = ParsedTransaction(
            date="2024-01-15",
            description="ATM WITHDRAWAL",
            debit=5000.0,
            balance=45000.0,
        )
        assert txn.debit == 5000.0
        assert txn.credit == 0.0

    def test_credit_transaction(self):
        txn = ParsedTransaction(
            date="2024-01-01",
            description="SALARY CREDIT",
            credit=85000.0,
            balance=95000.0,
        )
        assert txn.credit == 85000.0
        assert txn.debit == 0.0


class TestAIClassification:

    def test_defaults(self):
        cls = AIClassification()
        assert cls.event_type == "Expense"
        assert cls.event_subtype == "Any Expense"
        assert cls.event_subtype_subtype == "NA"
        assert cls.confidence == 0.0

    def test_income_classification(self):
        cls = AIClassification(
            event_type="Income",
            event_subtype="Salary",
            event_subtype_subtype="NA",
            confidence=0.97,
        )
        assert cls.event_type == "Income"
        assert cls.confidence == 0.97


class TestRawTransactionCreate:

    def test_required_fields(self):
        doc = RawTransactionCreate(
            account_holder_name="Somin Shah",
            account_no="XXXX1234",
            raw_date="2024-01-15",
            raw_description="SALARY CREDIT",
            raw_debit=0.0,
            raw_credit=85000.0,
            raw_balance=95000.0,
            source_file="jan_statement.pdf",
            bank_name="HDFC",
        )
        assert doc.extraction_status == "extracted"
        assert isinstance(doc.created_at, datetime)

    def test_model_dump_serializable(self):
        doc = RawTransactionCreate(
            account_holder_name="Test User",
            account_no="000123",
            raw_date="2024-01-01",
            raw_description="TEST",
            raw_debit=0.0,
            raw_credit=100.0,
            raw_balance=100.0,
            source_file="test.pdf",
            bank_name="Test Bank",
        )
        d = doc.model_dump()
        assert d["account_holder_name"] == "Test User"
        assert "created_at" in d


class TestNormalizedTransactionCreate:

    def test_all_fields(self):
        doc = NormalizedTransactionCreate(
            account_holder_name="Somin Shah",
            account_no="XXXX1234",
            transaction_date="2024-01-01",
            description="NEFT SALARY INFOSYS LTD",
            event_type="Income",
            event_subtype="Salary",
            event_subtype_subtype="NA",
            event_value=85000.0,
            balance=95000.0,
            source_file="jan.pdf",
            bank_name="HDFC",
            ai_confidence=0.97,
        )
        assert doc.event_type == "Income"
        assert doc.ai_confidence == 0.97
        assert isinstance(doc.created_at, datetime)


class TestEventTypeEnum:

    def test_all_event_types_present(self):
        values = {e.value for e in EventType}
        assert "Income" in values
        assert "Expense" in values
        assert "Investment Debit" in values
        assert "Investment Credit" in values

    def test_all_subtypes_present(self):
        values = {e.value for e in EventSubtype}
        assert "Salary" in values
        assert "Dividend" in values
        assert "Interest" in values
        assert "Any Expense" in values
        assert "ICICI Demat" in values
        assert "Axis Demat" in values
        assert "Mutual Funds" in values
        assert "Bonds/FD's" in values

    def test_subtype_subtype_values(self):
        values = {e.value for e in EventSubtypeSubtype}
        assert "FD's" in values
        assert "Bonds" in values
        assert "NA" in values
