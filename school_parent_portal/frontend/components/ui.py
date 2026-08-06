"""Reusable UI atoms."""

from __future__ import annotations

from typing import Optional

import streamlit as st


def metric_card(title: str, value: str, hint: Optional[str] = None) -> None:
    hint_html = f'<div class="portal-muted">{hint}</div>' if hint else ""
    st.markdown(
        f"""
        <div class="portal-card">
            <h3>{title}</h3>
            <div class="value">{value}</div>
            {hint_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: Optional[str] = None) -> None:
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)


def loading(label: str = "Loading..."):
    return st.spinner(label)


def show_error(message: str) -> None:
    st.error(message)


def show_success(message: str) -> None:
    st.success(message)


def empty_state(message: str) -> None:
    st.info(message)
