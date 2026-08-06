"""Seed roles, demo school, and primary persona accounts."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth.passwords import hash_password
from backend.models.enums import RoleCode, SchoolStatus, SchoolType, UserStatus
from backend.models.school import School
from backend.models.user import (
    ParentProfile,
    TeacherProfile,
    User,
    UserRoleAssignment,
)
from backend.services.auth_service import AuthService, ensure_roles

DEFAULT_PASSWORD = "ChangeMe123!"


SEED_USERS = [
    {
        "email": "superadmin@portal.local",
        "first_name": "Super",
        "last_name": "Admin",
        "role": RoleCode.SUPER_ADMIN,
        "school_scoped": False,
    },
    {
        "email": "admin@demo.school",
        "first_name": "School",
        "last_name": "Admin",
        "role": RoleCode.SCHOOL_ADMIN,
        "school_scoped": True,
    },
    {
        "email": "teacher@demo.school",
        "first_name": "Demo",
        "last_name": "Teacher",
        "role": RoleCode.TEACHER,
        "school_scoped": True,
    },
    {
        "email": "parent@demo.school",
        "first_name": "Demo",
        "last_name": "Parent",
        "role": RoleCode.PARENT,
        "school_scoped": True,
    },
]


def ensure_demo_school(session: Session) -> School:
    school = session.scalar(select(School).where(School.code == "DEMO001"))
    if school:
        return school
    school = School(
        name="Demo Public School",
        code="DEMO001",
        email="office@demo.school",
        city="Bengaluru",
        state="Karnataka",
        school_type=SchoolType.COMPOSITE,
        status=SchoolStatus.APPROVED,
    )
    session.add(school)
    session.flush()
    return school


def seed_auth_data(
    session: Session, *, password: str = DEFAULT_PASSWORD
) -> dict[str, User]:
    """Idempotent seed for Super Admin, School Admin, Teacher, Parent."""
    roles = ensure_roles(session)
    school = ensure_demo_school(session)
    created: dict[str, User] = {}
    auth = AuthService(session)

    for spec in SEED_USERS:
        email = spec["email"]
        user = auth.get_user_by_email(email)
        if user is None:
            user = User(
                email=email,
                password_hash=hash_password(password),
                first_name=spec["first_name"],
                last_name=spec["last_name"],
                display_name=f"{spec['first_name']} {spec['last_name']}",
                status=UserStatus.ACTIVE,
                is_email_verified=True,
            )
            session.add(user)
            session.flush()
        school_id = school.id if spec["school_scoped"] else None
        role = roles[spec["role"]]
        existing = session.scalar(
            select(UserRoleAssignment).where(
                UserRoleAssignment.user_id == user.id,
                UserRoleAssignment.role_id == role.id,
                UserRoleAssignment.deleted_at.is_(None),
            )
        )
        if existing is None:
            session.add(
                UserRoleAssignment(
                    user_id=user.id,
                    role_id=role.id,
                    school_id=school_id,
                    is_primary=True,
                )
            )
        if spec["role"] == RoleCode.TEACHER and user.teacher_profile is None:
            session.add(
                TeacherProfile(
                    user_id=user.id,
                    school_id=school.id,
                    employee_code="T-001",
                    designation="Class Teacher",
                )
            )
        if spec["role"] == RoleCode.PARENT and user.parent_profile is None:
            session.add(
                ParentProfile(
                    user_id=user.id,
                    school_id=school.id,
                    occupation="Professional",
                )
            )
        created[email] = user

    session.flush()
    return created


def run_seed(session: Session, password: Optional[str] = None) -> dict[str, User]:
    return seed_auth_data(session, password=password or DEFAULT_PASSWORD)
