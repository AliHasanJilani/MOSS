"""Student health profiles and related medical records."""

from __future__ import annotations

import uuid
from datetime import date
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Date, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import (
    Base,
    RequiredTenantMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

if TYPE_CHECKING:
    from backend.models.user import StudentProfile, User


class HealthProfile(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Core medical profile for a student."""

    __tablename__ = "health_profiles"
    __table_args__ = (
        UniqueConstraint("student_id", name="uq_health_profiles_student"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    blood_group: Mapped[Optional[str]] = mapped_column(String(10))
    medical_history: Mapped[Optional[str]] = mapped_column(Text)
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(String(150))
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(String(30))
    emergency_contact_relation: Mapped[Optional[str]] = mapped_column(String(50))
    physician_name: Mapped[Optional[str]] = mapped_column(String(150))
    physician_phone: Mapped[Optional[str]] = mapped_column(String(30))

    student: Mapped["StudentProfile"] = relationship()
    allergies: Mapped[List["Allergy"]] = relationship(
        back_populates="health_profile",
        cascade="all, delete-orphan",
    )
    vaccinations: Mapped[List["Vaccination"]] = relationship(
        back_populates="health_profile",
        cascade="all, delete-orphan",
    )
    notes: Mapped[List["HealthNote"]] = relationship(
        back_populates="health_profile",
        cascade="all, delete-orphan",
    )


class Allergy(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Allergy entry on a health profile."""

    __tablename__ = "allergies"

    health_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("health_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    allergen: Mapped[str] = mapped_column(String(150), nullable=False)
    severity: Mapped[Optional[str]] = mapped_column(String(50))
    reaction: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    health_profile: Mapped[HealthProfile] = relationship(back_populates="allergies")


class Vaccination(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Vaccination record."""

    __tablename__ = "vaccinations"

    health_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("health_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    vaccine_name: Mapped[str] = mapped_column(String(150), nullable=False)
    dose_label: Mapped[Optional[str]] = mapped_column(String(50))
    administered_on: Mapped[Optional[date]] = mapped_column(Date)
    next_due_on: Mapped[Optional[date]] = mapped_column(Date)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    health_profile: Mapped[HealthProfile] = relationship(back_populates="vaccinations")


class HealthNote(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Doctor / nurse / school health notes."""

    __tablename__ = "health_notes"
    __table_args__ = (
        Index("ix_health_notes_profile", "health_profile_id", "created_at"),
    )

    health_profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("health_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    note_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="general", server_default="general"
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    authored_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    note_date: Mapped[Optional[date]] = mapped_column(Date)

    health_profile: Mapped[HealthProfile] = relationship(back_populates="notes")
    authored_by: Mapped[Optional["User"]] = relationship()
