"""Phase 2 authentication tests (SQLite — auth tables only)."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.config import reset_settings_cache
from backend.database import configure_database, create_session_factory
from backend.models.school import School
from backend.models.user import (
    EmailVerificationToken,
    LoginSession,
    ParentProfile,
    PasswordResetToken,
    Role,
    TeacherProfile,
    User,
    UserRoleAssignment,
)


AUTH_TABLES = [
    Role.__table__,
    User.__table__,
    School.__table__,
    UserRoleAssignment.__table__,
    LoginSession.__table__,
    EmailVerificationToken.__table__,
    PasswordResetToken.__table__,
    TeacherProfile.__table__,
    ParentProfile.__table__,
]


@pytest.fixture()
def auth_engine(tmp_path, monkeypatch):
    reset_settings_cache()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("BCRYPT_ROUNDS", "4")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-16-chars")
    monkeypatch.setenv("SESSION_TIMEOUT_MINUTES", "60")
    db_path = tmp_path / "auth.db"
    url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    reset_settings_cache()
    engine = configure_database(url)
    # ponytail: auth subset only — full metadata needs PostgreSQL JSONB
    from sqlalchemy.schema import MetaData

    md = MetaData()
    for table in AUTH_TABLES:
        table.to_metadata(md)
    md.create_all(bind=engine)
    yield engine
    md.drop_all(bind=engine)
    engine.dispose()
    reset_settings_cache()


@pytest.fixture()
def db_session(auth_engine) -> Generator[Session, None, None]:
    factory = create_session_factory(auth_engine)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture()
def seeded_client(auth_engine) -> Generator[TestClient, None, None]:
    from backend.app import create_app
    from backend.database import get_session
    from backend.services.seed import run_seed

    factory = create_session_factory(auth_engine)

    seed_session = factory()
    try:
        run_seed(seed_session, password="ChangeMe123!")
        seed_session.commit()
    finally:
        seed_session.close()

    def _override_session() -> Generator[Session, None, None]:
        session = factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app = create_app()
    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_password_hash_roundtrip(monkeypatch):
    monkeypatch.setenv("BCRYPT_ROUNDS", "4")
    reset_settings_cache()
    from backend.auth.passwords import hash_password, verify_password

    hashed = hash_password("ChangeMe123!")
    assert hashed != "ChangeMe123!"
    assert verify_password("ChangeMe123!", hashed)
    assert not verify_password("wrong", hashed)
    reset_settings_cache()


def test_jwt_access_and_refresh_roundtrip(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-16-chars")
    reset_settings_cache()
    from uuid import uuid4

    from backend.auth.tokens import (
        TOKEN_TYPE_ACCESS,
        create_access_token,
        create_refresh_token,
        decode_token,
    )

    uid = uuid4()
    access = create_access_token(
        user_id=uid, session_jti="jti-1", roles=["teacher"], school_ids=[]
    )
    refresh = create_refresh_token(user_id=uid, session_jti="jti-1")
    access_payload = decode_token(access, expected_type=TOKEN_TYPE_ACCESS)
    assert access_payload["sub"] == str(uid)
    assert decode_token(refresh)["type"] == "refresh"
    reset_settings_cache()


def test_seed_creates_four_personas(db_session):
    from backend.services.seed import SEED_USERS, run_seed

    users = run_seed(db_session)
    assert len(users) == len(SEED_USERS)
    db_session.commit()
    users2 = run_seed(db_session)
    assert len(users2) == len(SEED_USERS)


def test_login_me_logout_flow(seeded_client: TestClient):
    client = seeded_client
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "teacher@demo.school", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "teacher@demo.school",
            "password": "ChangeMe123!",
            "remember_me": True,
        },
    )
    assert login.status_code == 200, login.text
    tokens = login.json()
    assert "access_token" in tokens
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "teacher@demo.school"
    assert any(r["code"] == "teacher" for r in body["roles"])

    refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh.status_code == 200
    new_tokens = refresh.json()

    logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert logout.status_code == 200

    me_after = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert me_after.status_code == 401


def test_forgot_and_reset_password(seeded_client: TestClient):
    client = seeded_client
    forgot = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "parent@demo.school"},
    )
    assert forgot.status_code == 200
    token = forgot.json().get("token")
    assert token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewPass123!"},
    )
    assert reset.status_code == 200

    old = client.post(
        "/api/v1/auth/login",
        json={"email": "parent@demo.school", "password": "ChangeMe123!"},
    )
    assert old.status_code == 401

    new = client.post(
        "/api/v1/auth/login",
        json={"email": "parent@demo.school", "password": "NewPass123!"},
    )
    assert new.status_code == 200


def test_email_verification_flow(db_session, auth_engine):
    from backend.app import create_app
    from backend.auth.passwords import hash_password
    from backend.database import get_session
    from backend.models.enums import RoleCode, UserStatus
    from backend.services.auth_service import AuthService, ensure_roles

    roles = ensure_roles(db_session)
    user = User(
        email="pending@demo.school",
        password_hash=hash_password("ChangeMe123!"),
        first_name="Pending",
        last_name="User",
        status=UserStatus.PENDING,
        is_email_verified=False,
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(
        UserRoleAssignment(
            user_id=user.id,
            role_id=roles[RoleCode.PARENT].id,
            school_id=None,
            is_primary=True,
        )
    )
    service = AuthService(db_session)
    raw = service.create_email_verification(user)
    assert raw
    db_session.commit()

    factory = create_session_factory(auth_engine)

    def _override_session():
        session = factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app = create_app()
    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as client:
        resp = client.post("/api/v1/auth/verify-email", json={"token": raw})
        assert resp.status_code == 200
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "pending@demo.school", "password": "ChangeMe123!"},
        )
        assert login.status_code == 200
    app.dependency_overrides.clear()


def test_rbac_dependency(seeded_client: TestClient):
    from backend.models.enums import RoleCode

    client = seeded_client
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "parent@demo.school", "password": "ChangeMe123!"},
    )
    assert login.status_code == 200
    roles = [
        r["code"]
        for r in client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        ).json()["roles"]
    ]
    assert roles == ["parent"]
    assert RoleCode.TEACHER.value not in roles
