"""File storage metadata and student document locker."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import (
    Base,
    RequiredTenantMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from backend.models.enums import DocumentCategory, StorageProvider

if TYPE_CHECKING:
    from backend.models.user import StudentProfile, User


class FileObject(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Storage-agnostic uploaded file metadata.

    provider + storage_key allow local folder now and S3 later without schema changes.
    """

    __tablename__ = "file_objects"
    __table_args__ = (
        UniqueConstraint(
            "provider", "storage_key", name="uq_file_objects_provider_key"
        ),
        Index("ix_file_objects_checksum", "checksum_sha256"),
        CheckConstraint("size_bytes > 0", name="file_size_positive"),
    )

    school_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schools.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    uploaded_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    extension: Mapped[str] = mapped_column(String(20), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    provider: Mapped[StorageProvider] = mapped_column(
        Enum(StorageProvider, name="storage_provider", native_enum=False),
        nullable=False,
        default=StorageProvider.LOCAL,
        server_default=StorageProvider.LOCAL.value,
    )
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    checksum_sha256: Mapped[Optional[str]] = mapped_column(String(64))
    meta: Mapped[Optional[dict]] = mapped_column(JSONB)

    uploaded_by: Mapped[Optional["User"]] = relationship()


class StudentDocument(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Logical document in the student document locker."""

    __tablename__ = "student_documents"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "category",
            "title",
            name="uq_student_documents_title",
        ),
        Index("ix_student_documents_student_category", "student_id", "category"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[DocumentCategory] = mapped_column(
        Enum(DocumentCategory, name="document_category", native_enum=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    current_version_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "student_document_versions.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_student_documents_current_version",
        ),
        index=True,
    )

    student: Mapped["StudentProfile"] = relationship()
    versions: Mapped[List["StudentDocumentVersion"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        foreign_keys="StudentDocumentVersion.document_id",
    )


class StudentDocumentVersion(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Version history for a student document."""

    __tablename__ = "student_document_versions"
    __table_args__ = (
        UniqueConstraint(
            "document_id", "version_number", name="uq_student_document_versions_number"
        ),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    uploaded_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    change_note: Mapped[Optional[str]] = mapped_column(String(255))

    document: Mapped[StudentDocument] = relationship(
        back_populates="versions",
        foreign_keys=[document_id],
    )
    file: Mapped[FileObject] = relationship()
    uploaded_by: Mapped[Optional["User"]] = relationship()
