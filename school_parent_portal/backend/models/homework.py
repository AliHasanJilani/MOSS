"""Homework assignments, attachments, and submissions."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    CheckConstraint,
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
from backend.models.enums import HomeworkStatus

if TYPE_CHECKING:
    from backend.models.academic import Section, Subject
    from backend.models.document import FileObject
    from backend.models.user import StudentProfile, TeacherProfile


class Homework(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Teacher-created homework assignment."""

    __tablename__ = "homework"
    __table_args__ = (
        Index("ix_homework_school_due", "school_id", "due_date"),
        CheckConstraint(
            "due_date >= assigned_date", name="homework_due_after_assigned"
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
    teacher_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teacher_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    assigned_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)

    section: Mapped["Section"] = relationship()
    subject: Mapped["Subject"] = relationship()
    teacher: Mapped["TeacherProfile"] = relationship()
    attachments: Mapped[List["HomeworkAttachment"]] = relationship(
        back_populates="homework",
        cascade="all, delete-orphan",
    )
    submissions: Mapped[List["HomeworkSubmission"]] = relationship(
        back_populates="homework",
        cascade="all, delete-orphan",
    )


class HomeworkAttachment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """File attached to a homework assignment."""

    __tablename__ = "homework_attachments"

    homework_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("homework.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    homework: Mapped[Homework] = relationship(back_populates="attachments")
    file: Mapped["FileObject"] = relationship()


class HomeworkSubmission(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Student homework completion / submission status."""

    __tablename__ = "homework_submissions"
    __table_args__ = (
        UniqueConstraint(
            "homework_id", "student_id", name="uq_homework_submissions_student"
        ),
        Index("ix_homework_submissions_status", "school_id", "status"),
    )

    homework_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("homework.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[HomeworkStatus] = mapped_column(
        Enum(HomeworkStatus, name="homework_status", native_enum=False),
        nullable=False,
        default=HomeworkStatus.ASSIGNED,
        server_default=HomeworkStatus.ASSIGNED.value,
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    teacher_feedback: Mapped[Optional[str]] = mapped_column(Text)
    attachment_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="SET NULL"),
        index=True,
    )

    homework: Mapped[Homework] = relationship(back_populates="submissions")
    student: Mapped["StudentProfile"] = relationship()
    attachment_file: Mapped[Optional["FileObject"]] = relationship()
