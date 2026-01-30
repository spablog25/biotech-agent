# scripts/migrations/add_narrative_indexes.py

import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path("db") / "biotech_agent.db"

INDEX_STATEMENTS = [
    # Required
    (
        "idx_narratives_ticker",
        "CREATE INDEX IF NOT EXISTS idx_narratives_ticker "
        "ON narratives(ticker);",
    ),
    # Recommended (safe)
    (
        "idx_narratives_asof",
        "CREATE INDEX IF NOT EXISTS idx_narratives_asof "
        "ON narratives(as_of);",
    ),
    (
        "idx_narratives_catalyst",
        "CREATE INDEX IF NOT EXISTS idx_narratives_catalyst "
        "ON narratives(catalyst_id);",
    ),
    (
        "idx_narr_hist_ticker",
        "CREATE INDEX IF NOT EXISTS idx_narr_hist_ticker "
        "ON narrative_history(ticker);",
    ),
]


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Biotech Agent – Add narrative indexes (Slice 6C-2 migration)"
    )
    p.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database (default: db/biotech_agent.db)",
    )
    return p


def main() -> None:
    args = build_arg_parser().parse_args()

    if not args.db.exists():
        print(f"[ERROR] Database not found at {args.db}")
        return

    conn = sqlite3.connect(str(args.db))
    try:
        cur = conn.cursor()

        print(f"[INFO] Adding narrative indexes (if missing) on {args.db} ...")
        for name, stmt in INDEX_STATEMENTS:
            print(f"  -> Ensuring index {name} exists ...")
            cur.execute(stmt)

        conn.commit()
        print("[OK] Narrative indexes created / verified successfully.")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
