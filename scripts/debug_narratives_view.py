"""
Quick debug helper to inspect narratives and narrative_history.

Usage (from project root):
    python -m scripts.debug_narratives_view
"""

import sqlite3
from pathlib import Path


DB_PATH = Path("db/biotech_agent.db")


def main() -> None:
    if not DB_PATH.exists():
        print(f"DB not found at {DB_PATH}")
        return

    conn = sqlite3.connect(str(DB_PATH))
    try:
        conn.row_factory = sqlite3.Row

        print("\n=== narratives ===")
        cur = conn.execute(
            """
            SELECT
                id,
                ticker,
                catalyst_id,
                as_of,
                consensus_view,
                our_view,
                perception_gap,
                confidence_in_gap,
                narrative_type,
                tags,
                last_updated
            FROM narratives
            ORDER BY ticker, as_of, catalyst_id
            """
        )
        rows = cur.fetchall()
        if not rows:
            print("(no rows)")
        else:
            for row in rows:
                print(
                    f"[id={row['id']}] {row['ticker']} | "
                    f"catalyst_id={row['catalyst_id']} | as_of={row['as_of']} | "
                    f"{row['consensus_view']} -> {row['our_view']} | "
                    f"gap={row['perception_gap']} conf={row['confidence_in_gap']} | "
                    f"type={row['narrative_type']} | tags={row['tags']} | "
                    f"last_updated={row['last_updated']}"
                )

        print("\n=== narrative_history ===")
        cur = conn.execute(
            """
            SELECT
                id,
                ticker,
                catalyst_id,
                as_of,
                consensus_view,
                our_view,
                narrative_summary,
                recorded_at
            FROM narrative_history
            ORDER BY id
            """
        )
        hist_rows = cur.fetchall()
        if not hist_rows:
            print("(no history rows)")
        else:
            for row in hist_rows:
                print(
                    f"[id={row['id']}] {row['ticker']} | "
                    f"catalyst_id={row['catalyst_id']} | as_of={row['as_of']} | "
                    f"{row['consensus_view']} -> {row['our_view']} | "
                    f"summary={row['narrative_summary'][:60]}... | "
                    f"recorded_at={row['recorded_at']}"
                )

    finally:
        conn.close()


if __name__ == "__main__":
    main()
