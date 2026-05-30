"""api/v1/auth.py — Authentication endpoints."""

from fastapi import APIRouter, Request, Depends, HTTPException
from loguru import logger

from app.core.dependencies import get_current_user, CurrentUser
from app.db.client import get_db
from app.repositories.user_repository import UserRepository, SessionRepository
from app.services.auth_service import AuthService
from app.schemas.auth import (
    SignupRequest, LoginRequest, RefreshRequest,
    TokenResponse, UserResponse,
)
from app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _get_auth_service(db=Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db), SessionRepository(db))


@router.post("/signup", response_model=ResponseEnvelope[dict])
async def signup(
    body: SignupRequest,
    svc: AuthService = Depends(_get_auth_service),
):
    user, tokens = await svc.signup(body)
    return ResponseEnvelope(
        data={"user": user.model_dump(), "tokens": tokens.model_dump()},
        message="Account created successfully.",
    )


@router.post("/login", response_model=ResponseEnvelope[dict])
async def login(
    request: Request,
    body: LoginRequest,
    svc: AuthService = Depends(_get_auth_service),
):
    ip = request.client.host if request.client else ""
    ua = request.headers.get("user-agent", "")
    user, tokens = await svc.login(body, ip=ip, device=ua)
    return ResponseEnvelope(
        data={"user": user.model_dump(), "tokens": tokens.model_dump()},
        message="Login successful.",
    )


@router.post("/refresh", response_model=ResponseEnvelope[TokenResponse])
async def refresh(
    body: RefreshRequest,
    svc: AuthService = Depends(_get_auth_service),
):
    tokens = await svc.refresh(body.refresh_token)
    return ResponseEnvelope(data=tokens, message="Token refreshed.")


@router.post("/logout", response_model=ResponseEnvelope[dict])
async def logout(
    body: RefreshRequest,
    svc: AuthService = Depends(_get_auth_service),
    current_user: CurrentUser = Depends(get_current_user),
):
    await svc.logout(body.refresh_token)
    return ResponseEnvelope(data={}, message="Logged out successfully.")


@router.get("/me", response_model=ResponseEnvelope[UserResponse])
async def get_me(
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    user_repo = UserRepository(db)
    user = await user_repo.find_by_id(current_user.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return ResponseEnvelope(data=UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        is_email_verified=user.is_email_verified,
        phone=user.phone,
    ))
