"""Online admission applications and workflow history."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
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
from backend.models.enums import AdmissionStatus, Gender, RelationshipType

if TYPE_CHECKING:
    from backend.models.academic import AcademicYear, ClassRoom
    from backend.models.document import FileObject
    from backend.models.user import User


class AdmissionApplication(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Online admission application."""

    __tablename__ = "admission_applications"
    __table_args__ = (
        UniqueConstraint(
            "school_id", "application_number", name="uq_admission_applications_number"
        ),
        Index("ix_admission_applications_status", "school_id", "status"),
    )

    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    preferred_class_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("classes.id", ondelete="SET NULL"),
        index=True,
    )
    application_number: Mapped[str] = mapped_column(String(50), nullable=False)
    application_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[AdmissionStatus] = mapped_column(
        Enum(AdmissionStatus, name="admission_status", native_enum=False),
        nullable=False,
        default=AdmissionStatus.DRAFT,
        server_default=AdmissionStatus.DRAFT.value,
    )
    student_first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    student_last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    student_gender: Mapped[Optional[Gender]] = mapped_column(
        Enum(Gender, name="admission_gender", native_enum=False)
    )
    student_date_of_birth: Mapped[Optional[date]] = mapped_column(Date)
    parent_first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    parent_last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    parent_email: Mapped[Optional[str]] = mapped_column(String(255))
    parent_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_student_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="SET NULL"),
        index=True,
    )

    academic_year: Mapped["AcademicYear"] = relationship()
    preferred_class: Mapped[Optional["ClassRoom"]] = relationship()
    reviewed_by: Mapped[Optional["User"]] = relationship()
    guardians: Mapped[List["AdmissionGuardian"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )
    documents: Mapped[List["AdmissionDocument"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )
    status_history: Mapped[List["AdmissionStatusHistory"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="AdmissionStatusHistory.changed_at",
    )


class AdmissionGuardian(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Additional guardian details on an admission application."""

    __tablename__ = "admission_guardians"

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admission_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    relationship_type: Mapped[RelationshipType] = mapped_column(
        Enum(RelationshipType, name="admission_relationship_type", native_enum=False),
        nullable=False,
    )
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    occupation: Mapped[Optional[str]] = mapped_column(String(150))
    is_primary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    application: Mapped[AdmissionApplication] = relationship(back_populates="guardians")


class AdmissionDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Document uploaded with an admission application."""

    __tablename__ = "admission_documents"

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admission_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_label: Mapped[str] = mapped_column(String(100), nullable=False)
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    application: Mapped[AdmissionApplication] = relationship(back_populates="documents")
    file: Mapped["FileObject"] = relationship()


class AdmissionStatusHistory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Append-only admission workflow timeline."""

    __tablename__ = "admission_status_history"
    __table_args__ = (
        Index("ix_admission_status_history_app", "application_id", "changed_at"),
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="admission_progress_percent_bounds",
        ),
    )

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admission_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_status: Mapped[Optional[AdmissionStatus]] = mapped_column(
        Enum(AdmissionStatus, name="admission_status_from", native_enum=False),
    )
    to_status: Mapped[AdmissionStatus] = mapped_column(
        Enum(AdmissionStatus, name="admission_status_to", native_enum=False),
        nullable=False,
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    changed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)
    progress_percent: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    application: Mapped[AdmissionApplication] = relationship(
        back_populates="status_history"
    )
    changed_by: Mapped[Optional["User"]] = relationship()
