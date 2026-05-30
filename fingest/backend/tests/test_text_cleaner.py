"""
tests/test_text_cleaner.py
---------------------------
Tests for the transaction description cleaner.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.text_cleaner import clean_description


class TestCleanDescription:

    def test_basic_description_unchanged(self):
        result = clean_description("NEFT SALARY INFOSYS LTD")
        assert result == "NEFT SALARY INFOSYS LTD"

    def test_strips_utr_number(self):
        raw = "NEFT SALARY UTR123456789012 INFOSYS"
        result = clean_description(raw)
        assert "UTR123456789012" not in result
        assert "INFOSYS" in result

    def test_strips_ref_number(self):
        raw = "UPI PAYMENT Ref No: 4098765432 SWIGGY"
        result = clean_description(raw)
        assert "4098765432" not in result
        assert "SWIGGY" in result

    def test_neft_code_prefix_stripped(self):
        raw = "NEFT/000123456789/SALARY HDFC"
        result = clean_description(raw)
        assert "000123456789" not in result
        assert "NEFT" in result

    def test_upi_code_prefix_stripped(self):
        raw = "UPI/0987654321/MERCHANT PAYMENT"
        result = clean_description(raw)
        assert "0987654321" not in result
        assert "UPI" in result

    def test_multiple_spaces_collapsed(self):
        result = clean_description("SALARY    INFOSYS   LTD")
        assert "  " not in result
        assert "INFOSYS" in result

    def test_leading_trailing_whitespace_stripped(self):
        result = clean_description("   SALARY INFOSYS LTD   ")
        assert result == result.strip()

    def test_control_chars_removed(self):
        result = clean_description("SALARY\x00INFOSYS\x1FLTD")
        assert "\x00" not in result
        assert "\x1F" not in result

    def test_empty_string(self):
        assert clean_description("") == ""

    def test_none_like_input(self):
        assert clean_description(None) == ""  # type: ignore

    def test_truncated_to_max_length(self):
        long_desc = "A" * 300
        result = clean_description(long_desc)
        assert len(result) <= 200

    def test_truncation_at_word_boundary(self):
        # Should not cut mid-word
        desc = " ".join(["WORD"] * 60)  # well over 200 chars
        result = clean_description(desc)
        assert not result.endswith("WOR")  # not mid-word
        assert len(result) <= 200

    def test_double_slashes_collapsed(self):
        result = clean_description("NEFT//SALARY//INFOSYS")
        assert "//" not in result

    def test_pipe_separators_collapsed(self):
        result = clean_description("SALARY||INFOSYS||LTD")
        assert "||" not in result

    def test_real_hdfc_narration(self):
        raw = "NEFT/HDFCR52024011500012345/SALARY INFOSYS LTD/UTR003456789012"
        result = clean_description(raw)
        assert isinstance(result, str)
        assert len(result) > 0
        assert "INFOSYS" in result or "SALARY" in result

    def test_upi_merchant_payment(self):
        raw = "UPI/234567891234/PAY TO SWIGGY FOOD DELIVERY/OKAXIS"
        result = clean_description(raw)
        assert isinstance(result, str)
        assert "SWIGGY" in result or "PAY" in result
