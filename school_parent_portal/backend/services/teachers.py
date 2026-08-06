"""Teacher profile service."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from backend.auth.passwords import hash_password
from backend.models.enums import RoleCode, UserStatus
from backend.models.user import TeacherProfile, User, UserRoleAssignment
from backend.schemas.common import Page
from backend.schemas.teachers import TeacherCreate, TeacherRead, TeacherUpdate
from backend.services.auth_service import ensure_roles
from backend.utils.exceptions import AppError, ForbiddenError, NotFoundError
from backend.utils.pagination import apply_sort, paginate, to_page


def _to_read(profile: TeacherProfile) -> TeacherRead:
    user = profile.user
    return TeacherRead(
        id=profile.id,
        school_id=profile.school_id,
        user_id=profile.user_id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        phone=user.phone,
        employee_code=profile.employee_code,
        designation=profile.designation,
        qualification=profile.qualification,
        joining_date=profile.joining_date,
        is_class_teacher=profile.is_class_teacher,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


class TeacherService:
    SORT_FIELDS = ("created_at", "employee_code", "designation")

    def __init__(self, session: Session):
        self.session = session

    def _base(self):
        return (
            select(TeacherProfile)
            .where(TeacherProfile.deleted_at.is_(None))
            .options(selectinload(TeacherProfile.user))
        )

    def list_teachers(
        self,
        *,
        school_id: Optional[UUID],
        page: int,
        page_size: int,
        sort_by: Optional[str],
        sort_dir: str,
        q: Optional[str],
        allowed_school_ids: Optional[list[UUID]],
        is_super_admin: bool,
    ) -> Page[TeacherRead]:
        stmt = self._base()
        if not is_super_admin:
            if not allowed_school_ids:
                raise ForbiddenError("No school scope")
            stmt = stmt.where(TeacherProfile.school_id.in_(allowed_school_ids))
        if school_id is not None:
            stmt = stmt.where(TeacherProfile.school_id == school_id)
        if q:
            like = f"%{q.strip()}%"
            stmt = stmt.join(User).where(
                or_(
                    User.first_name.ilike(like),
                    User.last_name.ilike(like),
                    User.email.ilike(like),
                    TeacherProfile.employee_code.ilike(like),
                )
            )
        stmt = apply_sort(stmt, TeacherProfile, sort_by, sort_dir, self.SORT_FIELDS)
        rows, total = paginate(self.session, stmt, page=page, page_size=page_size)
        return to_page(
            [_to_read(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get(self, teacher_id: UUID) -> TeacherProfile:
        row = self.session.scalar(self._base().where(TeacherProfile.id == teacher_id))
        if row is None:
            raise NotFoundError("Teacher not found")
        return row

    def create(self, data: TeacherCreate) -> TeacherProfile:
        existing = self.session.scalar(
            select(User).where(User.email == data.email.lower(), User.deleted_at.is_(None))
        )
        if existing:
            raise AppError("Email already registered", status_code=409)
        roles = ensure_roles(self.session)
        user = User(
            email=data.email.lower(),
            password_hash=hash_password(data.password),
            first_name=data.first_name,
            last_name=data.last_name,
            phone=data.phone,
            status=UserStatus.ACTIVE,
            is_email_verified=True,
        )
        self.session.add(user)
        self.session.flush()
        self.session.add(
            UserRoleAssignment(
                user_id=user.id,
                role_id=roles[RoleCode.TEACHER].id,
                school_id=data.school_id,
                is_primary=True,
            )
        )
        profile = TeacherProfile(
            user_id=user.id,
            school_id=data.school_id,
            employee_code=data.employee_code,
            designation=data.designation,
            qualification=data.qualification,
            joining_date=data.joining_date,
            is_class_teacher=data.is_class_teacher,
        )
        self.session.add(profile)
        self.session.flush()
        self.session.refresh(profile, attribute_names=["user"])
        return profile

    def update(self, teacher_id: UUID, data: TeacherUpdate) -> TeacherProfile:
        profile = self.get(teacher_id)
        payload = data.model_dump(exclude_unset=True)
        for field in ("first_name", "last_name", "phone"):
            if field in payload:
                setattr(profile.user, field, payload.pop(field))
        for key, value in payload.items():
            setattr(profile, key, value)
        self.session.flush()
        return profile

    def soft_delete(self, teacher_id: UUID) -> None:
        profile = self.get(teacher_id)
        profile.soft_delete()
        self.session.flush()
