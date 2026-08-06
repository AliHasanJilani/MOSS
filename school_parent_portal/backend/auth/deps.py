"""FastAPI auth dependencies and RBAC guards."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Callable, Optional

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.models.enums import RoleCode
from backend.models.user import LoginSession, User
from backend.services.auth_service import AuthService
from backend.utils.exceptions import ForbiddenError, UnauthorizedError

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthContext:
    user: User
    session: LoginSession
    roles: list[str]
    school_ids: list[str]
    token_payload: dict


def get_db(session: Session = Depends(get_session)) -> Session:
    return session


def get_auth_service(session: Session = Depends(get_db)) -> AuthService:
    return AuthService(session)


def _extract_bearer(
    credentials: Optional[HTTPAuthorizationCredentials],
    authorization: Optional[str],
) -> str:
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    raise UnauthorizedError("Missing bearer token")


def get_current_auth(
    request: Request,
    service: AuthService = Depends(get_auth_service),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    authorization: Optional[str] = Header(default=None),
) -> AuthContext:
    token = _extract_bearer(credentials, authorization)
    user, login_session, payload = service.validate_access_token(token)
    ctx = AuthContext(
        user=user,
        session=login_session,
        roles=list(payload.get("roles") or service.role_codes(user)),
        school_ids=list(payload.get("school_ids") or service.school_ids(user)),
        token_payload=payload,
    )
    request.state.auth = ctx
    return ctx


def get_current_user(auth: AuthContext = Depends(get_current_auth)) -> User:
    return auth.user


def require_roles(*allowed: RoleCode) -> Callable[..., AuthContext]:
    """Dependency factory enforcing one of the given roles (super_admin always passes)."""
    allowed_set = set(allowed)

    def _dependency(auth: AuthContext = Depends(get_current_auth)) -> AuthContext:
        codes = {RoleCode(c) for c in auth.roles}
        if RoleCode.SUPER_ADMIN in codes:
            return auth
        if not codes.intersection(allowed_set):
            raise ForbiddenError("Insufficient role")
        return auth

    return _dependency


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentAuth = Annotated[AuthContext, Depends(get_current_auth)]
DbSession = Annotated[Session, Depends(get_db)]
