"""Login page."""

from __future__ import annotations

import streamlit as st

from backend.config import get_settings
from frontend.components.theme import inject_theme
from frontend.components.ui import show_error, show_success
from frontend.services.api_client import ApiError
from frontend.utils.session import login


def render_login() -> None:
    settings = get_settings()
    theme = st.session_state.get("theme", settings.default_theme)
    inject_theme(theme)

    st.markdown(
        f"<div class='portal-brand' style='margin: 2rem 0 0.5rem'>{settings.app_name}</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p class='portal-muted'>Sign in to manage academics, fees, attendance, and parent communication.</p>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        with st.form("login_form", clear_on_submit=False):
            email = st.text_input("Email", placeholder="teacher@demo.school")
            password = st.text_input("Password", type="password")
            remember = st.checkbox("Remember me", value=False)
            submitted = st.form_submit_button("Sign in", use_container_width=True)
            if submitted:
                if not email or not password:
                    show_error("Email and password are required.")
                else:
                    try:
                        with st.spinner("Signing in..."):
                            login(email.strip(), password, remember_me=remember)
                        show_success("Welcome back.")
                        st.rerun()
                    except ApiError as exc:
                        show_error(exc.message)

        st.caption("Demo: teacher@demo.school / ChangeMe123! (after seed)")
