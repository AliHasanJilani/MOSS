"""Attendance sessions and per-student records."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import (
    Base,
    RequiredTenantMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from backend.models.enums import AttendanceStatus

if TYPE_CHECKING:
    from backend.models.academic import Section
    from backend.models.user import StudentProfile, TeacherProfile, User


class AttendanceSession(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """One attendance taking event for a section on a date."""

    __tablename__ = "attendance_sessions"
    __table_args__ = (
        UniqueConstraint(
            "section_id", "attendance_date", name="uq_attendance_sessions_section_date"
        ),
        Index("ix_attendance_sessions_school_date", "school_id", "attendance_date"),
    )

    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    taken_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teacher_profiles.id", ondelete="SET NULL"),
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)
    locked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    section: Mapped["Section"] = relationship()
    taken_by: Mapped[Optional["TeacherProfile"]] = relationship()
    records: Mapped[List["AttendanceRecord"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )


class AttendanceRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Per-student attendance status within a session.

    Soft deletion is avoided; status changes must be captured by the audit log.
    """

    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "session_id", "student_id", name="uq_attendance_records_student"
        ),
        Index("ix_attendance_records_student_status", "student_id", "status"),
        Index("ix_attendance_records_school_date", "school_id", "status"),
    )

    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schools.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("attendance_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus, name="attendance_status", native_enum=False),
        nullable=False,
    )
    remarks: Mapped[Optional[str]] = mapped_column(String(255))
    notified_parent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True)
    )
    marked_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )

    session: Mapped[AttendanceSession] = relationship(back_populates="records")
    student: Mapped["StudentProfile"] = relationship()
    marked_by: Mapped[Optional["User"]] = relationship()
