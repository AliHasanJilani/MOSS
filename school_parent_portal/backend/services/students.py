"""Student profile service."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.models.enums import RoleCode
from backend.models.user import StudentProfile
from backend.schemas.common import Page
from backend.schemas.students import StudentCreate, StudentRead, StudentUpdate
from backend.utils.exceptions import ForbiddenError, NotFoundError
from backend.utils.pagination import apply_sort, paginate, to_page


class StudentService:
    SORT_FIELDS = (
        "created_at",
        "admission_number",
        "first_name",
        "last_name",
        "status",
    )

    def __init__(self, session: Session):
        self.session = session

    def _base_query(self):
        return select(StudentProfile).where(StudentProfile.deleted_at.is_(None))

    def list_students(
        self,
        *,
        school_id: Optional[UUID],
        page: int,
        page_size: int,
        sort_by: Optional[str],
        sort_dir: str,
        q: Optional[str],
        status: Optional[str] = None,
        is_rte: Optional[bool] = None,
        allowed_school_ids: Optional[list[UUID]] = None,
        is_super_admin: bool = False,
    ) -> Page[StudentRead]:
        stmt = self._base_query()
        if not is_super_admin:
            if not allowed_school_ids:
                raise ForbiddenError("No school scope")
            stmt = stmt.where(StudentProfile.school_id.in_(allowed_school_ids))
        if school_id is not None:
            if not is_super_admin and school_id not in (allowed_school_ids or []):
                raise ForbiddenError("School out of scope")
            stmt = stmt.where(StudentProfile.school_id == school_id)
        if status:
            stmt = stmt.where(StudentProfile.status == status)
        if is_rte is not None:
            stmt = stmt.where(StudentProfile.is_rte.is_(is_rte))
        if q:
            like = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    StudentProfile.first_name.ilike(like),
                    StudentProfile.last_name.ilike(like),
                    StudentProfile.admission_number.ilike(like),
                )
            )
        stmt = apply_sort(
            stmt, StudentProfile, sort_by, sort_dir, self.SORT_FIELDS
        )
        rows, total = paginate(
            self.session, stmt, page=page, page_size=page_size
        )
        items = [StudentRead.model_validate(r) for r in rows]
        return to_page(items, total=total, page=page, page_size=page_size)

    def get(self, student_id: UUID) -> StudentProfile:
        row = self.session.scalar(
            self._base_query().where(StudentProfile.id == student_id)
        )
        if row is None:
            raise NotFoundError("Student not found")
        return row

    def create(self, data: StudentCreate) -> StudentProfile:
        row = StudentProfile(**data.model_dump())
        self.session.add(row)
        self.session.flush()
        return row

    def update(self, student_id: UUID, data: StudentUpdate) -> StudentProfile:
        row = self.get(student_id)
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(row, key, value)
        self.session.flush()
        return row

    def soft_delete(self, student_id: UUID) -> None:
        row = self.get(student_id)
        row.soft_delete()
        self.session.flush()


def assert_school_access(
    *,
    school_id: UUID,
    roles: list[str],
    school_ids: list[str],
) -> None:
    if RoleCode.SUPER_ADMIN.value in roles:
        return
    if str(school_id) not in school_ids:
        raise ForbiddenError("School out of scope")
