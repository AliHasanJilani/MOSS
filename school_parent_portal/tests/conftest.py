"""Pytest configuration for Module 1 database tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(scope="session")
def metadata():
    """Return fully populated SQLAlchemy MetaData."""
    import backend.models  # noqa: F401
    from backend.models import Base

    return Base.metadata
