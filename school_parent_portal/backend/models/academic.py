"""Academic structure: years, classes, sections, subjects, timetable."""

from __future__ import annotations

import uuid
from datetime import date, time
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    text,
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
from backend.models.enums import EnrollmentStatus

if TYPE_CHECKING:
    from backend.models.user import StudentProfile, TeacherProfile


class AcademicYear(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """School academic year window."""

    __tablename__ = "academic_years"
    __table_args__ = (
        UniqueConstraint("school_id", "name", name="uq_academic_years_name"),
        CheckConstraint("end_date > start_date", name="academic_year_date_order"),
        Index("ix_academic_years_school_current", "school_id", "is_current"),
        Index(
            "uq_academic_years_one_current",
            "school_id",
            unique=True,
            postgresql_where=text("is_current AND deleted_at IS NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class ClassRoom(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Grade/class definition (e.g. Class 5)."""

    __tablename__ = "classes"
    __table_args__ = (
        UniqueConstraint(
            "school_id", "academic_year_id", "name", name="uq_classes_name"
        ),
        Index("ix_classes_school_year", "school_id", "academic_year_id"),
        CheckConstraint("display_order >= 0", name="class_display_order_nonneg"),
    )

    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    academic_year: Mapped[AcademicYear] = relationship()
    sections: Mapped[List["Section"]] = relationship(
        back_populates="class_room", cascade="all, delete-orphan"
    )


class Section(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Section within a class (e.g. 5-A)."""

    __tablename__ = "sections"
    __table_args__ = (
        UniqueConstraint("class_id", "name", name="uq_sections_name"),
        Index("ix_sections_school_class", "school_id", "class_id"),
        CheckConstraint(
            "capacity IS NULL OR capacity > 0",
            name="section_capacity_positive",
        ),
    )

    class_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("classes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    capacity: Mapped[Optional[int]] = mapped_column(Integer)
    class_teacher_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teacher_profiles.id", ondelete="SET NULL"),
        index=True,
    )

    class_room: Mapped[ClassRoom] = relationship(back_populates="sections")
    class_teacher: Mapped[Optional["TeacherProfile"]] = relationship(
        foreign_keys=[class_teacher_id]
    )


class Subject(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Subject master for a school."""

    __tablename__ = "subjects"
    __table_args__ = (
        UniqueConstraint("school_id", "code", name="uq_subjects_code"),
        Index("ix_subjects_school_name", "school_id", "name"),
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255))


class Enrollment(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Student enrollment in a section for an academic year."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "academic_year_id",
            name="uq_enrollments_student_year",
        ),
        UniqueConstraint(
            "section_id",
            "roll_number",
            name="uq_enrollments_roll_number",
        ),
        Index("ix_enrollments_school_status", "school_id", "status"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("classes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    roll_number: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[EnrollmentStatus] = mapped_column(
        Enum(EnrollmentStatus, name="enrollment_status", native_enum=False),
        nullable=False,
        default=EnrollmentStatus.ACTIVE,
        server_default=EnrollmentStatus.ACTIVE.value,
    )
    enrolled_on: Mapped[date] = mapped_column(Date, nullable=False)

    student: Mapped["StudentProfile"] = relationship()
    academic_year: Mapped[AcademicYear] = relationship()
    class_room: Mapped[ClassRoom] = relationship()
    section: Mapped[Section] = relationship()


class TeacherAssignment(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Teacher assigned to teach a subject for a section."""

    __tablename__ = "teacher_assignments"
    __table_args__ = (
        UniqueConstraint(
            "teacher_id",
            "section_id",
            "subject_id",
            "academic_year_id",
            name="uq_teacher_assignments_unique",
        ),
    )

    teacher_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teacher_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    teacher: Mapped["TeacherProfile"] = relationship()
    section: Mapped[Section] = relationship()
    subject: Mapped[Subject] = relationship()
    academic_year: Mapped[AcademicYear] = relationship()


class TimetablePeriod(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Named period slots for a school timetable."""

    __tablename__ = "timetable_periods"
    __table_args__ = (
        UniqueConstraint(
            "school_id", "period_number", name="uq_timetable_periods_number"
        ),
        CheckConstraint("end_time > start_time", name="timetable_period_time_order"),
        CheckConstraint("period_number > 0", name="timetable_period_number_positive"),
    )

    period_number: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)


class TimetableEntry(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Weekly timetable cell: section + weekday + period."""

    __tablename__ = "timetable_entries"
    __table_args__ = (
        UniqueConstraint(
            "section_id",
            "weekday",
            "period_id",
            name="uq_timetable_entries_slot",
        ),
        CheckConstraint(
            "weekday >= 1 AND weekday <= 7", name="timetable_weekday_range"
        ),
        Index("ix_timetable_entries_section_weekday", "section_id", "weekday"),
        Index(
            "uq_timetable_entries_teacher_slot",
            "teacher_id",
            "academic_year_id",
            "weekday",
            "period_id",
            unique=True,
            postgresql_where=text("teacher_id IS NOT NULL AND deleted_at IS NULL"),
        ),
        Index(
            "uq_timetable_entries_room_slot",
            "school_id",
            "academic_year_id",
            "weekday",
            "period_id",
            "room",
            unique=True,
            postgresql_where=text("room IS NOT NULL AND deleted_at IS NULL"),
        ),
    )

    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    teacher_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teacher_profiles.id", ondelete="SET NULL"),
        index=True,
    )
    period_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("timetable_periods.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    room: Mapped[Optional[str]] = mapped_column(String(50))
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    section: Mapped[Section] = relationship()
    subject: Mapped[Subject] = relationship()
    teacher: Mapped[Optional["TeacherProfile"]] = relationship()
    period: Mapped[TimetablePeriod] = relationship()
    academic_year: Mapped[AcademicYear] = relationship()
