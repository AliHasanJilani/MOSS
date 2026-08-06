"""Application settings loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Central configuration for API, Streamlit, and workers."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "Smart Parent School Portal"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    app_debug: bool = False
    api_prefix: str = "/api/v1"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Database (override via DATABASE_URL in .env)
    database_url: str = Field(
        default="postgresql+psycopg://portal_user:change-me@localhost:5432/school_parent_portal",
        description="SQLAlchemy database URL (postgresql+psycopg://...)",
    )
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800
    db_echo: bool = False

    # Security / JWT (used from Phase 2 onward)
    jwt_secret_key: str = Field(
        default="change-me-in-production-use-openssl-rand-hex-32",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    remember_me_expire_days: int = 30
    session_timeout_minutes: int = 60
    bcrypt_rounds: int = 12

    # CORS
    cors_origins: str = "http://localhost:8501,http://127.0.0.1:8501"

    # Paths
    upload_dir: Path = PROJECT_ROOT / "uploads"
    reports_dir: Path = PROJECT_ROOT / "reports"
    log_dir: Path = PROJECT_ROOT / "logs"
    max_upload_size_mb: int = 10
    allowed_upload_extensions: str = "pdf,jpg,jpeg,png,docx"

    # Logging
    log_level: str = "INFO"
    log_json: bool = False

    # Email (Phase 6 stubs)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@schoolportal.local"
    smtp_use_tls: bool = True

    # Twilio (Phase 6 stubs)
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    # Streamlit
    streamlit_server_port: int = 8501
    default_theme: Literal["light", "dark"] = "light"

    @field_validator("upload_dir", "reports_dir", "log_dir", mode="before")
    @classmethod
    def _resolve_path(cls, value: str | Path) -> Path:
        path = Path(value)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [
            item.strip().lower().lstrip(".")
            for item in self.allowed_upload_extensions.split(",")
            if item.strip()
        ]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def ensure_directories(self) -> None:
        """Create runtime directories if missing."""
        for path in (self.upload_dir, self.reports_dir, self.log_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()  # type: ignore[call-arg]


def reset_settings_cache() -> None:
    """Clear settings cache (tests / reload)."""
    get_settings.cache_clear()
