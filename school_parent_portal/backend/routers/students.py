"""Students CRUD API."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.auth.deps import AuthContext, get_db, require_roles
from backend.models.enums import RoleCode
from backend.schemas.common import Page
from backend.schemas.students import StudentCreate, StudentRead, StudentUpdate
from backend.services.students import StudentService, assert_school_access

router = APIRouter(prefix="/students", tags=["students"])

_staff = require_roles(
    RoleCode.SCHOOL_ADMIN,
    RoleCode.TEACHER,
    RoleCode.SUPER_ADMIN,
)
_admin = require_roles(RoleCode.SCHOOL_ADMIN, RoleCode.SUPER_ADMIN)


@router.get("", response_model=Page[StudentRead])
def list_students(
    auth: AuthContext = Depends(_staff),
    session: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: Optional[str] = Query(None),
    sort_dir: str = Query("asc", pattern="^(?i)(asc|desc)$"),
    q: Optional[str] = Query(None),
    school_id: Optional[UUID] = Query(None),
    status: Optional[str] = Query(None),
    is_rte: Optional[bool] = Query(None),
) -> Page[StudentRead]:
    service = StudentService(session)
    is_super = RoleCode.SUPER_ADMIN.value in auth.roles
    allowed = [UUID(s) for s in auth.school_ids]
    return service.list_students(
        school_id=school_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_dir=sort_dir,
        q=q,
        status=status,
        is_rte=is_rte,
        allowed_school_ids=allowed,
        is_super_admin=is_super,
    )


@router.get("/{student_id}", response_model=StudentRead)
def get_student(
    student_id: UUID,
    auth: AuthContext = Depends(_staff),
    session: Session = Depends(get_db),
) -> StudentRead:
    service = StudentService(session)
    row = service.get(student_id)
    assert_school_access(
        school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids
    )
    return StudentRead.model_validate(row)


@router.post("", response_model=StudentRead, status_code=201)
def create_student(
    body: StudentCreate,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> StudentRead:
    assert_school_access(
        school_id=body.school_id, roles=auth.roles, school_ids=auth.school_ids
    )
    row = StudentService(session).create(body)
    return StudentRead.model_validate(row)


@router.patch("/{student_id}", response_model=StudentRead)
def update_student(
    student_id: UUID,
    body: StudentUpdate,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> StudentRead:
    service = StudentService(session)
    row = service.get(student_id)
    assert_school_access(
        school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids
    )
    row = service.update(student_id, body)
    return StudentRead.model_validate(row)


@router.delete("/{student_id}", status_code=204)
def delete_student(
    student_id: UUID,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> None:
    service = StudentService(session)
    row = service.get(student_id)
    assert_school_access(
        school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids
    )
    service.soft_delete(student_id)
