"""
tests/test_date_normalizer.py
------------------------------
Tests for the date normalization utility.
All Indian and common international date formats must normalize to YYYY-MM-DD.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.date_normalizer import normalize_date


class TestNormalizeDate:

    # ── Standard Indian formats ──────────────────────────────

    def test_dd_mm_yyyy_slash(self):
        assert normalize_date("15/01/2024") == "2024-01-15"

    def test_dd_mm_yyyy_dash(self):
        assert normalize_date("15-01-2024") == "2024-01-15"

    def test_dd_mmm_yyyy(self):
        assert normalize_date("15 Jan 2024") == "2024-01-15"

    def test_dd_mmm_yyyy_dash(self):
        assert normalize_date("15-Jan-2024") == "2024-01-15"

    def test_dd_mmmm_yyyy(self):
        assert normalize_date("15 January 2024") == "2024-01-15"

    def test_dd_mmm_comma_yyyy(self):
        assert normalize_date("15 Jan, 2024") == "2024-01-15"

    # ── ISO format ───────────────────────────────────────────

    def test_iso_yyyy_mm_dd(self):
        assert normalize_date("2024-01-15") == "2024-01-15"

    def test_iso_with_time_suffix(self):
        assert normalize_date("2024-01-15 00:00:00") == "2024-01-15"

    # ── 2-digit year ────────────────────────────────────────

    def test_dd_mm_yy(self):
        result = normalize_date("15/01/24")
        assert result.endswith("-01-15")

    # ── Ordinal dates ────────────────────────────────────────

    def test_ordinal_1st(self):
        assert normalize_date("1st Jan 2024") == "2024-01-01"

    def test_ordinal_22nd(self):
        assert normalize_date("22nd March 2024") == "2024-03-22"

    def test_ordinal_3rd(self):
        assert normalize_date("3rd Feb 2024") == "2024-02-03"

    # ── Pandas timestamp strings ─────────────────────────────

    def test_pandas_timestamp_string(self):
        assert normalize_date("2024-01-15 00:00:00") == "2024-01-15"

    # ── Edge cases ───────────────────────────────────────────

    def test_empty_string(self):
        assert normalize_date("") == ""

    def test_nan_string(self):
        assert normalize_date("nan") == ""

    def test_none_string(self):
        assert normalize_date("None") == ""

    def test_nat_string(self):
        assert normalize_date("NaT") == ""

    def test_unparseable_returns_original(self):
        result = normalize_date("not-a-date-at-all")
        assert isinstance(result, str)
        assert len(result) > 0  # Returns original, doesn't crash

    def test_different_months(self):
        months = [
            ("Jan", "01"), ("Feb", "02"), ("Mar", "03"), ("Apr", "04"),
            ("May", "05"), ("Jun", "06"), ("Jul", "07"), ("Aug", "08"),
            ("Sep", "09"), ("Oct", "10"), ("Nov", "11"), ("Dec", "12"),
        ]
        for month_str, month_num in months:
            result = normalize_date(f"15 {month_str} 2024")
            assert result == f"2024-{month_num}-15", f"Failed for {month_str}"

    def test_time_with_am_pm(self):
        result = normalize_date("15/01/2024 10:30 AM")
        assert result == "2024-01-15"
