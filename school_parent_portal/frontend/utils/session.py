"""Streamlit session helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Optional

import streamlit as st

from backend.config import get_settings
from frontend.services.api_client import ApiClient, ApiError

SESSION_KEYS = (
    "access_token",
    "refresh_token",
    "user",
    "theme",
    "last_activity",
    "remember_me",
)


def init_session() -> None:
    settings = get_settings()
    defaults = {
        "access_token": None,
        "refresh_token": None,
        "user": None,
        "theme": settings.default_theme,
        "last_activity": None,
        "remember_me": False,
        "nav_page": "Dashboard",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def is_authenticated() -> bool:
    return bool(st.session_state.get("access_token") and st.session_state.get("user"))


def api_client() -> ApiClient:
    return ApiClient(token=st.session_state.get("access_token"))


def touch_activity() -> None:
    st.session_state["last_activity"] = datetime.now(UTC).isoformat()


def session_timed_out() -> bool:
    settings = get_settings()
    raw = st.session_state.get("last_activity")
    if not raw or not is_authenticated():
        return False
    if st.session_state.get("remember_me"):
        return False
    last = datetime.fromisoformat(raw)
    if last.tzinfo is None:
        last = last.replace(tzinfo=UTC)
    idle_minutes = (datetime.now(UTC) - last).total_seconds() / 60
    return idle_minutes > settings.session_timeout_minutes


def clear_auth() -> None:
    for key in ("access_token", "refresh_token", "user", "last_activity", "remember_me"):
        st.session_state[key] = None if key != "remember_me" else False


def login(email: str, password: str, remember_me: bool = False) -> dict[str, Any]:
    client = ApiClient()
    tokens = client.login(email, password, remember_me=remember_me)
    st.session_state["access_token"] = tokens["access_token"]
    st.session_state["refresh_token"] = tokens["refresh_token"]
    st.session_state["remember_me"] = remember_me
    client.token = tokens["access_token"]
    user = client.me()
    st.session_state["user"] = user
    touch_activity()
    return user


def logout() -> None:
    token = st.session_state.get("access_token")
    refresh = st.session_state.get("refresh_token")
    if token:
        try:
            ApiClient(token=token).logout(refresh)
        except ApiError:
            pass
    clear_auth()


def ensure_fresh_session() -> bool:
    """Return False if user must re-login."""
    if not is_authenticated():
        return False
    if session_timed_out():
        clear_auth()
        return False
    touch_activity()
    return True


def current_roles() -> list[str]:
    user = st.session_state.get("user") or {}
    return [r.get("code") for r in user.get("roles", []) if r.get("code")]


def display_name() -> str:
    user = st.session_state.get("user") or {}
    return user.get("display_name") or user.get("email") or "User"
