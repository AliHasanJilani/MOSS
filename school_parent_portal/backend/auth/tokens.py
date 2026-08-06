"""JWT access and refresh token helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Optional
from uuid import UUID

import jwt

from backend.config import get_settings

TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"


class TokenError(Exception):
    """Raised when a JWT cannot be validated."""


def _now() -> datetime:
    return datetime.now(UTC)


def create_access_token(
    *,
    user_id: UUID,
    session_jti: str,
    roles: list[str],
    school_ids: list[str],
    expires_minutes: Optional[int] = None,
) -> str:
    settings = get_settings()
    expire = _now() + timedelta(
        minutes=expires_minutes or settings.access_token_expire_minutes
    )
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "type": TOKEN_TYPE_ACCESS,
        "jti": session_jti,
        "roles": roles,
        "school_ids": school_ids,
        "exp": expire,
        "iat": _now(),
    }
    return jwt.encode(
        payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )


def create_refresh_token(
    *,
    user_id: UUID,
    session_jti: str,
    remember_me: bool = False,
) -> str:
    settings = get_settings()
    days = (
        settings.remember_me_expire_days
        if remember_me
        else settings.refresh_token_expire_days
    )
    expire = _now() + timedelta(days=days)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "type": TOKEN_TYPE_REFRESH,
        "jti": session_jti,
        "exp": expire,
        "iat": _now(),
    }
    return jwt.encode(
        payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )


def decode_token(token: str, *, expected_type: Optional[str] = None) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc

    if expected_type and payload.get("type") != expected_type:
        raise TokenError(f"Expected token type {expected_type}")
    return payload
