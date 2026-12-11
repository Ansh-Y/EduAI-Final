"""Non-destructive database migration script for EduAI.

Usage:
    PYTHONPATH=backend backend/venv/bin/python backend/migrations/migrate.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import engine, ensure_schema_migrations


def main() -> None:
    applied = ensure_schema_migrations(engine)
    if applied:
        print("Applied additive migrations:", ", ".join(applied))
    else:
        print("Schema already up to date (all tables and additive columns verified).")


if __name__ == "__main__":
    main()
