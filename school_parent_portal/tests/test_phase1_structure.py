"""Phase 1 — project structure, settings, logging, and app startup tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_expected_directories_exist() -> None:
    expected = [
        "backend/auth",
        "backend/routers",
        "backend/services",
        "backend/middleware",
        "backend/utils",
        "backend/config",
        "backend/schemas",
        "frontend/pages",
        "frontend/components",
        "config",
        "uploads",
        "reports",
        "logs",
        "tests",
    ]
    for rel in expected:
        path = PROJECT_ROOT / rel
        assert path.is_dir(), f"Missing directory: {rel}"


def test_settings_loads_and_creates_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.config import reset_settings_cache
    from backend.config.settings import Settings

    reset_settings_cache()
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))

    settings = Settings()  # type: ignore[call-arg]
    settings.ensure_directories()
    assert settings.upload_dir.is_dir()
    assert settings.reports_dir.is_dir()
    assert settings.log_dir.is_dir()
    assert settings.api_prefix == "/api/v1"
    assert "http://localhost:8501" in settings.cors_origin_list
    reset_settings_cache()


def test_logging_setup(tmp_path: Path) -> None:
    from backend.utils.logging import get_logger, setup_logging

    logger = setup_logging(
        level="DEBUG", log_dir=tmp_path, json_logs=False, force=True
    )
    logger.info("phase1-log-check")
    named = get_logger("phase1")
    assert named.name == "school_parent_portal.phase1"
    assert (tmp_path / "app.log").exists()


def test_health_endpoints() -> None:
    from backend.app import create_app

    client = TestClient(create_app())
    for path in ("/health", "/ready", "/api/v1/health", "/api/v1/ready"):
        response = client.get(path)
        assert response.status_code == 200, path
        body = response.json()
        assert body["status"] in {"ok", "ready"}
        assert "version" in body


def test_openapi_docs_available() -> None:
    from backend.app import create_app

    client = TestClient(create_app())
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/docs").status_code == 200


def test_database_url_falls_back_to_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.config import reset_settings_cache
    from backend.database import get_database_url

    reset_settings_cache()
    monkeypatch.delenv("DATABASE_URL", raising=False)
    url = get_database_url()
    assert "postgresql" in url
    reset_settings_cache()


def test_frontend_app_module_imports() -> None:
    # Import without executing Streamlit UI (guarded by __main__).
    import frontend.app as frontend_app

    assert callable(frontend_app.main)
