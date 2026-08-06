"""Exam definitions, marks, and grading scales."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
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
from backend.models.enums import ExamStatus, GradeScale

if TYPE_CHECKING:
    from backend.models.academic import AcademicYear, ClassRoom, Subject
    from backend.models.user import StudentProfile


class GradingScale(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Reusable grade band definition."""

    __tablename__ = "grading_scales"
    __table_args__ = (
        UniqueConstraint("school_id", "name", name="uq_grading_scales_name"),
        CheckConstraint("max_percentage >= min_percentage", name="grading_scale_range"),
        CheckConstraint(
            "min_percentage >= 0 AND max_percentage <= 100", name="grading_scale_bounds"
        ),
    )

    name: Mapped[str] = mapped_column(String(50), nullable=False)
    scale_type: Mapped[GradeScale] = mapped_column(
        Enum(GradeScale, name="grade_scale", native_enum=False),
        nullable=False,
        default=GradeScale.LETTER,
        server_default=GradeScale.LETTER.value,
    )
    grade_label: Mapped[str] = mapped_column(String(10), nullable=False)
    min_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    max_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    gpa_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 2))
    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )


class Exam(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Exam / assessment definition."""

    __tablename__ = "exams"
    __table_args__ = (
        Index("ix_exams_school_status", "school_id", "status"),
        Index("ix_exams_class_year", "class_id", "academic_year_id"),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="exam_date_order",
        ),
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
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    exam_type: Mapped[Optional[str]] = mapped_column(String(50))
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[ExamStatus] = mapped_column(
        Enum(ExamStatus, name="exam_status", native_enum=False),
        nullable=False,
        default=ExamStatus.DRAFT,
        server_default=ExamStatus.DRAFT.value,
    )
    max_total_marks: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))

    academic_year: Mapped["AcademicYear"] = relationship()
    class_room: Mapped["ClassRoom"] = relationship()
    subjects: Mapped[List["ExamSubject"]] = relationship(
        back_populates="exam",
        cascade="all, delete-orphan",
    )
    marks: Mapped[List["ExamMark"]] = relationship(
        back_populates="exam",
        cascade="all, delete-orphan",
    )


class ExamSubject(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Subject paper under an exam."""

    __tablename__ = "exam_subjects"
    __table_args__ = (
        UniqueConstraint("exam_id", "subject_id", name="uq_exam_subjects_pair"),
        CheckConstraint("max_marks > 0", name="exam_subject_max_marks_positive"),
        CheckConstraint(
            "pass_marks IS NULL OR (pass_marks >= 0 AND pass_marks <= max_marks)",
            name="exam_subject_pass_marks_valid",
        ),
    )

    exam_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("exams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    max_marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    pass_marks: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    exam_date: Mapped[Optional[date]] = mapped_column(Date)

    exam: Mapped[Exam] = relationship(back_populates="subjects")
    subject: Mapped["Subject"] = relationship()


class ExamMark(UUIDPrimaryKeyMixin, TimestampMixin, RequiredTenantMixin, Base):
    """Marks entry for a student in an exam subject."""

    __tablename__ = "exam_marks"
    __table_args__ = (
        UniqueConstraint(
            "exam_id",
            "exam_subject_id",
            "student_id",
            name="uq_exam_marks_entry",
        ),
        CheckConstraint("marks_obtained >= 0", name="exam_marks_nonneg"),
        CheckConstraint(
            "percentage IS NULL OR (percentage >= 0 AND percentage <= 100)",
            name="exam_marks_percentage_bounds",
        ),
        Index("ix_exam_marks_school_exam", "school_id", "exam_id"),
    )

    exam_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("exams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    exam_subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("exam_subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    marks_obtained: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    percentage: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2))
    grade_label: Mapped[Optional[str]] = mapped_column(String(10))
    rank: Mapped[Optional[int]] = mapped_column(Integer)
    is_absent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    remarks: Mapped[Optional[str]] = mapped_column(String(255))

    exam: Mapped[Exam] = relationship(back_populates="marks")
    exam_subject: Mapped[ExamSubject] = relationship()
    student: Mapped["StudentProfile"] = relationship()
