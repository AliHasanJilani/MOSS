"""Sidebar and top navigation."""

from __future__ import annotations

import streamlit as st

from backend.config import get_settings
from frontend.components.theme import inject_theme
from frontend.utils.session import display_name, logout

MODULE_PAGES = [
    "Dashboard",
    "Students",
    "Parents",
    "Teachers",
    "Classes",
    "Sections",
    "Attendance",
    "Homework",
    "Timetable",
    "Exams",
    "Fees",
    "Admissions",
    "RTE Tracker",
    "Documents",
    "Messaging",
    "Notice Board",
    "UDISE",
    "Health",
    "Transport",
    "Reports",
    "Analytics",
]


def render_sidebar() -> str:
    settings = get_settings()
    theme = st.session_state.get("theme", settings.default_theme)
    inject_theme(theme)

    with st.sidebar:
        st.markdown(f"### {settings.app_name}")
        st.caption(display_name())
        page = st.radio("Navigate", MODULE_PAGES, key="nav_page_radio")
        st.session_state["nav_page"] = page
        st.divider()
        new_theme = st.radio(
            "Appearance",
            ["light", "dark"],
            index=0 if theme == "light" else 1,
            horizontal=True,
            key="theme_radio",
        )
        if new_theme != theme:
            st.session_state["theme"] = new_theme
            st.rerun()
        if st.button("Log out", use_container_width=True):
            logout()
            st.rerun()
    return page


def render_topnav(page: str) -> None:
    user = st.session_state.get("user") or {}
    roles = ", ".join(r.get("code", "") for r in user.get("roles", [])) or "—"
    st.markdown(
        f"""
        <div class="portal-topnav">
            <div class="portal-brand">{page}</div>
            <div class="portal-muted">Roles: {roles}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
