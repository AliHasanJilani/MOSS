"""Shared PostgreSQL-backed enumerations for the portal schema."""

from __future__ import annotations

import enum


class RoleCode(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    SCHOOL_ADMIN = "school_admin"
    TEACHER = "teacher"
    PARENT = "parent"
    STUDENT = "student"


class UserStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DISABLED = "disabled"


class SchoolStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class SchoolType(str, enum.Enum):
    PRIMARY = "primary"
    UPPER_PRIMARY = "upper_primary"
    SECONDARY = "secondary"
    HIGHER_SECONDARY = "higher_secondary"
    COMPOSITE = "composite"


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class RelationshipType(str, enum.Enum):
    FATHER = "father"
    MOTHER = "mother"
    GUARDIAN = "guardian"
    OTHER = "other"


class EnrollmentStatus(str, enum.Enum):
    ACTIVE = "active"
    TRANSFERRED = "transferred"
    GRADUATED = "graduated"
    WITHDRAWN = "withdrawn"


class AttendanceStatus(str, enum.Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LEAVE = "leave"
    LATE = "late"


class HomeworkStatus(str, enum.Enum):
    ASSIGNED = "assigned"
    SUBMITTED = "submitted"
    COMPLETED = "completed"
    OVERDUE = "overdue"
    RETURNED = "returned"


class ExamStatus(str, enum.Enum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


class GradeScale(str, enum.Enum):
    LETTER = "letter"
    PERCENTAGE = "percentage"
    GPA = "gpa"


class FeeInvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING = "pending"
    PARTIAL = "partial"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    WAIVED = "waived"


class FeePaymentStatus(str, enum.Enum):
    INITIATED = "initiated"
    SUCCESS = "success"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    UPI = "upi"
    CARD = "card"
    NET_BANKING = "net_banking"
    CHEQUE = "cheque"
    ONLINE_PLACEHOLDER = "online_placeholder"


class AdmissionStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WAITLISTED = "waitlisted"
    WITHDRAWN = "withdrawn"


class RTEStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    DOCUMENTS_PENDING = "documents_pending"
    UNDER_VERIFICATION = "under_verification"
    APPROVED = "approved"
    REJECTED = "rejected"
    WAITLISTED = "waitlisted"


class DocumentCategory(str, enum.Enum):
    BIRTH_CERTIFICATE = "birth_certificate"
    TRANSFER_CERTIFICATE = "transfer_certificate"
    AADHAR = "aadhar"
    MARKSHEET = "marksheet"
    MEDICAL_CERTIFICATE = "medical_certificate"
    PASSPORT_PHOTO = "passport_photo"
    OTHER = "other"


class StorageProvider(str, enum.Enum):
    LOCAL = "local"
    S3 = "s3"


class NoticeType(str, enum.Enum):
    TEACHER = "teacher"
    CIRCULAR = "circular"
    HOLIDAY = "holiday"
    PTM = "ptm"
    EMERGENCY = "emergency"
    GENERAL = "general"


class ConversationType(str, enum.Enum):
    PRIVATE = "private"
    GROUP = "group"


class MessageStatus(str, enum.Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    DELETED = "deleted"


class NotificationType(str, enum.Enum):
    ATTENDANCE = "attendance"
    HOMEWORK = "homework"
    FEE = "fee"
    EXAM = "exam"
    NOTICE = "notice"
    MESSAGE = "message"
    ADMISSION = "admission"
    RTE = "rte"
    TRANSPORT = "transport"
    SYSTEM = "system"


class DeliveryChannel(str, enum.Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class DeliveryStatus(str, enum.Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"


class TransportStatus(str, enum.Enum):
    IDLE = "idle"
    ON_ROUTE = "on_route"
    DELAYED = "delayed"
    ARRIVED = "arrived"
    OUT_OF_SERVICE = "out_of_service"


class LeaveRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
