"""
models/investment.py
---------------------
MongoDB document schemas for investment tracking.
"""

from datetime import datetime, timezone
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class AssetType(str, Enum):
    equity = "equity"
    mutual_fund = "mutual_fund"
    ppf = "ppf"
    epf = "epf"
    nps = "nps"
    fd = "fd"
    rd = "rd"
    bond = "bond"


class GainType(str, Enum):
    stcg = "STCG"
    ltcg = "LTCG"


class HoldingModel(BaseModel):
    """Maps to 'holdings' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    asset_type: AssetType
    isin: Optional[str] = None
    symbol: Optional[str] = None
    name: str
    exchange: Optional[str] = None

    quantity: float = 0.0
    avg_cost: float = 0.0
    current_price: float = 0.0
    current_value: float = 0.0
    unrealized_gain: float = 0.0
    unrealized_gain_pct: float = 0.0
    holding_period_days: int = 0
    gain_type: Optional[GainType] = None

    financial_year: str = ""
    folio_number: Optional[str] = None
    demat_account: Optional[str] = None

    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class CapitalGainModel(BaseModel):
    """Maps to 'capital_gains' collection. One record per sell transaction (FIFO)."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    financial_year: str

    isin: Optional[str] = None
    symbol: Optional[str] = None
    name: str
    asset_type: AssetType
    gain_type: GainType

    buy_date: datetime
    sell_date: datetime
    quantity: float
    buy_price: float
    sell_price: float
    buy_value: float
    sell_value: float
    gain_amount: float
    grandfathered_cost: float = 0.0   # pre-Jan-2018 equity grandfathering

    # Tax computation
    tax_rate: float = 0.0
    estimated_tax: float = 0.0
    stt_paid: bool = True
    calculation_method: str = "FIFO"

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}


class FixedDepositModel(BaseModel):
    """Maps to 'fixed_deposits' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    bank_name: str
    account_no: Optional[str] = None
    principal: float
    interest_rate: float
    tenure_months: int
    start_date: datetime
    maturity_date: datetime
    maturity_amount: float
    interest_earned_ytd: float = 0.0
    tds_deducted_ytd: float = 0.0
    is_active: bool = True
    financial_year: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
