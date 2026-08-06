"""Parents and Teachers API smoke tests."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Column, MetaData, Table
from sqlalchemy.orm import Session
from sqlalchemy.types import Uuid

from backend.config import reset_settings_cache
from backend.database import configure_database, create_session_factory
from backend.models.school import School
from backend.models.user import (
    EmailVerificationToken,
    LoginSession,
    ParentProfile,
    PasswordResetToken,
    Role,
    StudentProfile,
    TeacherProfile,
    User,
    UserRoleAssignment,
)
from backend.services.seed import run_seed

TABLES = [
    Role.__table__,
    User.__table__,
    School.__table__,
    UserRoleAssignment.__table__,
    LoginSession.__table__,
    EmailVerificationToken.__table__,
    PasswordResetToken.__table__,
    TeacherProfile.__table__,
    ParentProfile.__table__,
    StudentProfile.__table__,
]


@pytest.fixture()
def staff_client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    reset_settings_cache()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("BCRYPT_ROUNDS", "4")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-16-chars")
    url = f"sqlite:///{(tmp_path / 'staff.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    reset_settings_cache()
    engine = configure_database(url)
    md = MetaData()
    Table("file_objects", md, Column("id", Uuid(as_uuid=True), primary_key=True))
    for table in TABLES:
        table.to_metadata(md)
    md.create_all(bind=engine)
    factory = create_session_factory(engine)
    seed = factory()
    try:
        run_seed(seed)
        seed.commit()
    finally:
        seed.close()

    def _override():
        session = factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    from backend.app import create_app
    from backend.database import get_session

    app = create_app()
    app.dependency_overrides[get_session] = _override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()
    reset_settings_cache()


def test_parents_and_teachers_crud(staff_client: TestClient):
    client = staff_client
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@demo.school", "password": "ChangeMe123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers).json()
    school_id = me["roles"][0]["school_id"]

    parent = client.post(
        "/api/v1/parents",
        headers=headers,
        json={
            "school_id": school_id,
            "email": "new.parent@demo.school",
            "password": "ChangeMe123!",
            "first_name": "New",
            "last_name": "Parent",
            "occupation": "Engineer",
        },
    )
    assert parent.status_code == 201, parent.text

    teacher = client.post(
        "/api/v1/teachers",
        headers=headers,
        json={
            "school_id": school_id,
            "email": "new.teacher@demo.school",
            "password": "ChangeMe123!",
            "first_name": "New",
            "last_name": "Teacher",
            "employee_code": "T-99",
            "designation": "Math",
        },
    )
    assert teacher.status_code == 201, teacher.text

    parents = client.get("/api/v1/parents", headers=headers)
    teachers = client.get("/api/v1/teachers", headers=headers)
    assert parents.status_code == 200 and parents.json()["total"] >= 2
    assert teachers.status_code == 200 and teachers.json()["total"] >= 2
