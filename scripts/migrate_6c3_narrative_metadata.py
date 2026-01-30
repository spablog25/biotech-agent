"""
Migration for Slice 6C-3 – Narrative Intelligence Prep

This script:
- Creates narrative_tags (canonical tag storage).
- Creates narrative_suggestions (schema-only, for future LLM usage).

It is safe to run multiple times (uses CREATE TABLE IF NOT EXISTS).
It does NOT modify existing data or drop any columns/tables.
"""

import sqlite3
from pathlib import Path

DB_PATH = Path("db/biotech_agent.db")


DDL_NARRATIVE_TAGS = """
CREATE TABLE IF NOT EXISTS narrative_tags (
    narrative_id INTEGER NOT NULL,
    tag          TEXT    NOT NULL,
    PRIMARY KEY (narrative_id, tag),
    FOREIGN KEY (narrative_id) REFERENCES narratives(id) ON DELETE CASCADE
);
"""


DDL_NARRATIVE_SUGGESTIONS = """
CREATE TABLE IF NOT EXISTS narrative_suggestions (
    id              INTEGER PRIMARY KEY,
    narrative_id    INTEGER NOT NULL,
    suggestion_type TEXT    NOT NULL,   -- e.g. IMPROVE_WHY_IT_MATTERS, ADD_TAGS, CHECK_TYPE
    payload_json    TEXT    NOT NULL,   -- freeform JSON for future LLM output
    status          TEXT    NOT NULL DEFAULT 'PENDING', -- PENDING / ACCEPTED / REJECTED
    created_at      TEXT    NOT NULL,   -- local system time, ISO8601
    updated_at      TEXT    NOT NULL,
    FOREIGN KEY (narrative_id) REFERENCES narratives(id) ON DELETE CASCADE
);
"""


def main() -> None:
    print("=== Slice 6C-3 Migration – Narrative Metadata Tables ===")
    print(f"Using DB: {DB_PATH} (exists={DB_PATH.exists()})")

    if not DB_PATH.exists():
        raise SystemExit("ERROR: Database file not found. Check DB_PATH.")

    con = sqlite3.connect(DB_PATH)
    try:
        # Ensure foreign key behavior is active
        con.execute("PRAGMA foreign_keys = ON;")

        # Create narrative_tags
        print("\nCreating narrative_tags (if missing)...")
        con.execute(DDL_NARRATIVE_TAGS)
        print("  OK")

        # Create narrative_suggestions
        print("\nCreating narrative_suggestions (if missing)...")
        con.execute(DDL_NARRATIVE_SUGGESTIONS)
        print("  OK")

        con.commit()
        print("\nMigration completed successfully.")

    finally:
        con.close()
        print("Connection closed.")


if __name__ == "__main__":
    main()
