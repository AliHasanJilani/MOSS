# Database Documentation — Smart Parent School Portal

## Architecture decisions

| Decision | Choice |
|----------|--------|
| Tenancy | Shared schema with `school_id` scoping |
| Primary keys | UUID (`uuid4`) |
| Soft delete | Mutable domain rows via `deleted_at`; financial / message / audit / status history append-only |
| Enums | VARCHAR-backed (`native_enum=False`) for safer Alembic diffs |
| Money / marks | `Numeric` |
| Flexible metadata | PostgreSQL `JSONB` (audit snapshots, notification payloads, file meta) |
| File storage | `file_objects.provider` + `storage_key` (local now, S3-ready) |

## Table inventory (68)

### Identity and tenancy
`schools`, `udise_profiles`, `udise_facilities`, `roles`, `users`, `user_role_assignments`, `login_sessions`, `email_verification_tokens`, `password_reset_tokens`, `parent_profiles`, `teacher_profiles`, `student_profiles`, `parent_student_links`

### Academics
`academic_years`, `classes`, `sections`, `subjects`, `enrollments`, `teacher_assignments`, `timetable_periods`, `timetable_entries`, `teacher_leave_requests`

### Learning operations
`attendance_sessions`, `attendance_records`, `homework`, `homework_attachments`, `homework_submissions`, `exams`, `exam_subjects`, `exam_marks`, `grading_scales`

### Fees
`fee_categories`, `fee_structures`, `fee_invoices`, `fee_invoice_items`, `fee_payments`, `fee_payment_allocations`, `fee_receipts`

### Admissions and RTE
`admission_applications`, `admission_guardians`, `admission_documents`, `admission_status_history`, `rte_applications`, `rte_document_requirements`, `rte_status_history`

### Documents and communication
`file_objects`, `student_documents`, `student_document_versions`, `notices`, `notice_read_receipts`, `conversations`, `conversation_participants`, `messages`, `message_attachments`, `message_read_receipts`, `notifications`, `notification_deliveries`

### Health and transport
`health_profiles`, `allergies`, `vaccinations`, `health_notes`, `drivers`, `vehicles`, `routes`, `route_stops`, `student_transport_assignments`, `bus_location_events`

### Governance
`audit_logs`

## Cascade policy

| Pattern | `ondelete` | Rationale |
|---------|------------|-----------|
| Tenant ownership (profiles → school) | `RESTRICT` | Prevent accidental school wipe |
| Child of soft entity (sections → class) | `CASCADE` | Structural children |
| Optional actor references | `SET NULL` | Preserve history when user removed |
| Financial invoice links | `RESTRICT` | Protect money trail |
| UDISE 1:1 under school | `CASCADE` | Directory entry owned by school |

Soft delete is preferred over hard delete for schools, users, and operational rows. Hard `CASCADE` is reserved for owned structural children.

## Entity relationship overview

```mermaid
erDiagram
    SCHOOLS ||--o| UDISE_PROFILES : has
    UDISE_PROFILES ||--o| UDISE_FACILITIES : has
    USERS ||--o{ USER_ROLE_ASSIGNMENTS : has
    ROLES ||--o{ USER_ROLE_ASSIGNMENTS : grants
    SCHOOLS ||--o{ USER_ROLE_ASSIGNMENTS : scopes
    USERS ||--o| PARENT_PROFILES : is
    USERS ||--o| TEACHER_PROFILES : is
    USERS ||--o| STUDENT_PROFILES : may_be
    PARENT_PROFILES ||--o{ PARENT_STUDENT_LINKS : links
    STUDENT_PROFILES ||--o{ PARENT_STUDENT_LINKS : linked
    SCHOOLS ||--o{ ACADEMIC_YEARS : owns
    ACADEMIC_YEARS ||--o{ CLASSES : contains
    CLASSES ||--o{ SECTIONS : contains
    STUDENT_PROFILES ||--o{ ENROLLMENTS : enrolls
    SECTIONS ||--o{ ENROLLMENTS : hosts
    SECTIONS ||--o{ ATTENDANCE_SESSIONS : marks
    ATTENDANCE_SESSIONS ||--o{ ATTENDANCE_RECORDS : includes
    SECTIONS ||--o{ HOMEWORK : assigns
    EXAMS ||--o{ EXAM_SUBJECTS : includes
    EXAMS ||--o{ EXAM_MARKS : scores
    STUDENT_PROFILES ||--o{ FEE_INVOICES : billed
    FEE_PAYMENTS ||--o{ FEE_PAYMENT_ALLOCATIONS : allocates
    FEE_INVOICES ||--o{ FEE_PAYMENT_ALLOCATIONS : receives
    STUDENT_PROFILES ||--o| HEALTH_PROFILES : has
    ROUTES ||--o{ STUDENT_TRANSPORT_ASSIGNMENTS : carries
    FILE_OBJECTS ||--o{ STUDENT_DOCUMENT_VERSIONS : stores
```

## Integrity highlights (Phase 3)

- Every foreign key column is indexed (leading-column coverage).
- Partial unique indexes prevent double role assignment (global vs school-scoped).
- At most one current academic year per school (partial unique).
- Teacher / room timetable clash prevention (partial unique).
- Money, marks, progress, capacity, file size, and date-order check constraints.
- Immutable fee invoices / payments / receipts / messages / audit logs (no soft-delete column).

## Migration

Initial revision: `backend/alembic/versions/001_initial_schema.py`  
Applies `Base.metadata.create_all` / `drop_all` in FK-safe order.

```bash
cd backend
set DATABASE_URL=postgresql+psycopg://...
alembic -c alembic.ini upgrade head
```
