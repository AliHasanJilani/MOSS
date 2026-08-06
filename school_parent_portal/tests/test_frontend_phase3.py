"""Phase 3 Streamlit structure tests (no browser)."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_frontend_packages_importable():
    from frontend.components import layout, theme, ui
    from frontend.pages import dashboard, login, modules
    from frontend.services import api_client
    from frontend.utils import session

    assert callable(layout.render_sidebar)
    assert callable(theme.inject_theme)
    assert callable(ui.metric_card)
    assert callable(dashboard.render_dashboard)
    assert callable(login.render_login)
    assert callable(modules.render_module_page)
    assert api_client.ApiClient
    assert callable(session.init_session)


def test_module_pages_cover_build_order():
    from frontend.components.layout import MODULE_PAGES
    from frontend.pages.modules import MODULE_BLURBS

    expected = {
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
    }
    assert "Dashboard" in MODULE_PAGES
    assert expected.issubset(set(MODULE_PAGES))
    assert expected == set(MODULE_BLURBS)


def test_theme_tokens():
    from frontend.components.theme import theme_tokens

    light = theme_tokens("light")
    dark = theme_tokens("dark")
    assert light["accent"] != dark["accent"]
    assert "bg" in light and "bg" in dark


def test_api_client_builds_default_base_url(monkeypatch):
    monkeypatch.setenv("API_HOST", "0.0.0.0")
    monkeypatch.setenv("API_PORT", "8000")
    from backend.config import reset_settings_cache
    from frontend.services.api_client import ApiClient

    reset_settings_cache()
    client = ApiClient()
    assert client.base_url.startswith("http://127.0.0.1:8000")
    reset_settings_cache()


def test_frontend_app_entry_exists():
    path = PROJECT_ROOT / "frontend" / "app.py"
    text = path.read_text(encoding="utf-8")
    assert "def main()" in text
    assert "render_login" in text
    assert "render_dashboard" in text
