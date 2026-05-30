"""
tests/conftest.py
-----------------
Shared pytest fixtures. All heavy external dependencies are mocked here
before any app module is imported, so tests run fully offline.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

sys.path.insert(0, str(Path(__file__).parent.parent))

# ── Mock all external packages before any app import ───────────────────────

def _mock(name, obj=None):
    m = obj or MagicMock()
    sys.modules.setdefault(name, m)
    return m

# bson (pymongo dependency)
bson_mod = _mock("bson")
bson_mod.ObjectId = MagicMock

# pymongo
_mock("pymongo")

# motor
motor_mod = _mock("motor")
_mock("motor.motor_asyncio", motor_mod)

# openai
openai_mod = _mock("openai")
openai_mod.AsyncOpenAI = MagicMock

# pdfplumber
_mock("pdfplumber")

# camelot
_mock("camelot")

# pandas
_mock("pandas")

import pytest

# ── Sample fixtures ──────────────────────────────────────────────────────────

@pytest.fixture
def sample_header_text():
    return (
        "HDFC Bank Limited\nAccount Statement\n"
        "Account Holder Name : Somin Shah\n"
        "Account No          : XXXX1234\n"
        "Period              : 01/01/2024 to 31/01/2024\n"
    )

@pytest.fixture
def sample_parsed_transactions():
    from app.schemas import ParsedTransaction
    return [
        ParsedTransaction(date="2024-01-01", description="NEFT SALARY INFOSYS LTD", debit=0, credit=85000.0, balance=102500.0),
        ParsedTransaction(date="2024-01-03", description="ATM WITHDRAWAL SBI 001", debit=5000.0, credit=0, balance=97500.0),
        ParsedTransaction(date="2024-01-05", description="NACH EMI HDFC HOME LOAN", debit=25000.0, credit=0, balance=72500.0),
    ]

@pytest.fixture
def sample_metadata():
    from app.schemas import AccountMetadata
    return AccountMetadata(
        account_holder_name="Somin Shah",
        account_no="XXXX1234",
        bank_name="HDFC",
    )
