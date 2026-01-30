"""init_db.py

Initialize the SQLite database for the Biotech Analytics Agent.

Run once (or occasionally) with:
    python -m scripts.init_db

This will create:
- db/biotech_agent.db
- companies
- financial_snapshots

Later we'll add catalysts/trials tables in separate patches.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from datetime import datetime

from utils.config import get_project_root
from utils.logging_utils import get_logger

logger = get_logger(__name__)


def get_db_path() -> Path:
    project_root = get_project_root()
    db_dir = project_root / "db"
    db_dir.mkdir(parents=True, exist_ok=True)
    return db_dir / "biotech_agent.db"


def init_db() -> None:
    db_path = get_db_path()
    logger.info(f"Initializing SQLite DB at: {db_path}")

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()

        # Core companies table (fairly static metadata)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS companies (
                ticker TEXT PRIMARY KEY,
                name TEXT,
                platform TEXT,
                category TEXT,
                notes TEXT,
                first_seen TEXT,
                last_updated TEXT
            );
            """
        )

        # Financial snapshots: one row per run per ticker
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS financial_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                as_of TEXT NOT NULL,
                ticker TEXT NOT NULL,
                price REAL,
                market_cap REAL,
                volume REAL,
                fifty_two_week_high REAL,
                fifty_two_week_low REAL,
                currency TEXT,
                source TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ticker) REFERENCES companies (ticker)
            );
            """
        )

        conn.commit()
        logger.info("Database schema created / verified successfully.")
    finally:
        conn.close()
        logger.info("SQLite connection closed.")


def main() -> None:
    logger.info("Running init_db...")
    init_db()
    logger.info("init_db complete.")


if __name__ == "__main__":
    main()
