"""School and UDISE directory models."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from backend.models.enums import SchoolStatus, SchoolType

if TYPE_CHECKING:
    from backend.models.user import User


class School(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Tenant root for all school-scoped data."""

    __tablename__ = "schools"
    __table_args__ = (
        Index("ix_schools_name_active", "name"),
        Index("ix_schools_status", "status"),
        Index("ix_schools_city_state", "city", "state"),
        CheckConstraint(
            "teacher_student_ratio IS NULL OR teacher_student_ratio >= 0",
            name="teacher_student_ratio_nonneg",
        ),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    address_line1: Mapped[Optional[str]] = mapped_column(String(255))
    address_line2: Mapped[Optional[str]] = mapped_column(String(255))
    city: Mapped[Optional[str]] = mapped_column(String(100))
    district: Mapped[Optional[str]] = mapped_column(String(100))
    state: Mapped[Optional[str]] = mapped_column(String(100))
    pincode: Mapped[Optional[str]] = mapped_column(String(12))
    country: Mapped[str] = mapped_column(
        String(100), nullable=False, default="India", server_default="India"
    )
    school_type: Mapped[Optional[SchoolType]] = mapped_column(
        Enum(SchoolType, name="school_type", native_enum=False)
    )
    status: Mapped[SchoolStatus] = mapped_column(
        Enum(SchoolStatus, name="school_status", native_enum=False),
        nullable=False,
        default=SchoolStatus.PENDING,
        server_default=SchoolStatus.PENDING.value,
    )
    recognition_status: Mapped[Optional[str]] = mapped_column(String(100))
    management: Mapped[Optional[str]] = mapped_column(String(100))
    board_affiliation: Mapped[Optional[str]] = mapped_column(String(100))
    teacher_student_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    website: Mapped[Optional[str]] = mapped_column(String(255))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    approved_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_schools_approved_by_id_users",
        ),
        index=True,
    )
    suspended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    suspension_reason: Mapped[Optional[str]] = mapped_column(Text)

    udise_profile: Mapped[Optional["UDISEProfile"]] = relationship(
        back_populates="school",
        uselist=False,
        cascade="all, delete-orphan",
    )
    approved_by: Mapped[Optional["User"]] = relationship(foreign_keys=[approved_by_id])


class UDISEProfile(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Searchable UDISE directory entry linked 1:1 with a school."""

    __tablename__ = "udise_profiles"
    __table_args__ = (
        UniqueConstraint("udise_code", name="uq_udise_profiles_udise_code"),
        Index(
            "ix_udise_profiles_search",
            "udise_code",
            "recognition_status",
            "school_type",
        ),
        CheckConstraint(
            "teacher_count IS NULL OR teacher_count >= 0",
            name="teacher_count_nonneg",
        ),
        CheckConstraint(
            "student_count IS NULL OR student_count >= 0",
            name="student_count_nonneg",
        ),
        CheckConstraint(
            "teacher_student_ratio IS NULL OR teacher_student_ratio >= 0",
            name="udise_ratio_nonneg",
        ),
    )

    school_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schools.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    udise_code: Mapped[str] = mapped_column(String(20), nullable=False)
    recognition_status: Mapped[Optional[str]] = mapped_column(String(100))
    school_type: Mapped[Optional[SchoolType]] = mapped_column(
        Enum(SchoolType, name="udise_school_type", native_enum=False)
    )
    management: Mapped[Optional[str]] = mapped_column(String(100))
    address: Mapped[Optional[str]] = mapped_column(Text)
    district: Mapped[Optional[str]] = mapped_column(String(100))
    state: Mapped[Optional[str]] = mapped_column(String(100))
    pincode: Mapped[Optional[str]] = mapped_column(String(12))
    teacher_count: Mapped[Optional[int]] = mapped_column(Integer)
    student_count: Mapped[Optional[int]] = mapped_column(Integer)
    teacher_student_ratio: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2))
    parent_friendly_summary: Mapped[Optional[str]] = mapped_column(Text)

    school: Mapped[School] = relationship(back_populates="udise_profile")
    facilities: Mapped[Optional["UDISEFacility"]] = relationship(
        back_populates="udise_profile",
        uselist=False,
        cascade="all, delete-orphan",
    )


class UDISEFacility(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Facility flags for parent-friendly UDISE display."""

    __tablename__ = "udise_facilities"
    __table_args__ = (
        CheckConstraint(
            "toilet_count IS NULL OR toilet_count >= 0",
            name="toilet_count_nonneg",
        ),
    )

    udise_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("udise_profiles.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    has_library: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_laboratory: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_playground: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_electricity: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_drinking_water: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_toilets: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    has_internet: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    toilet_count: Mapped[Optional[int]] = mapped_column(Integer)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    udise_profile: Mapped[UDISEProfile] = relationship(back_populates="facilities")
