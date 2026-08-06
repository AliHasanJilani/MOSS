"""Authentication and session business logic."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.auth.passwords import hash_password, verify_password
from backend.auth.security import generate_token, hash_token
from backend.auth.tokens import (
    TOKEN_TYPE_ACCESS,
    TOKEN_TYPE_REFRESH,
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from backend.config import get_settings
from backend.models.enums import RoleCode, UserStatus
from backend.models.user import (
    EmailVerificationToken,
    LoginSession,
    PasswordResetToken,
    Role,
    User,
    UserRoleAssignment,
)
from backend.utils.exceptions import AppError, ForbiddenError, UnauthorizedError


def _utcnow() -> datetime:
    return datetime.now(UTC)


class AuthService:
    """Login, logout, refresh, password reset, email verification."""

    def __init__(self, session: Session):
        self.session = session
        self.settings = get_settings()

    def get_user_by_email(self, email: str) -> Optional[User]:
        stmt = (
            select(User)
            .where(User.email == email.lower().strip(), User.deleted_at.is_(None))
            .options(
                selectinload(User.role_assignments).selectinload(UserRoleAssignment.role)
            )
        )
        return self.session.scalar(stmt)

    def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        stmt = (
            select(User)
            .where(User.id == user_id, User.deleted_at.is_(None))
            .options(
                selectinload(User.role_assignments).selectinload(UserRoleAssignment.role)
            )
        )
        return self.session.scalar(stmt)

    def _active_roles(self, user: User) -> list[UserRoleAssignment]:
        return [a for a in user.role_assignments if a.deleted_at is None]

    def role_codes(self, user: User) -> list[str]:
        return [a.role.code.value for a in self._active_roles(user)]

    def school_ids(self, user: User) -> list[str]:
        return [
            str(a.school_id)
            for a in self._active_roles(user)
            if a.school_id is not None
        ]

    def login(
        self,
        *,
        email: str,
        password: str,
        remember_me: bool = False,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> dict:
        user = self.get_user_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        if user.status != UserStatus.ACTIVE:
            raise ForbiddenError(f"Account is {user.status.value}")
        if not self._active_roles(user):
            raise ForbiddenError("No roles assigned")

        jti = generate_token(24)
        refresh = create_refresh_token(
            user_id=user.id, session_jti=jti, remember_me=remember_me
        )
        refresh_days = (
            self.settings.remember_me_expire_days
            if remember_me
            else self.settings.refresh_token_expire_days
        )
        expires_at = _utcnow() + timedelta(days=refresh_days)
        session_row = LoginSession(
            user_id=user.id,
            jti=jti,
            refresh_token_hash=hash_token(refresh),
            user_agent=user_agent,
            ip_address=ip_address,
            remember_login=remember_me,
            expires_at=expires_at,
            last_seen_at=_utcnow(),
        )
        self.session.add(session_row)
        user.last_login_at = _utcnow()
        user.remember_login = remember_me
        self.session.flush()

        access = create_access_token(
            user_id=user.id,
            session_jti=jti,
            roles=self.role_codes(user),
            school_ids=self.school_ids(user),
        )
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": self.settings.access_token_expire_minutes * 60,
            "session_jti": jti,
            "user": user,
        }

    def _get_session_by_jti(self, jti: str) -> Optional[LoginSession]:
        return self.session.scalar(
            select(LoginSession).where(LoginSession.jti == jti)
        )

    def _assert_session_active(self, login_session: LoginSession) -> None:
        now = _utcnow()
        if login_session.revoked_at is not None:
            raise UnauthorizedError("Session revoked")

        expires = login_session.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < now:
            raise UnauthorizedError("Session expired")

        last_seen = login_session.last_seen_at or login_session.created_at
        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=UTC)
        idle = now - last_seen
        if login_session.remember_login:
            timeout = timedelta(days=self.settings.remember_me_expire_days)
        else:
            timeout = timedelta(minutes=self.settings.session_timeout_minutes)
        if idle > timeout:
            login_session.revoked_at = now
            self.session.flush()
            raise UnauthorizedError("Session timed out")

    def touch_session(self, jti: str) -> LoginSession:
        login_session = self._get_session_by_jti(jti)
        if login_session is None:
            raise UnauthorizedError("Invalid session")
        self._assert_session_active(login_session)
        login_session.last_seen_at = _utcnow()
        self.session.flush()
        return login_session

    def validate_access_token(self, token: str) -> tuple[User, LoginSession, dict]:
        try:
            payload = decode_token(token, expected_type=TOKEN_TYPE_ACCESS)
        except TokenError as exc:
            raise UnauthorizedError(str(exc)) from exc
        jti = payload.get("jti")
        sub = payload.get("sub")
        if not jti or not sub:
            raise UnauthorizedError("Malformed token")
        login_session = self.touch_session(jti)
        user = self.get_user_by_id(UUID(sub))
        if user is None or user.status != UserStatus.ACTIVE:
            raise UnauthorizedError("User not available")
        return user, login_session, payload

    def refresh(self, refresh_token: str) -> dict:
        try:
            payload = decode_token(refresh_token, expected_type=TOKEN_TYPE_REFRESH)
        except TokenError as exc:
            raise UnauthorizedError(str(exc)) from exc
        jti = payload.get("jti")
        sub = payload.get("sub")
        if not jti or not sub:
            raise UnauthorizedError("Malformed refresh token")
        login_session = self._get_session_by_jti(jti)
        if login_session is None:
            raise UnauthorizedError("Invalid session")
        self._assert_session_active(login_session)
        if login_session.refresh_token_hash != hash_token(refresh_token):
            login_session.revoked_at = _utcnow()
            self.session.flush()
            raise UnauthorizedError("Refresh token reuse detected")

        user = self.get_user_by_id(UUID(sub))
        if user is None or user.status != UserStatus.ACTIVE:
            raise UnauthorizedError("User not available")

        # Rotate refresh token
        new_refresh = create_refresh_token(
            user_id=user.id,
            session_jti=jti,
            remember_me=login_session.remember_login,
        )
        login_session.refresh_token_hash = hash_token(new_refresh)
        login_session.last_seen_at = _utcnow()
        self.session.flush()

        access = create_access_token(
            user_id=user.id,
            session_jti=jti,
            roles=self.role_codes(user),
            school_ids=self.school_ids(user),
        )
        return {
            "access_token": access,
            "refresh_token": new_refresh,
            "token_type": "bearer",
            "expires_in": self.settings.access_token_expire_minutes * 60,
            "session_jti": jti,
        }

    def logout(self, *, access_token: Optional[str] = None, refresh_token: Optional[str] = None) -> None:
        jti: Optional[str] = None
        if access_token:
            try:
                payload = decode_token(access_token, expected_type=TOKEN_TYPE_ACCESS)
                jti = payload.get("jti")
            except TokenError:
                pass
        if jti is None and refresh_token:
            try:
                payload = decode_token(refresh_token, expected_type=TOKEN_TYPE_REFRESH)
                jti = payload.get("jti")
            except TokenError:
                pass
        if not jti:
            return
        login_session = self._get_session_by_jti(jti)
        if login_session and login_session.revoked_at is None:
            login_session.revoked_at = _utcnow()
            self.session.flush()

    def request_password_reset(
        self, email: str, *, ip_address: Optional[str] = None
    ) -> Optional[str]:
        """Create reset token. Returns raw token in non-production for testing."""
        user = self.get_user_by_email(email)
        # Always succeed outwardly to avoid account enumeration
        if user is None:
            return None
        raw = generate_token(32)
        self.session.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw),
                expires_at=_utcnow() + timedelta(hours=1),
                requested_ip=ip_address,
            )
        )
        self.session.flush()
        if self.settings.app_env in {"development", "test"}:
            return raw
        # Phase 6: enqueue email
        return None

    def reset_password(self, token: str, new_password: str) -> None:
        row = self.session.scalar(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token)
            )
        )
        if row is None or row.consumed_at is not None:
            raise AppError("Invalid or expired reset token", status_code=400)
        expires = row.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < _utcnow():
            raise AppError("Invalid or expired reset token", status_code=400)
        user = self.get_user_by_id(row.user_id)
        if user is None:
            raise AppError("Invalid or expired reset token", status_code=400)
        user.password_hash = hash_password(new_password)
        row.consumed_at = _utcnow()
        # Revoke all sessions
        sessions = self.session.scalars(
            select(LoginSession).where(
                LoginSession.user_id == user.id, LoginSession.revoked_at.is_(None)
            )
        )
        now = _utcnow()
        for s in sessions:
            s.revoked_at = now
        self.session.flush()

    def create_email_verification(self, user: User) -> Optional[str]:
        raw = generate_token(32)
        self.session.add(
            EmailVerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw),
                expires_at=_utcnow() + timedelta(days=2),
            )
        )
        self.session.flush()
        if self.settings.app_env in {"development", "test"}:
            return raw
        return None

    def verify_email(self, token: str) -> User:
        row = self.session.scalar(
            select(EmailVerificationToken).where(
                EmailVerificationToken.token_hash == hash_token(token)
            )
        )
        if row is None or row.consumed_at is not None:
            raise AppError("Invalid or expired verification token", status_code=400)
        expires = row.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < _utcnow():
            raise AppError("Invalid or expired verification token", status_code=400)
        user = self.get_user_by_id(row.user_id)
        if user is None:
            raise AppError("Invalid or expired verification token", status_code=400)
        user.is_email_verified = True
        user.email_verified_at = _utcnow()
        if user.status == UserStatus.PENDING:
            user.status = UserStatus.ACTIVE
        row.consumed_at = _utcnow()
        self.session.flush()
        return user

    def require_roles(self, user: User, allowed: set[RoleCode]) -> None:
        codes = {RoleCode(c) for c in self.role_codes(user)}
        if RoleCode.SUPER_ADMIN in codes:
            return
        if not codes.intersection(allowed):
            raise ForbiddenError("Insufficient role")


def ensure_roles(session: Session) -> dict[RoleCode, Role]:
    """Idempotently create system roles."""
    definitions = {
        RoleCode.SUPER_ADMIN: ("Super Admin", "Platform-wide administrator"),
        RoleCode.SCHOOL_ADMIN: ("School Admin", "School tenant administrator"),
        RoleCode.TEACHER: ("Teacher", "Teaching staff"),
        RoleCode.PARENT: ("Parent", "Parent or guardian"),
        RoleCode.STUDENT: ("Student", "Student login (optional)"),
    }
    existing = {
        r.code: r
        for r in session.scalars(select(Role)).all()
    }
    for code, (name, description) in definitions.items():
        if code not in existing:
            role = Role(code=code, name=name, description=description, is_system=True)
            session.add(role)
            existing[code] = role
    session.flush()
    return existing
