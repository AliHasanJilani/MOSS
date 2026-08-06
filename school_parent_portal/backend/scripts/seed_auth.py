"""CLI: seed roles and demo users.

Usage (from project root, with DATABASE_URL set):
    python -m backend.scripts.seed_auth
"""

from __future__ import annotations

import sys

from backend.database import configure_database, session_scope
from backend.services.seed import DEFAULT_PASSWORD, run_seed
from backend.utils.logging import get_logger, setup_logging


def main() -> int:
    setup_logging()
    logger = get_logger("seed")
    configure_database()
    with session_scope() as session:
        users = run_seed(session)
        logger.info("Seeded %s users (password=%s)", len(users), DEFAULT_PASSWORD)
        for email in users:
            logger.info("  - %s", email)
    return 0


if __name__ == "__main__":
    sys.exit(main())
