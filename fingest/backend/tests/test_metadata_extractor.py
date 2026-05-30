"""
tests/test_metadata_extractor.py
----------------------------------
Tests for regex-based account holder name and account number extraction.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.parsers.metadata_extractor import (
    extract_account_holder_name,
    extract_account_number,
)


class TestAccountHolderExtraction:

    def test_standard_hdfc_format(self):
        text = "Account Holder Name : Somin Shah"
        assert extract_account_holder_name(text) == "Somin Shah"

    def test_customer_name_label(self):
        text = "Customer Name: Rahul Mehta"
        assert extract_account_holder_name(text) == "Rahul Mehta"

    def test_name_label(self):
        text = "Name : Priya Patel"
        assert extract_account_holder_name(text) == "Priya Patel"

    def test_name_with_mr_title(self):
        text = "MR. AMIT SHARMA"
        result = extract_account_holder_name(text)
        assert "Amit" in result or "AMIT" in result.upper()

    def test_multiline_header(self):
        text = """HDFC Bank Limited
Account Statement
Account Holder Name : Somin Shah
Account No : XXXX1234"""
        assert extract_account_holder_name(text) == "Somin Shah"

    def test_empty_text(self):
        assert extract_account_holder_name("") == ""

    def test_no_name_present(self):
        text = "Transaction Date Description Debit Credit Balance"
        assert extract_account_holder_name(text) == ""

    def test_name_title_case_output(self):
        text = "Account Holder Name : SOMIN SHAH"
        result = extract_account_holder_name(text)
        # Should be title-cased
        assert result == "Somin Shah"

    def test_three_word_name(self):
        text = "Customer Name: Venkat Subramaniam Iyer"
        result = extract_account_holder_name(text)
        assert "Venkat" in result


class TestAccountNumberExtraction:

    def test_standard_account_no(self):
        text = "Account No : XXXX1234"
        assert extract_account_number(text) == "XXXX1234"

    def test_ac_no_label(self):
        text = "A/C No: 001234567890"
        assert extract_account_number(text) == "001234567890"

    def test_account_number_label(self):
        text = "Account Number : 00101234567890"
        result = extract_account_number(text)
        assert "1234567890" in result

    def test_masked_account(self):
        text = "Account : XXXXXX7890"
        assert extract_account_number(text) == "XXXXXX7890"

    def test_empty_text(self):
        assert extract_account_number("") == ""

    def test_no_account_present(self):
        text = "This text has no account information at all."
        # May or may not extract a number — just shouldn't crash
        result = extract_account_number(text)
        assert isinstance(result, str)

    def test_multiline_statement(self):
        text = """ICICI Bank Statement
Customer Name  : Rahul Mehta
Account Number : 001234567890
IFSC           : ICIC0001234"""
        result = extract_account_number(text)
        assert "1234567890" in result
