"""Database engine and session management."""

from __future__ import annotations

import os
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any, Optional

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.models.base import Base

DEFAULT_POOL_SIZE = 5
DEFAULT_MAX_OVERFLOW = 10
DEFAULT_POOL_TIMEOUT = 30
DEFAULT_POOL_RECYCLE = 1800


def get_database_url(override: Optional[str] = None) -> str:
    """Resolve DATABASE_URL from argument, environment, or settings.

    Raises:
        RuntimeError: when no database URL is configured.
    """
    if override:
        return override
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    try:
        from backend.config import get_settings

        return get_settings().database_url
    except Exception as exc:  # pragma: no cover - defensive
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and "
            "configure PostgreSQL."
        ) from exc


def _pool_setting(name: str, default: int) -> int:
    env_val = os.getenv(name)
    if env_val is not None:
        return int(env_val)
    try:
        from backend.config import get_settings

        settings = get_settings()
        mapping = {
            "DB_POOL_SIZE": settings.db_pool_size,
            "DB_MAX_OVERFLOW": settings.db_max_overflow,
            "DB_POOL_TIMEOUT": settings.db_pool_timeout,
            "DB_POOL_RECYCLE": settings.db_pool_recycle,
        }
        return mapping.get(name, default)
    except Exception:
        return default


def create_db_engine(
    database_url: Optional[str] = None, *, echo: bool = False
) -> Engine:
    """Create a SQLAlchemy engine tuned for PostgreSQL."""
    url = get_database_url(database_url)
    if not echo:
        echo_env = os.getenv("DB_ECHO")
        if echo_env is not None:
            echo = echo_env.strip().lower() in {"1", "true", "yes", "on"}
        else:
            try:
                from backend.config import get_settings

                echo = get_settings().db_echo
            except Exception:
                echo = False

    connect_args: dict = {}
    if url.startswith("sqlite"):
        # Tests may use SQLite; keep ForeignKey enforcement on.
        connect_args["check_same_thread"] = False

    engine = create_engine(
        url,
        echo=echo,
        future=True,
        pool_pre_ping=True,
        pool_size=_pool_setting("DB_POOL_SIZE", DEFAULT_POOL_SIZE),
        max_overflow=_pool_setting("DB_MAX_OVERFLOW", DEFAULT_MAX_OVERFLOW),
        pool_timeout=_pool_setting("DB_POOL_TIMEOUT", DEFAULT_POOL_TIMEOUT),
        pool_recycle=_pool_setting("DB_POOL_RECYCLE", DEFAULT_POOL_RECYCLE),
        connect_args=connect_args,
    )

    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Build a session factory bound to the given engine."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


# Lazily configured globals — populated via configure_database().
engine: Optional[Engine] = None
SessionLocal: Optional[sessionmaker[Session]] = None


def configure_database(
    database_url: Optional[str] = None, *, echo: bool = False
) -> Engine:
    """Initialize module-level engine and session factory."""
    global engine, SessionLocal
    if engine is not None:
        engine.dispose()
    engine = create_db_engine(database_url, echo=echo)
    SessionLocal = create_session_factory(engine)
    return engine


def get_session() -> Generator[Session, None, None]:
    """FastAPI-style session dependency generator."""
    if SessionLocal is None:
        configure_database()
    assert SessionLocal is not None
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Context manager for scripts and services."""
    if SessionLocal is None:
        configure_database()
    assert SessionLocal is not None
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


__all__ = [
    "Base",
    "SessionLocal",
    "configure_database",
    "create_db_engine",
    "create_session_factory",
    "engine",
    "get_database_url",
    "get_session",
    "session_scope",
]
