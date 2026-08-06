"""Focused schema integrity tests for Module 1."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import CheckConstraint, UniqueConstraint, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

REQUIRED_TABLES = {
    "schools",
    "udise_profiles",
    "udise_facilities",
    "users",
    "roles",
    "user_role_assignments",
    "login_sessions",
    "email_verification_tokens",
    "password_reset_tokens",
    "parent_profiles",
    "teacher_profiles",
    "student_profiles",
    "parent_student_links",
    "academic_years",
    "classes",
    "sections",
    "subjects",
    "enrollments",
    "teacher_assignments",
    "timetable_periods",
    "timetable_entries",
    "attendance_sessions",
    "attendance_records",
    "homework",
    "homework_attachments",
    "homework_submissions",
    "exams",
    "exam_subjects",
    "exam_marks",
    "grading_scales",
    "fee_categories",
    "fee_structures",
    "fee_invoices",
    "fee_invoice_items",
    "fee_payments",
    "fee_payment_allocations",
    "fee_receipts",
    "admission_applications",
    "admission_guardians",
    "admission_documents",
    "admission_status_history",
    "rte_applications",
    "rte_document_requirements",
    "rte_status_history",
    "file_objects",
    "student_documents",
    "student_document_versions",
    "notices",
    "notice_read_receipts",
    "conversations",
    "conversation_participants",
    "messages",
    "message_attachments",
    "message_read_receipts",
    "notifications",
    "notification_deliveries",
    "health_profiles",
    "allergies",
    "vaccinations",
    "health_notes",
    "drivers",
    "vehicles",
    "routes",
    "route_stops",
    "student_transport_assignments",
    "bus_location_events",
    "audit_logs",
    "teacher_leave_requests",
}


def test_all_required_tables_exist(metadata):
    missing = REQUIRED_TABLES - set(metadata.tables.keys())
    assert not missing, f"Missing tables: {sorted(missing)}"
    assert len(metadata.tables) >= len(REQUIRED_TABLES)


def test_uuid_primary_keys(metadata):
    for name, table in metadata.tables.items():
        pk_cols = list(table.primary_key.columns)
        assert len(pk_cols) == 1, f"{name} should have a single PK"
        assert pk_cols[0].name == "id", f"{name} PK should be named id"
        assert (
            "UUID" in str(pk_cols[0].type).upper()
            or pk_cols[0].type.python_type is uuid.UUID
        )


def test_tenant_tables_have_school_id(metadata):
    tenant_tables = {
        "parent_profiles",
        "teacher_profiles",
        "student_profiles",
        "academic_years",
        "classes",
        "sections",
        "subjects",
        "enrollments",
        "attendance_sessions",
        "homework",
        "exams",
        "fee_invoices",
        "fee_payments",
        "admission_applications",
        "rte_applications",
        "notices",
        "conversations",
        "notifications",
        "health_profiles",
        "vehicles",
        "routes",
        "audit_logs",
    }
    for name in tenant_tables:
        assert "school_id" in metadata.tables[name].c, f"{name} missing school_id"


def test_soft_delete_columns_present(metadata):
    soft_delete_tables = {
        "schools",
        "users",
        "student_profiles",
        "teacher_profiles",
        "parent_profiles",
        "homework",
        "exams",
        "notices",
        "file_objects",
    }
    for name in soft_delete_tables:
        assert "deleted_at" in metadata.tables[name].c, f"{name} missing deleted_at"


def test_immutable_financial_tables_have_no_soft_delete(metadata):
    for name in (
        "fee_invoices",
        "fee_payments",
        "fee_receipts",
        "audit_logs",
        "messages",
    ):
        assert "deleted_at" not in metadata.tables[name].c, (
            f"{name} should not soft-delete"
        )


def test_unique_constraints_cover_key_identifiers(metadata):
    def has_unique(table_name: str, *columns: str) -> bool:
        table = metadata.tables[table_name]
        colset = set(columns)
        for constraint in table.constraints:
            if isinstance(constraint, UniqueConstraint):
                if {c.name for c in constraint.columns} == colset:
                    return True
        # Also accept unique indexes
        for index in table.indexes:
            if index.unique and {c.name for c in index.columns} == colset:
                return True
        # Column-level unique
        if len(columns) == 1 and table.c[columns[0]].unique:
            return True
        return False

    assert has_unique("users", "email")
    assert has_unique("udise_profiles", "udise_code")
    assert has_unique("student_profiles", "school_id", "admission_number")
    assert has_unique("enrollments", "section_id", "roll_number")
    assert has_unique("fee_invoices", "school_id", "invoice_number")
    assert has_unique("roles", "code")


def test_foreign_keys_are_declared(metadata):
    enrollment = metadata.tables["enrollments"]
    fk_targets = {
        tuple(sorted(fk.column.name for fk in fkc.elements)): fkc.referred_table.name
        for fkc in enrollment.foreign_key_constraints
    }
    assert ("student_id",) in fk_targets or any(
        "student_id" in {e.parent.name for e in fkc.elements}
        for fkc in enrollment.foreign_key_constraints
    )
    referred = {fkc.referred_table.name for fkc in enrollment.foreign_key_constraints}
    assert {
        "student_profiles",
        "sections",
        "classes",
        "academic_years",
        "schools",
    } <= referred


def test_check_constraints_exist_for_money_and_dates(metadata):
    fee_invoices = metadata.tables["fee_invoices"]
    check_names = {
        (c.name or "")
        for c in fee_invoices.constraints
        if isinstance(c, CheckConstraint)
    }
    assert any("fee_invoice_total_nonneg" in name for name in check_names)
    assert any("fee_invoice_outstanding_nonneg" in name for name in check_names)

    academic_years = metadata.tables["academic_years"]
    ay_checks = {
        (c.name or "")
        for c in academic_years.constraints
        if isinstance(c, CheckConstraint)
    }
    assert any("academic_year_date_order" in name for name in ay_checks)


def test_partial_unique_indexes_for_role_assignments(metadata):
    table = metadata.tables["user_role_assignments"]
    index_names = {idx.name for idx in table.indexes}
    assert "uq_user_role_school_active" in index_names
    assert "uq_user_role_global_active" in index_names


def test_file_objects_storage_abstraction(metadata):
    table = metadata.tables["file_objects"]
    assert "provider" in table.c
    assert "storage_key" in table.c
    assert has_named_unique(table, "provider", "storage_key")


def has_named_unique(table, *columns: str) -> bool:
    colset = set(columns)
    for constraint in table.constraints:
        if isinstance(constraint, UniqueConstraint):
            if {c.name for c in constraint.columns} == colset:
                return True
    return False


def test_postgresql_ddl_compiles_for_every_table(metadata):
    dialect = postgresql.dialect()
    for name, table in metadata.tables.items():
        ddl = str(CreateTable(table).compile(dialect=dialect))
        assert f"CREATE TABLE {name}" in ddl or f'CREATE TABLE "{name}"' in ddl
        assert "UUID" in ddl


def test_no_duplicate_indexes(metadata):
    for table in metadata.tables.values():
        seen: set[tuple] = set()
        for index in table.indexes:
            columns = tuple(column.name for column in index.columns)
            # Partial/unique indexes may share columns with a plain index.
            where = str(index.dialect_options.get("postgresql", {}).get("where"))
            key = (columns, bool(index.unique), where)
            assert key not in seen, f"{table.name} has duplicate indexes for {columns}"
            seen.add(key)


def test_foreign_keys_are_indexed(metadata):
    for table in metadata.tables.values():
        leading_sets = [
            tuple(column.name for column in index.columns) for index in table.indexes
        ]
        for constraint in table.constraints:
            if isinstance(constraint, UniqueConstraint):
                leading_sets.append(tuple(c.name for c in constraint.columns))
            if constraint.__class__.__name__ == "PrimaryKeyConstraint":
                leading_sets.append(tuple(c.name for c in constraint.columns))

        for fk in table.foreign_key_constraints:
            cols = tuple(element.parent.name for element in fk.elements)
            covered = any(entry[: len(cols)] == cols for entry in leading_sets)
            assert covered, f"{table.name}.{cols[0]} FK is missing a leading index"


def test_phase3_integrity_checks(metadata):
    homework = metadata.tables["homework"]
    homework_checks = {
        (c.name or "") for c in homework.constraints if isinstance(c, CheckConstraint)
    }
    assert any("homework_due_after_assigned" in name for name in homework_checks)

    fee_invoices = metadata.tables["fee_invoices"]
    fee_checks = {
        (c.name or "")
        for c in fee_invoices.constraints
        if isinstance(c, CheckConstraint)
    }
    assert any("fee_invoice_due_after_issue" in name for name in fee_checks)

    files = metadata.tables["file_objects"]
    file_checks = {
        (c.name or "") for c in files.constraints if isinstance(c, CheckConstraint)
    }
    assert any("file_size_positive" in name for name in file_checks)


def test_audit_log_jsonb_snapshots(metadata):
    table = metadata.tables["audit_logs"]
    assert "before_data" in table.c
    assert "after_data" in table.c
    assert "JSONB" in str(table.c.before_data.type).upper()


def test_model_package_exports():
    from backend import models

    for attr in (
        "School",
        "User",
        "StudentProfile",
        "AttendanceRecord",
        "Homework",
        "Exam",
        "FeeInvoice",
        "AdmissionApplication",
        "RTEApplication",
        "FileObject",
        "Notice",
        "Message",
        "HealthProfile",
        "Vehicle",
        "AuditLog",
        "TeacherLeaveRequest",
    ):
        assert hasattr(models, attr), f"missing export {attr}"


def test_enum_values():
    from backend.models.enums import AttendanceStatus, RoleCode, SchoolStatus

    assert RoleCode.SUPER_ADMIN.value == "super_admin"
    assert AttendanceStatus.ABSENT.value == "absent"
    assert SchoolStatus.APPROVED.value == "approved"


def test_database_url_falls_back_to_settings(monkeypatch):
    """When DATABASE_URL env is unset, settings.database_url is used."""
    from backend.config import reset_settings_cache
    from backend.database import get_database_url

    reset_settings_cache()
    monkeypatch.delenv("DATABASE_URL", raising=False)
    url = get_database_url()
    assert "postgresql" in url
    reset_settings_cache()


def test_configure_database_sqlite_smoke(tmp_path, monkeypatch):
    """ponytail: SQLite checks session plumbing; PostgreSQL owns schema tests."""
    from backend.database import configure_database, session_scope

    db_path = tmp_path / "module1.db"
    url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    engine = configure_database(url)

    # SQLite cannot compile PostgreSQL JSONB / some UUID nuances the same way;
    # only verify engine configuration path works.
    assert engine.url.drivername.startswith("sqlite")

    with session_scope() as session:
        assert session.bind is not None
        assert session.execute(text("PRAGMA foreign_keys")).scalar_one() == 1


def test_relationship_configuration():
    from backend.models.academic import Enrollment
    from backend.models.fee import FeeInvoice, FeePayment
    from backend.models.school import School
    from backend.models.user import User, UserRoleAssignment

    assert School.__mapper__.relationships.get("udise_profile") is not None
    assert User.__mapper__.relationships.get("role_assignments") is not None
    assert UserRoleAssignment.__mapper__.relationships.get("role") is not None
    assert Enrollment.__mapper__.relationships.get("student") is not None
    assert FeeInvoice.__mapper__.relationships.get("items") is not None
    assert FeePayment.__mapper__.relationships.get("receipt") is not None


def test_alembic_revision_file_exists():
    from pathlib import Path

    revision = (
        Path(__file__).resolve().parents[1]
        / "backend"
        / "alembic"
        / "versions"
        / "001_initial_schema.py"
    )
    assert revision.exists()
    text = revision.read_text(encoding="utf-8")
    assert "001_initial_schema" in text
    assert "def upgrade" in text
    assert "def downgrade" in text
    assert "create_all" in text
    assert "drop_all" in text
