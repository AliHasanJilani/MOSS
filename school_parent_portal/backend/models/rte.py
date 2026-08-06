"""RTE (Right to Education) application tracking."""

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
from backend.models.enums import RTEStatus

if TYPE_CHECKING:
    from backend.models.user import StudentProfile, User


class RTEApplication(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """RTE seat application with verification timeline."""

    __tablename__ = "rte_applications"
    __table_args__ = (
        UniqueConstraint(
            "school_id", "application_number", name="uq_rte_applications_number"
        ),
        Index("ix_rte_applications_status", "school_id", "status"),
        Index("ix_rte_applications_date", "application_date"),
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="rte_progress_percent_bounds",
        ),
    )

    application_number: Mapped[str] = mapped_column(String(50), nullable=False)
    application_date: Mapped[date] = mapped_column(Date, nullable=False)
    student_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="SET NULL"),
        index=True,
    )
    applicant_name: Mapped[str] = mapped_column(String(200), nullable=False)
    parent_name: Mapped[str] = mapped_column(String(200), nullable=False)
    parent_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    parent_email: Mapped[Optional[str]] = mapped_column(String(255))
    school_preference: Mapped[Optional[str]] = mapped_column(String(255))
    status: Mapped[RTEStatus] = mapped_column(
        Enum(RTEStatus, name="rte_status", native_enum=False),
        nullable=False,
        default=RTEStatus.DRAFT,
        server_default=RTEStatus.DRAFT.value,
    )
    verification_status: Mapped[Optional[str]] = mapped_column(String(100))
    approval_status: Mapped[Optional[str]] = mapped_column(String(100))
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text)
    progress_percent: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    student: Mapped[Optional["StudentProfile"]] = relationship()
    reviewed_by: Mapped[Optional["User"]] = relationship()
    document_requirements: Mapped[List["RTEDocumentRequirement"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
    )
    status_history: Mapped[List["RTEStatusHistory"]] = relationship(
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="RTEStatusHistory.changed_at",
    )


class RTEDocumentRequirement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Pending / submitted document checklist for an RTE application."""

    __tablename__ = "rte_document_requirements"
    __table_args__ = (
        UniqueConstraint(
            "application_id",
            "document_label",
            name="uq_rte_document_requirements_label",
        ),
    )

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rte_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_label: Mapped[str] = mapped_column(String(100), nullable=False)
    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    is_submitted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="SET NULL"),
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)

    application: Mapped[RTEApplication] = relationship(
        back_populates="document_requirements"
    )


class RTEStatusHistory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Append-only RTE timeline for progress UI."""

    __tablename__ = "rte_status_history"
    __table_args__ = (
        Index("ix_rte_status_history_app", "application_id", "changed_at"),
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="rte_history_progress_percent_bounds",
        ),
    )

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rte_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    from_status: Mapped[Optional[RTEStatus]] = mapped_column(
        Enum(RTEStatus, name="rte_status_from", native_enum=False),
    )
    to_status: Mapped[RTEStatus] = mapped_column(
        Enum(RTEStatus, name="rte_status_to", native_enum=False),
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

    application: Mapped[RTEApplication] = relationship(back_populates="status_history")
    changed_by: Mapped[Optional["User"]] = relationship()
