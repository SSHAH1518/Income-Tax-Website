"""
tests/test_bank_detector.py
----------------------------
Tests for the keyword-based bank detection system.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.parsers.bank_detector import detect_bank


class TestBankDetector:

    def test_hdfc_detected(self):
        assert detect_bank("HDFC Bank Limited Statement of Account") == "HDFC"

    def test_hdfc_lowercase(self):
        assert detect_bank("hdfc bank") == "HDFC"

    def test_icici_detected(self):
        assert detect_bank("ICICI Bank Account Statement") == "ICICI"

    def test_icici_no_space(self):
        assert detect_bank("ICICIBank") == "ICICI"

    def test_sbi_full_name(self):
        assert detect_bank("State Bank of India") == "SBI"

    def test_sbi_abbrev(self):
        assert detect_bank("SBI Account Statement") == "SBI"

    def test_axis_detected(self):
        assert detect_bank("Axis Bank Limited") == "Axis"

    def test_kotak_detected(self):
        assert detect_bank("Kotak Mahindra Bank Statement") == "Kotak"

    def test_yes_bank(self):
        assert detect_bank("YES Bank Account Details") == "Yes"

    def test_pnb(self):
        assert detect_bank("Punjab National Bank") == "PNB"

    def test_indusind(self):
        assert detect_bank("IndusInd Bank Transaction Details") == "IndusInd"

    def test_unknown_bank(self):
        assert detect_bank("Some Random Corporation Statement") == "Unknown"

    def test_empty_string(self):
        assert detect_bank("") == "Unknown"

    def test_none_like_empty(self):
        assert detect_bank("   ") == "Unknown"

    def test_mixed_case(self):
        assert detect_bank("HDFC BANK limited\nStatement Period...") == "HDFC"

    def test_embedded_in_longer_text(self):
        text = """
        Account Statement
        ICICI Bank Limited
        Branch: Andheri West, Mumbai
        Customer Name: Rahul Mehta
        """
        assert detect_bank(text) == "ICICI"
