"""Auth-related Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    remember_me: bool = False


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    session_jti: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=20)


class MessageResponse(BaseModel):
    message: str
    detail: Optional[str] = None


class RoleInfo(BaseModel):
    code: str
    name: str
    school_id: Optional[UUID] = None
    is_primary: bool = False


class UserMeResponse(BaseModel):
    id: UUID
    email: EmailStr
    first_name: str
    last_name: str
    display_name: Optional[str] = None
    status: str
    is_email_verified: bool
    preferred_theme: str
    roles: list[RoleInfo]
    last_login_at: Optional[datetime] = None


class DevTokenPayload(BaseModel):
    """Returned only in non-production when email cannot be sent yet."""

    message: str
    token: Optional[str] = None
