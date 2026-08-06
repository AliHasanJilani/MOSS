"""Declarative base and reusable ORM mixins."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Optional, cast

from sqlalchemy import DateTime, ForeignKey, MetaData, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    declared_attr,
    mapped_column,
    relationship,
)

# Stable naming for Alembic diffs across environments.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Application declarative base."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    """Created/updated timestamps in UTC."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """Soft-delete support without destroying historical links."""

    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self, when: Optional[datetime] = None) -> None:
        self.deleted_at = when or datetime.now(UTC)

    def restore(self) -> None:
        self.deleted_at = None


class UUIDPrimaryKeyMixin:
    """UUID primary key for all mutable domain tables."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TenantMixin:
    """School-scoped multi-tenancy.

    Super-admin / platform rows may leave school_id NULL where explicitly allowed.
    """

    @declared_attr
    def school_id(cls) -> Mapped[Optional[uuid.UUID]]:
        return mapped_column(
            UUID(as_uuid=True),
            ForeignKey("schools.id", ondelete="RESTRICT"),
            nullable=True,
            index=True,
        )

    @declared_attr
    def school(cls):
        return relationship(
            "School",
            foreign_keys=f"{cast(Any, cls).__name__}.school_id",
            lazy="selectin",
        )


class RequiredTenantMixin:
    """Strict school scoping for tenant-owned operational data."""

    @declared_attr
    def school_id(cls) -> Mapped[uuid.UUID]:
        return mapped_column(
            UUID(as_uuid=True),
            ForeignKey("schools.id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        )

    @declared_attr
    def school(cls):
        return relationship(
            "School",
            foreign_keys=f"{cast(Any, cls).__name__}.school_id",
            lazy="selectin",
        )
