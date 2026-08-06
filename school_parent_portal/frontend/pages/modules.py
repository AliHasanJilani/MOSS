"""Generic module placeholder pages (full CRUD in Phase 5)."""

from __future__ import annotations

import streamlit as st

from frontend.components.ui import empty_state, page_header

MODULE_BLURBS = {
    "Students": "Enrollments, profiles, RTE flags, and parent links.",
    "Parents": "Guardian accounts and student relationships.",
    "Teachers": "Staff profiles, designations, and class assignments.",
    "Classes": "Academic class catalog per school year.",
    "Sections": "Section rosters and class-teacher mapping.",
    "Attendance": "Daily marking, leave, and parent alerts.",
    "Homework": "Assignments, submissions, and feedback.",
    "Timetable": "Period grid and teacher load.",
    "Exams": "Schedules, marks entry, and result publish.",
    "Fees": "Invoices, payments, and receipts.",
    "Admissions": "Application pipeline and seat offers.",
    "RTE Tracker": "Right to Education compliance tracking.",
    "Documents": "Secure uploads and document vault.",
    "Messaging": "Parent–teacher threads.",
    "Notice Board": "School-wide and class notices.",
    "UDISE": "UDISE+ profile and census fields.",
    "Health": "Student health records and incidents.",
    "Transport": "Routes, vehicles, and assignments.",
    "Reports": "PDF / Excel / CSV exports.",
    "Analytics": "Cross-module insights.",
}


def render_module_page(name: str) -> None:
    blurb = MODULE_BLURBS.get(name, "Module workspace.")
    page_header(name, blurb)
    empty_state(
        f"{name} UI shell is ready. APIs and data wiring land in Phase 5."
    )
    with st.expander("Planned capabilities"):
        st.markdown(
            """
            - Authenticated CRUD against FastAPI
            - Pagination, filtering, sorting
            - Role-aware actions
            - Notifications where applicable
            """
        )
