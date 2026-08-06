"""Teachers CRUD API."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.auth.deps import AuthContext, get_db, require_roles
from backend.models.enums import RoleCode
from backend.schemas.common import Page
from backend.schemas.teachers import TeacherCreate, TeacherRead, TeacherUpdate
from backend.services.students import assert_school_access
from backend.services.teachers import TeacherService, _to_read

router = APIRouter(prefix="/teachers", tags=["teachers"])
_staff = require_roles(RoleCode.SCHOOL_ADMIN, RoleCode.TEACHER, RoleCode.SUPER_ADMIN)
_admin = require_roles(RoleCode.SCHOOL_ADMIN, RoleCode.SUPER_ADMIN)


@router.get("", response_model=Page[TeacherRead])
def list_teachers(
    auth: AuthContext = Depends(_staff),
    session: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: Optional[str] = Query(None),
    sort_dir: str = Query("asc", pattern="^(?i)(asc|desc)$"),
    q: Optional[str] = Query(None),
    school_id: Optional[UUID] = Query(None),
) -> Page[TeacherRead]:
    return TeacherService(session).list_teachers(
        school_id=school_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_dir=sort_dir,
        q=q,
        allowed_school_ids=[UUID(s) for s in auth.school_ids],
        is_super_admin=RoleCode.SUPER_ADMIN.value in auth.roles,
    )


@router.get("/{teacher_id}", response_model=TeacherRead)
def get_teacher(
    teacher_id: UUID,
    auth: AuthContext = Depends(_staff),
    session: Session = Depends(get_db),
) -> TeacherRead:
    row = TeacherService(session).get(teacher_id)
    assert_school_access(school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids)
    return _to_read(row)


@router.post("", response_model=TeacherRead, status_code=201)
def create_teacher(
    body: TeacherCreate,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> TeacherRead:
    assert_school_access(school_id=body.school_id, roles=auth.roles, school_ids=auth.school_ids)
    return _to_read(TeacherService(session).create(body))


@router.patch("/{teacher_id}", response_model=TeacherRead)
def update_teacher(
    teacher_id: UUID,
    body: TeacherUpdate,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> TeacherRead:
    service = TeacherService(session)
    row = service.get(teacher_id)
    assert_school_access(school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids)
    return _to_read(service.update(teacher_id, body))


@router.delete("/{teacher_id}", status_code=204)
def delete_teacher(
    teacher_id: UUID,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> None:
    service = TeacherService(session)
    row = service.get(teacher_id)
    assert_school_access(school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids)
    service.soft_delete(teacher_id)
