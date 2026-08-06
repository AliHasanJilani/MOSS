"""Application logging setup."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any


class JsonFormatter(logging.Formatter):
    """Minimal JSON log formatter for production aggregation."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        for key in ("request_id", "user_id", "school_id"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, ensure_ascii=True)


def setup_logging(
    *,
    level: str = "INFO",
    log_dir: Path | None = None,
    json_logs: bool = False,
    app_name: str = "school_parent_portal",
    force: bool = False,
) -> logging.Logger:
    """Configure root + app loggers once; safe to call repeatedly.

    Pass force=True in tests to reconfigure handlers.
    """
    root = logging.getLogger()
    if getattr(root, "_portal_configured", False) and not force:
        return logging.getLogger(app_name)

    if force:
        for handler in list(root.handlers):
            root.removeHandler(handler)
            handler.close()
        root._portal_configured = False  # type: ignore[attr-defined]

    numeric_level = getattr(logging, level.upper(), logging.INFO)
    root.setLevel(numeric_level)

    formatter: logging.Formatter
    if json_logs:
        formatter = JsonFormatter()
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    console.setLevel(numeric_level)
    root.addHandler(console)

    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / "app.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(numeric_level)
        root.addHandler(file_handler)

    # Quiet noisy libraries in development
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if numeric_level <= logging.DEBUG else logging.WARNING
    )

    root._portal_configured = True  # type: ignore[attr-defined]
    logger = logging.getLogger(app_name)
    logger.debug("Logging configured (level=%s, json=%s)", level, json_logs)
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a named logger under the app namespace."""
    if name:
        return logging.getLogger(f"school_parent_portal.{name}")
    return logging.getLogger("school_parent_portal")
