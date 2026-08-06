"""Authentication HTTP routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.auth.deps import CurrentAuth, get_auth_service
from backend.models.user import User
from backend.schemas.auth import (
    DevTokenPayload,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    ResetPasswordRequest,
    RoleInfo,
    TokenResponse,
    UserMeResponse,
    VerifyEmailRequest,
)
from backend.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)


def _client_ip(request: Request) -> Optional[str]:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def _user_to_me(user: User, service: AuthService) -> UserMeResponse:
    roles: list[RoleInfo] = []
    for assignment in service._active_roles(user):
        roles.append(
            RoleInfo(
                code=assignment.role.code.value,
                name=assignment.role.name,
                school_id=assignment.school_id,
                is_primary=assignment.is_primary,
            )
        )
    return UserMeResponse(
        id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        display_name=user.display_name,
        status=user.status.value,
        is_email_verified=user.is_email_verified,
        preferred_theme=user.preferred_theme,
        roles=roles,
        last_login_at=user.last_login_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(
    body: LoginRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    result = service.login(
        email=body.email,
        password=body.password,
        remember_me=body.remember_me,
        user_agent=request.headers.get("user-agent"),
        ip_address=_client_ip(request),
    )
    return TokenResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        token_type=result["token_type"],
        expires_in=result["expires_in"],
        session_jti=result["session_jti"],
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    body: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    result = service.refresh(body.refresh_token)
    return TokenResponse(**result)


@router.post("/logout", response_model=MessageResponse)
def logout(
    body: LogoutRequest,
    service: AuthService = Depends(get_auth_service),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> MessageResponse:
    access = credentials.credentials if credentials else None
    service.logout(access_token=access, refresh_token=body.refresh_token)
    return MessageResponse(message="Logged out")


@router.post("/forgot-password", response_model=DevTokenPayload)
def forgot_password(
    body: ForgotPasswordRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> DevTokenPayload:
    token = service.request_password_reset(
        body.email, ip_address=_client_ip(request)
    )
    return DevTokenPayload(
        message="If the account exists, a reset link has been sent.",
        token=token,
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    body: ResetPasswordRequest,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    service.reset_password(body.token, body.new_password)
    return MessageResponse(message="Password updated")


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(
    body: VerifyEmailRequest,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    service.verify_email(body.token)
    return MessageResponse(message="Email verified")


@router.get("/me", response_model=UserMeResponse)
def me(
    auth: CurrentAuth,
    service: AuthService = Depends(get_auth_service),
) -> UserMeResponse:
    return _user_to_me(auth.user, service)


@router.get("/session", response_model=MessageResponse)
def session_status(auth: CurrentAuth) -> MessageResponse:
    return MessageResponse(
        message="Session active",
        detail=f"jti={auth.session.jti}",
    )
