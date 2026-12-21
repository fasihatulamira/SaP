"""Apply core tables to the configured PostgreSQL database (one-time / upgrade).

Run from the repository root:

    python scripts/init_schema.py
"""
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

import database  # noqa: E402  — after dotenv and sys.path


def main():
    try:
        database.ensure_core_tables()
    except Exception as exc:
        logger.error("Schema apply failed: %s", exc)
        logger.error(
            "Check DATABASE_URL or SUPABASE_DB_URL "
            "(append ?sslmode=require for Supabase)."
        )
        sys.exit(1)
    logger.info("Schema OK.")


if __name__ == "__main__":
    main()
