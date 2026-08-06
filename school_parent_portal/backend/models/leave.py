"""Teacher leave requests."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import (
    Base,
    RequiredTenantMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from backend.models.enums import LeaveRequestStatus

if TYPE_CHECKING:
    from backend.models.user import TeacherProfile, User


class TeacherLeaveRequest(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Leave request submitted by a teacher."""

    __tablename__ = "teacher_leave_requests"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="teacher_leave_date_order"),
        Index("ix_teacher_leave_requests_status", "school_id", "status"),
    )

    teacher_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teacher_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[LeaveRequestStatus] = mapped_column(
        Enum(LeaveRequestStatus, name="leave_request_status", native_enum=False),
        nullable=False,
        default=LeaveRequestStatus.PENDING,
        server_default=LeaveRequestStatus.PENDING.value,
    )
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    review_notes: Mapped[Optional[str]] = mapped_column(Text)

    teacher: Mapped["TeacherProfile"] = relationship()
    reviewed_by: Mapped[Optional["User"]] = relationship()
