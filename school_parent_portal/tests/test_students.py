"""Students API tests (SQLite auth + students tables)."""

from __future__ import annotations

from collections.abc import Generator
from uuid import UUID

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
def student_client(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    reset_settings_cache()
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("BCRYPT_ROUNDS", "4")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-at-least-16-chars")
    url = f"sqlite:///{(tmp_path / 'students.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    reset_settings_cache()
    engine = configure_database(url)

    from sqlalchemy import Column, MetaData, Table
    from sqlalchemy.types import Uuid

    md = MetaData()
    # Stub so student_profiles.photo_file_id FK can resolve without JSONB FileObject.
    Table("file_objects", md, Column("id", Uuid(as_uuid=True), primary_key=True))
    for table in TABLES:
        table.to_metadata(md)
    md.create_all(bind=engine)

    factory = create_session_factory(engine)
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

    from backend.app import create_app
    from backend.database import get_session

    app = create_app()
    app.dependency_overrides[get_session] = _override_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    md.drop_all(bind=engine)
    engine.dispose()
    reset_settings_cache()


def _admin_headers(client: TestClient) -> tuple[dict[str, str], UUID]:
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@demo.school", "password": "ChangeMe123!"},
    )
    assert login.status_code == 200, login.text
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    school_id = UUID(me.json()["roles"][0]["school_id"])
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    return headers, school_id


def test_student_crud_and_list_filters(student_client: TestClient):
    client = student_client
    headers, school_id = _admin_headers(client)

    created = client.post(
        "/api/v1/students",
        headers=headers,
        json={
            "school_id": str(school_id),
            "admission_number": "A-100",
            "first_name": "Asha",
            "last_name": "Rao",
            "is_rte": True,
            "status": "active",
        },
    )
    assert created.status_code == 201, created.text
    student_id = created.json()["id"]

    listed = client.get(
        "/api/v1/students",
        headers=headers,
        params={"q": "Asha", "sort_by": "first_name", "page_size": 10},
    )
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] >= 1
    assert any(i["id"] == student_id for i in body["items"])

    patched = client.patch(
        f"/api/v1/students/{student_id}",
        headers=headers,
        json={"last_name": "Iyer"},
    )
    assert patched.status_code == 200
    assert patched.json()["last_name"] == "Iyer"

    got = client.get(f"/api/v1/students/{student_id}", headers=headers)
    assert got.status_code == 200

    deleted = client.delete(f"/api/v1/students/{student_id}", headers=headers)
    assert deleted.status_code == 204

    missing = client.get(f"/api/v1/students/{student_id}", headers=headers)
    assert missing.status_code == 404


def test_parent_cannot_create_student(student_client: TestClient):
    client = student_client
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "parent@demo.school", "password": "ChangeMe123!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers).json()
    school_id = me["roles"][0]["school_id"]
    resp = client.post(
        "/api/v1/students",
        headers=headers,
        json={
            "school_id": school_id,
            "admission_number": "X-1",
            "first_name": "No",
            "last_name": "Access",
        },
    )
    assert resp.status_code == 403


def test_pagination_helper_unit():
    from backend.schemas.common import page_meta

    assert page_meta(0, 1, 20)["pages"] == 0
    assert page_meta(25, 1, 20)["pages"] == 2
