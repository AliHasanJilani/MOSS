"""Parents CRUD API."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.auth.deps import AuthContext, get_db, require_roles
from backend.models.enums import RoleCode
from backend.schemas.common import Page
from backend.schemas.parents import ParentCreate, ParentRead, ParentUpdate
from backend.services.parents import ParentService, _to_read
from backend.services.students import assert_school_access

router = APIRouter(prefix="/parents", tags=["parents"])
_staff = require_roles(RoleCode.SCHOOL_ADMIN, RoleCode.TEACHER, RoleCode.SUPER_ADMIN)
_admin = require_roles(RoleCode.SCHOOL_ADMIN, RoleCode.SUPER_ADMIN)


@router.get("", response_model=Page[ParentRead])
def list_parents(
    auth: AuthContext = Depends(_staff),
    session: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: Optional[str] = Query(None),
    sort_dir: str = Query("asc", pattern="^(?i)(asc|desc)$"),
    q: Optional[str] = Query(None),
    school_id: Optional[UUID] = Query(None),
) -> Page[ParentRead]:
    return ParentService(session).list_parents(
        school_id=school_id,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_dir=sort_dir,
        q=q,
        allowed_school_ids=[UUID(s) for s in auth.school_ids],
        is_super_admin=RoleCode.SUPER_ADMIN.value in auth.roles,
    )


@router.get("/{parent_id}", response_model=ParentRead)
def get_parent(
    parent_id: UUID,
    auth: AuthContext = Depends(_staff),
    session: Session = Depends(get_db),
) -> ParentRead:
    row = ParentService(session).get(parent_id)
    assert_school_access(school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids)
    return _to_read(row)


@router.post("", response_model=ParentRead, status_code=201)
def create_parent(
    body: ParentCreate,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> ParentRead:
    assert_school_access(school_id=body.school_id, roles=auth.roles, school_ids=auth.school_ids)
    return _to_read(ParentService(session).create(body))


@router.patch("/{parent_id}", response_model=ParentRead)
def update_parent(
    parent_id: UUID,
    body: ParentUpdate,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> ParentRead:
    service = ParentService(session)
    row = service.get(parent_id)
    assert_school_access(school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids)
    return _to_read(service.update(parent_id, body))


@router.delete("/{parent_id}", status_code=204)
def delete_parent(
    parent_id: UUID,
    auth: AuthContext = Depends(_admin),
    session: Session = Depends(get_db),
) -> None:
    service = ParentService(session)
    row = service.get(parent_id)
    assert_school_access(school_id=row.school_id, roles=auth.roles, school_ids=auth.school_ids)
    service.soft_delete(parent_id)
