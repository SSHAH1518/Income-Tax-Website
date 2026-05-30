"""
models/user.py
--------------
MongoDB document schemas for users and sessions.
These are the canonical data shapes stored in MongoDB.
"""

from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, EmailStr
from enum import Enum


class UserRole(str, Enum):
    admin = "admin"
    consultant = "consultant"
    client = "client"


class TaxRegime(str, Enum):
    old = "old"
    new = "new"


class UserPreferences(BaseModel):
    tax_regime: TaxRegime = TaxRegime.new
    financial_year_start_month: int = 4  # April
    default_currency: str = "INR"
    notifications_enabled: bool = True


class UserDocument(BaseModel):
    """Maps to 'users' collection."""
    id: Optional[str] = Field(default=None, alias="_id")
    email: str
    hashed_password: str
    full_name: str
    phone: Optional[str] = None
    role: UserRole = UserRole.client
    is_active: bool = True
    is_email_verified: bool = False
    pan_number: Optional[str] = None       # encrypted at rest in production
    consultant_id: Optional[str] = None    # set if role=client
    organization_id: Optional[str] = None
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_login_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class SessionDocument(BaseModel):
    """Maps to 'sessions' collection. Stores refresh token hashes."""
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    refresh_token_hash: str       # SHA256 of raw token — never store raw
    device_info: Optional[str] = None
    ip_address: Optional[str] = None
    expires_at: datetime
    revoked: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
