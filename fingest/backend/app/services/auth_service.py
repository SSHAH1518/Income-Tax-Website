"""
services/auth_service.py
------------------------
Authentication business logic: signup, login, token refresh, logout.
All password and token operations go through core/security.py.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from loguru import logger

from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, hash_token,
)
from app.core.config import get_settings
from app.core.exceptions import (
    InvalidCredentialsError, DuplicateError,
    AuthenticationError, NotFoundError,
)
from app.models.user import UserDocument, SessionDocument, UserRole
from app.repositories.user_repository import UserRepository, SessionRepository
from app.schemas.auth import SignupRequest, LoginRequest, TokenResponse, UserResponse

settings = get_settings()


class AuthService:
    def __init__(
        self,
        user_repo: UserRepository,
        session_repo: SessionRepository,
    ):
        self.user_repo = user_repo
        self.session_repo = session_repo

    async def signup(self, request: SignupRequest) -> tuple[UserResponse, TokenResponse]:
        """Register a new user. Returns user + tokens."""
        if await self.user_repo.email_exists(request.email):
            raise DuplicateError("An account with this email already exists.")

        user_doc = UserDocument(
            email=request.email,
            hashed_password=hash_password(request.password),
            full_name=request.full_name,
            role=request.role,
            phone=request.phone,
        )
        user_id = await self.user_repo.insert_one(user_doc.model_dump(exclude={"id"}))

        tokens = await self._issue_tokens(user_id, request.role.value)
        user_resp = UserResponse(
            id=user_id,
            email=request.email,
            full_name=request.full_name,
            role=request.role,
            is_active=True,
            is_email_verified=False,
            phone=request.phone,
        )
        logger.info(f"New user registered: {request.email} (role={request.role.value})")
        return user_resp, tokens

    async def login(self, request: LoginRequest, ip: str = "", device: str = "") -> tuple[UserResponse, TokenResponse]:
        """Authenticate user. Returns user + tokens."""
        user = await self.user_repo.find_by_email(request.email)
        if not user or not verify_password(request.password, user.hashed_password):
            raise InvalidCredentialsError()

        if not user.is_active:
            raise AuthenticationError("Account is deactivated.")

        user_id = str(user.id) if user.id else ""
        await self.user_repo.update_last_login(user_id)
        tokens = await self._issue_tokens(
            user_id, user.role.value,
            ip=ip, device=device,
        )

        user_resp = UserResponse(
            id=user_id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
            is_email_verified=user.is_email_verified,
            phone=user.phone,
        )
        logger.info(f"User logged in: {request.email}")
        return user_resp, tokens

    async def refresh(self, raw_refresh_token: str) -> TokenResponse:
        """Rotate refresh token and issue new access token."""
        token_hash = hash_token(raw_refresh_token)
        session = await self.session_repo.find_by_token_hash(token_hash)

        if not session:
            raise AuthenticationError("Invalid or expired refresh token.")
        if session.expires_at < datetime.now(timezone.utc):
            raise AuthenticationError("Refresh token has expired. Please log in again.")

        # Revoke old token
        await self.session_repo.revoke_token(token_hash)

        # Get user
        user = await self.user_repo.find_by_id(session.user_id)
        if not user or not user.is_active:
            raise AuthenticationError("User account not found or deactivated.")

        user_id = str(user.id) if user.id else session.user_id
        return await self._issue_tokens(user_id, user.role.value)

    async def logout(self, raw_refresh_token: str) -> None:
        """Revoke the refresh token."""
        token_hash = hash_token(raw_refresh_token)
        await self.session_repo.revoke_token(token_hash)

    async def _issue_tokens(
        self,
        user_id: str,
        role: str,
        org_id: Optional[str] = None,
        ip: str = "",
        device: str = "",
    ) -> TokenResponse:
        """Create access + refresh token pair and persist session."""
        access_token = create_access_token(subject=user_id, role=role, org_id=org_id)
        raw_refresh, refresh_hash = create_refresh_token()

        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.refresh_token_expire_days
        )
        session = SessionDocument(
            user_id=user_id,
            refresh_token_hash=refresh_hash,
            device_info=device,
            ip_address=ip,
            expires_at=expires_at,
        )
        await self.session_repo.insert_one(session.model_dump(exclude={"id"}))

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=settings.access_token_expire_minutes * 60,
        )
