"""
core/dependencies.py
---------------------
FastAPI Depends() factories.
All route dependencies are defined here for consistency and testability.
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.security import decode_access_token
from app.core.exceptions import AuthenticationError, InsufficientPermissionsError
from app.db.client import get_db

bearer_scheme = HTTPBearer(auto_error=False)


class CurrentUser:
    """Injected into routes via Depends(get_current_user)."""
    def __init__(self, user_id: str, role: str, org_id: Optional[str] = None):
        self.user_id = user_id
        self.role = role
        self.org_id = org_id

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_consultant(self) -> bool:
        return self.role in ("admin", "consultant")

    @property
    def is_client(self) -> bool:
        return self.role == "client"


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> CurrentUser:
    """
    Extract and validate JWT from Authorization header.
    Raises 401 if missing or invalid.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(
        user_id=payload["sub"],
        role=payload.get("role", "client"),
        org_id=payload.get("org_id"),
    )


async def require_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required.")
    return current_user


async def require_consultant(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if not current_user.is_consultant:
        raise HTTPException(status_code=403, detail="Consultant or admin access required.")
    return current_user


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[CurrentUser]:
    """Returns None instead of raising for optional auth routes."""
    if not credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload:
        return None
    return CurrentUser(
        user_id=payload["sub"],
        role=payload.get("role", "client"),
        org_id=payload.get("org_id"),
    )
