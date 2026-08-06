"""Fee structures, invoices, payments, and receipts."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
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
    Numeric,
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
from backend.models.enums import FeeInvoiceStatus, FeePaymentStatus, PaymentMethod

if TYPE_CHECKING:
    from backend.models.academic import AcademicYear, ClassRoom
    from backend.models.user import StudentProfile, User


class FeeCategory(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Fee category such as monthly, transport, exam."""

    __tablename__ = "fee_categories"
    __table_args__ = (
        UniqueConstraint("school_id", "code", name="uq_fee_categories_code"),
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_recurring: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class FeeStructure(
    UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, RequiredTenantMixin, Base
):
    """Configured fee amount for a class / category / period."""

    __tablename__ = "fee_structures"
    __table_args__ = (
        UniqueConstraint(
            "school_id",
            "academic_year_id",
            "class_id",
            "category_id",
            "period_label",
            name="uq_fee_structures_unique",
        ),
        CheckConstraint("amount >= 0", name="fee_structure_amount_nonneg"),
        CheckConstraint(
            "late_fee_amount IS NULL OR late_fee_amount >= 0",
            name="fee_structure_late_fee_nonneg",
        ),
        CheckConstraint(
            "due_day IS NULL OR (due_day >= 1 AND due_day <= 31)",
            name="fee_structure_due_day_range",
        ),
    )

    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    class_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("classes.id", ondelete="SET NULL"),
        index=True,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    period_label: Mapped[str] = mapped_column(String(50), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    due_day: Mapped[Optional[int]] = mapped_column(Integer)
    late_fee_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2))

    academic_year: Mapped["AcademicYear"] = relationship()
    class_room: Mapped[Optional["ClassRoom"]] = relationship()
    category: Mapped[FeeCategory] = relationship()


class FeeInvoice(UUIDPrimaryKeyMixin, TimestampMixin, RequiredTenantMixin, Base):
    """Immutable-leaning invoice header for a student.

    Soft delete is intentionally omitted; cancel via status instead.
    """

    __tablename__ = "fee_invoices"
    __table_args__ = (
        UniqueConstraint("school_id", "invoice_number", name="uq_fee_invoices_number"),
        CheckConstraint("total_amount >= 0", name="fee_invoice_total_nonneg"),
        CheckConstraint("amount_paid >= 0", name="fee_invoice_paid_nonneg"),
        CheckConstraint(
            "outstanding_amount >= 0", name="fee_invoice_outstanding_nonneg"
        ),
        CheckConstraint("due_date >= issue_date", name="fee_invoice_due_after_issue"),
        CheckConstraint("late_fee_amount >= 0", name="fee_invoice_late_fee_nonneg"),
        Index("ix_fee_invoices_school_status", "school_id", "status"),
        Index("ix_fee_invoices_due_date", "due_date"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    invoice_number: Mapped[str] = mapped_column(String(50), nullable=False)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[FeeInvoiceStatus] = mapped_column(
        Enum(FeeInvoiceStatus, name="fee_invoice_status", native_enum=False),
        nullable=False,
        default=FeeInvoiceStatus.PENDING,
        server_default=FeeInvoiceStatus.PENDING.value,
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    outstanding_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    late_fee_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)

    student: Mapped["StudentProfile"] = relationship()
    academic_year: Mapped["AcademicYear"] = relationship()
    items: Mapped[List["FeeInvoiceItem"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
    )
    allocations: Mapped[List["FeePaymentAllocation"]] = relationship(
        back_populates="invoice"
    )


class FeeInvoiceItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Line item on a fee invoice."""

    __tablename__ = "fee_invoice_items"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="fee_invoice_item_amount_nonneg"),
    )

    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_invoices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    fee_structure_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_structures.id", ondelete="SET NULL"),
        index=True,
    )

    invoice: Mapped[FeeInvoice] = relationship(back_populates="items")
    category: Mapped[FeeCategory] = relationship()
    fee_structure: Mapped[Optional[FeeStructure]] = relationship()


class FeePayment(UUIDPrimaryKeyMixin, TimestampMixin, RequiredTenantMixin, Base):
    """Payment attempt / receipt of money. Append-only financially."""

    __tablename__ = "fee_payments"
    __table_args__ = (
        UniqueConstraint(
            "school_id", "payment_reference", name="uq_fee_payments_reference"
        ),
        CheckConstraint("amount > 0", name="fee_payment_amount_positive"),
        Index("ix_fee_payments_student_status", "student_id", "status"),
        Index("ix_fee_payments_school_paid_at", "school_id", "paid_at"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("student_profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    payment_reference: Mapped[str] = mapped_column(String(80), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    method: Mapped[PaymentMethod] = mapped_column(
        Enum(PaymentMethod, name="payment_method", native_enum=False),
        nullable=False,
        default=PaymentMethod.ONLINE_PLACEHOLDER,
        server_default=PaymentMethod.ONLINE_PLACEHOLDER.value,
    )
    status: Mapped[FeePaymentStatus] = mapped_column(
        Enum(FeePaymentStatus, name="fee_payment_status", native_enum=False),
        nullable=False,
        default=FeePaymentStatus.INITIATED,
        server_default=FeePaymentStatus.INITIATED.value,
    )
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    gateway_transaction_id: Mapped[Optional[str]] = mapped_column(String(120))
    received_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)

    student: Mapped["StudentProfile"] = relationship()
    received_by: Mapped[Optional["User"]] = relationship()
    allocations: Mapped[List["FeePaymentAllocation"]] = relationship(
        back_populates="payment",
        cascade="all, delete-orphan",
    )
    receipt: Mapped[Optional["FeeReceipt"]] = relationship(
        back_populates="payment",
        uselist=False,
        cascade="all, delete-orphan",
    )


class FeePaymentAllocation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Allocation of a payment against one or more invoices."""

    __tablename__ = "fee_payment_allocations"
    __table_args__ = (
        UniqueConstraint(
            "payment_id", "invoice_id", name="uq_fee_payment_allocations_pair"
        ),
        CheckConstraint("amount > 0", name="fee_payment_allocation_amount_positive"),
    )

    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_payments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_invoices.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    payment: Mapped[FeePayment] = relationship(back_populates="allocations")
    invoice: Mapped[FeeInvoice] = relationship(back_populates="allocations")


class FeeReceipt(UUIDPrimaryKeyMixin, TimestampMixin, RequiredTenantMixin, Base):
    """Generated receipt linked to a successful payment."""

    __tablename__ = "fee_receipts"
    __table_args__ = (
        UniqueConstraint("school_id", "receipt_number", name="uq_fee_receipts_number"),
    )

    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("fee_payments.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    receipt_number: Mapped[str] = mapped_column(String(50), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pdf_file_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_objects.id", ondelete="SET NULL"),
        index=True,
    )

    payment: Mapped[FeePayment] = relationship(back_populates="receipt")
