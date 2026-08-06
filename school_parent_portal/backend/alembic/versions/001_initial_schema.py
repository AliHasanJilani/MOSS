"""Initial schema for Smart Parent School Portal.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-08-05

Creates the full multi-tenant PostgreSQL schema (68 tables) from SQLAlchemy
metadata, including enums (as VARCHAR + CHECK via SQLAlchemy Enum native_enum=False),
constraints, indexes, and deferred foreign keys.
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all application tables in FK-safe dependency order."""
    # Import inside upgrade so Alembic env path resolution is already done.
    import backend.models  # noqa: F401
    from backend.models import Base

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Drop all application tables in reverse dependency order."""
    import backend.models  # noqa: F401
    from backend.models import Base

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
