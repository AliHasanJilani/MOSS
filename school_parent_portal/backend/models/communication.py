"""Notices, messaging, and notifications."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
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
from backend.models.enums import (
    ConversationType,
    DeliveryChannel,
    DeliveryStatus,
    MessageStatus,
    NoticeType,
    NotificationType,
)

if TYPE_CHECKING:
    from backend.models.academic import ClassRoom, Section
    from backend.models.document import FileObject
    from backend.models.user import User


class Notice(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """School notice board entry."""

    __tablename__ = "notices"
    __table_args__ = (
        Index("ix_notices_school_type", "school_id", "notice_type"),
        Index("ix_notices_pinned", "school_id", "is_pinned", "published_at"),
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    notice_type: Mapped[NoticeType] = mapped_column(
        Enum(NoticeType, name="notice_type", native_enum=False),
        nullable=False,
        default=NoticeType.GENERAL,
        server_default=NoticeType.GENERAL.value,
    )
    is_pinned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    class_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("classes.id", ondelete="SET NULL"),
        index=True,
    )
    section_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="SET NULL"),
        index=True,
    )
    attachment_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="SET NULL"),
        index=True,
    )

    created_by: Mapped[Optional["User"]] = relationship()
    class_room: Mapped[Optional["ClassRoom"]] = relationship()
    section: Mapped[Optional["Section"]] = relationship()
    attachment_file: Mapped[Optional["FileObject"]] = relationship()
    read_receipts: Mapped[List["NoticeReadReceipt"]] = relationship(
        back_populates="notice",
        cascade="all, delete-orphan",
    )


class NoticeReadReceipt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracks which users have read a notice."""

    __tablename__ = "notice_read_receipts"
    __table_args__ = (
        UniqueConstraint("notice_id", "user_id", name="uq_notice_read_receipts"),
    )

    notice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    notice: Mapped[Notice] = relationship(back_populates="read_receipts")
    user: Mapped["User"] = relationship()


class Conversation(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Private or group conversation container."""

    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_school_type", "school_id", "conversation_type"),
    )

    conversation_type: Mapped[ConversationType] = mapped_column(
        Enum(ConversationType, name="conversation_type", native_enum=False),
        nullable=False,
        default=ConversationType.PRIVATE,
        server_default=ConversationType.PRIVATE.value,
    )
    subject: Mapped[Optional[str]] = mapped_column(String(200))
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    created_by: Mapped[Optional["User"]] = relationship()
    participants: Mapped[List["ConversationParticipant"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
    )
    messages: Mapped[List["Message"]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class ConversationParticipant(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base
):
    """User membership in a conversation."""

    __tablename__ = "conversation_participants"
    __table_args__ = (
        UniqueConstraint(
            "conversation_id", "user_id", name="uq_conversation_participants"
        ),
        CheckConstraint("unread_count >= 0", name="unread_count_nonneg"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    unread_count: Mapped[int] = mapped_column(default=0, server_default="0")
    last_read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    muted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    conversation: Mapped[Conversation] = relationship(back_populates="participants")
    user: Mapped["User"] = relationship()


class Message(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Chat message. Soft delete avoided; use status=DELETED."""

    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
        Index("ix_messages_search", "body"),
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[MessageStatus] = mapped_column(
        Enum(MessageStatus, name="message_status", native_enum=False),
        nullable=False,
        default=MessageStatus.SENT,
        server_default=MessageStatus.SENT.value,
    )

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
    sender: Mapped["User"] = relationship()
    attachments: Mapped[List["MessageAttachment"]] = relationship(
        back_populates="message",
        cascade="all, delete-orphan",
    )
    read_receipts: Mapped[List["MessageReadReceipt"]] = relationship(
        back_populates="message",
        cascade="all, delete-orphan",
    )


class MessageAttachment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """File attached to a message."""

    __tablename__ = "message_attachments"

    message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    message: Mapped[Message] = relationship(back_populates="attachments")
    file: Mapped["FileObject"] = relationship()


class MessageReadReceipt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Per-user read tracking for messages."""

    __tablename__ = "message_read_receipts"
    __table_args__ = (
        UniqueConstraint("message_id", "user_id", name="uq_message_read_receipts"),
    )

    message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    message: Mapped[Message] = relationship(back_populates="read_receipts")
    user: Mapped["User"] = relationship()


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, RequiredTenantMixin, Base):
    """In-app / multi-channel notification payload."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),
        Index("ix_notifications_school_type", "school_id", "notification_type"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    notification_type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, name="notification_type", native_enum=False),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    entity_type: Mapped[Optional[str]] = mapped_column(String(50))
    entity_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))
    payload: Mapped[Optional[dict]] = mapped_column(JSONB)

    user: Mapped["User"] = relationship()
    deliveries: Mapped[List["NotificationDelivery"]] = relationship(
        back_populates="notification",
        cascade="all, delete-orphan",
    )


class NotificationDelivery(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Channel delivery attempt (email / SMS / push)."""

    __tablename__ = "notification_deliveries"
    __table_args__ = (Index("ix_notification_deliveries_status", "status", "channel"),)

    notification_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notifications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel: Mapped[DeliveryChannel] = mapped_column(
        Enum(DeliveryChannel, name="delivery_channel", native_enum=False),
        nullable=False,
    )
    status: Mapped[DeliveryStatus] = mapped_column(
        Enum(DeliveryStatus, name="delivery_status", native_enum=False),
        nullable=False,
        default=DeliveryStatus.PENDING,
        server_default=DeliveryStatus.PENDING.value,
    )
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(120))
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    notification: Mapped[Notification] = relationship(back_populates="deliveries")
