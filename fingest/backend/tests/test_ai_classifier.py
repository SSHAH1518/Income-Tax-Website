"""
tests/test_ai_classifier.py
-----------------------------
Tests for the AI classification response parser and category validation.
These tests run fully offline — no OpenAI calls are made.
"""

import json
import pytest
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ai.classifier import _parse_ai_response, SAFE_DEFAULT
from app.schemas import ParsedTransaction


class TestParseAiResponse:

    def test_valid_income_salary(self):
        raw = json.dumps({
            "event_type": "Income",
            "event_subtype": "Salary",
            "event_subtype_subtype": "NA",
            "confidence": 0.97,
        })
        result = _parse_ai_response(raw)
        assert result.event_type == "Income"
        assert result.event_subtype == "Salary"
        assert result.event_subtype_subtype == "NA"
        assert result.confidence == 0.97

    def test_valid_expense(self):
        raw = json.dumps({
            "event_type": "Expense",
            "event_subtype": "Any Expense",
            "event_subtype_subtype": "NA",
            "confidence": 0.85,
        })
        result = _parse_ai_response(raw)
        assert result.event_type == "Expense"
        assert result.event_subtype == "Any Expense"

    def test_valid_investment_debit_mutual_funds(self):
        raw = json.dumps({
            "event_type": "Investment Debit",
            "event_subtype": "Mutual Funds",
            "event_subtype_subtype": "NA",
            "confidence": 0.92,
        })
        result = _parse_ai_response(raw)
        assert result.event_type == "Investment Debit"
        assert result.event_subtype == "Mutual Funds"

    def test_valid_investment_credit(self):
        raw = json.dumps({
            "event_type": "Investment Credit",
            "event_subtype": "Bonds/FD's",
            "event_subtype_subtype": "NA",
            "confidence": 0.88,
        })
        result = _parse_ai_response(raw)
        assert result.event_type == "Investment Credit"
        assert result.event_subtype == "Bonds/FD's"

    def test_interest_with_fds_subtype(self):
        raw = json.dumps({
            "event_type": "Income",
            "event_subtype": "Interest",
            "event_subtype_subtype": "FD's",
            "confidence": 0.91,
        })
        result = _parse_ai_response(raw)
        assert result.event_subtype == "Interest"
        assert result.event_subtype_subtype == "FD's"

    def test_interest_with_bonds_subtype(self):
        raw = json.dumps({
            "event_type": "Income",
            "event_subtype": "Interest",
            "event_subtype_subtype": "Bonds",
            "confidence": 0.89,
        })
        result = _parse_ai_response(raw)
        assert result.event_subtype_subtype == "Bonds"

    def test_invalid_event_type_returns_safe_default(self):
        raw = json.dumps({
            "event_type": "Shopping",  # not allowed
            "event_subtype": "Salary",
            "event_subtype_subtype": "NA",
            "confidence": 0.9,
        })
        result = _parse_ai_response(raw)
        assert result.event_type == SAFE_DEFAULT.event_type
        assert result.confidence == SAFE_DEFAULT.confidence

    def test_invalid_event_subtype_returns_safe_default(self):
        raw = json.dumps({
            "event_type": "Income",
            "event_subtype": "Groceries",  # not allowed
            "event_subtype_subtype": "NA",
            "confidence": 0.9,
        })
        result = _parse_ai_response(raw)
        assert result.event_type == SAFE_DEFAULT.event_type

    def test_invalid_subtype_subtype_coerced_to_na(self):
        raw = json.dumps({
            "event_type": "Income",
            "event_subtype": "Salary",
            "event_subtype_subtype": "RandomValue",  # invalid → NA
            "confidence": 0.9,
        })
        result = _parse_ai_response(raw)
        # Should coerce invalid subtype_subtype to NA (not return safe default)
        assert result.event_subtype_subtype == "NA"

    def test_corrupt_json_returns_safe_default(self):
        result = _parse_ai_response("this is not json at all }{")
        assert result.event_type == SAFE_DEFAULT.event_type
        assert result.confidence == SAFE_DEFAULT.confidence

    def test_empty_string_returns_safe_default(self):
        result = _parse_ai_response("")
        assert result.event_type == SAFE_DEFAULT.event_type

    def test_markdown_fenced_json_parsed_correctly(self):
        inner = json.dumps({
            "event_type": "Income",
            "event_subtype": "Dividend",
            "event_subtype_subtype": "NA",
            "confidence": 0.84,
        })
        fenced = f"```json\n{inner}\n```"
        result = _parse_ai_response(fenced)
        assert result.event_type == "Income"
        assert result.event_subtype == "Dividend"

    def test_confidence_clipped_to_float(self):
        raw = json.dumps({
            "event_type": "Expense",
            "event_subtype": "Any Expense",
            "event_subtype_subtype": "NA",
            "confidence": "0.75",  # string instead of float
        })
        result = _parse_ai_response(raw)
        assert result.confidence == 0.75

    def test_icici_demat_subtype(self):
        raw = json.dumps({
            "event_type": "Investment Debit",
            "event_subtype": "ICICI Demat",
            "event_subtype_subtype": "NA",
            "confidence": 0.93,
        })
        result = _parse_ai_response(raw)
        assert result.event_subtype == "ICICI Demat"

    def test_axis_demat_subtype(self):
        raw = json.dumps({
            "event_type": "Investment Credit",
            "event_subtype": "Axis Demat",
            "event_subtype_subtype": "NA",
            "confidence": 0.87,
        })
        result = _parse_ai_response(raw)
        assert result.event_subtype == "Axis Demat"
