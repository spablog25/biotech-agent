"""
Slice 4 – Trial Importer

Reads data/trials.csv and upserts into db/biotech_agent.db:

- Creates `trials` and `trial_status_history` tables if they do not exist.
- Normalizes tickers (strip + uppercase).
- Compares each CSV row to the existing DB row by trial_id.
- Updates ONLY fields that actually changed (protects manual edits).
- Logs a status history row ONLY when status or last_update changes.

Usage (from project root):
    python -m scripts.import_trials
"""

import csv
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional


def get_paths() -> tuple[Path, Path]:
    """
    Resolve project paths relative to this file.

    Returns:
        (data_dir, db_path)
    """
    project_root = Path(__file__).resolve().parents[1]
    data_dir = project_root / "data"
    db_path = project_root / "db" / "biotech_agent.db"
    return data_dir, db_path


def ensure_tables(conn: sqlite3.Connection) -> None:
    """
    Create trials and trial_status_history tables if they do not exist.
    """
    cur = conn.cursor()

    # Main trials table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS trials (
            trial_id TEXT PRIMARY KEY,
            ticker TEXT NOT NULL,
            phase TEXT,
            title TEXT,
            condition TEXT,
            intervention TEXT,
            status TEXT,
            last_update TEXT,
            source TEXT,
            notes TEXT
        );
        """
    )

    # Index for quick lookup by ticker
    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_trials_ticker
        ON trials (ticker);
        """
    )

    # History table – status evolution over time
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS trial_status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trial_id TEXT NOT NULL,
            status TEXT,
            last_update TEXT,
            recorded_at TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_trial_status_history_trial_id
        ON trial_status_history (trial_id);
        """
    )

    conn.commit()


def normalize_value(value: Optional[str]) -> str:
    """
    Normalize None/blank from CSV/DB into a comparable string.
    """
    if value is None:
        return ""
    return str(value).strip()


def get_existing_trial(conn: sqlite3.Connection, trial_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch an existing trial row as a dict, or None if not found.
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT trial_id, ticker, phase, title, condition, intervention,
               status, last_update, source, notes
        FROM trials
        WHERE trial_id = ?
        """,
        (trial_id,),
    )
    row = cur.fetchone()
    if row is None:
        return None

    cols = [
        "trial_id",
        "ticker",
        "phase",
        "title",
        "condition",
        "intervention",
        "status",
        "last_update",
        "source",
        "notes",
    ]
    return dict(zip(cols, row))


def compute_changes(
    existing: Optional[Dict[str, Any]],
    incoming: Dict[str, str],
) -> Dict[str, str]:
    """
    Given the existing DB row (or None) and the incoming CSV row,
    return a dict of fields that changed and should be updated/inserted.

    Note: trial_id itself is used as the key and is not updated.
    """
    changed: Dict[str, str] = {}

    # Fields we manage in the trials table (excluding trial_id)
    fields = [
        "ticker",
        "phase",
        "title",
        "condition",
        "intervention",
        "status",
        "last_update",
        "source",
        "notes",
    ]

    if existing is None:
        # New trial: all fields are effectively "changed"
        for field in fields:
            changed[field] = incoming.get(field, "")
        return changed

    # Existing trial: only keep fields that actually changed
    for field in fields:
        old_val = normalize_value(existing.get(field))
        new_val = normalize_value(incoming.get(field, ""))
        if old_val != new_val:
            changed[field] = new_val

    return changed


def upsert_trial(
    conn: sqlite3.Connection,
    trial_id: str,
    incoming: Dict[str, str],
) -> None:
    """
    Upsert a single trial based on its trial_id.

    - If no existing row: INSERT with all fields.
    - If existing: UPDATE only changed fields.
    - If status or last_update changed: insert into trial_status_history.
    """
    existing = get_existing_trial(conn, trial_id)
    changes = compute_changes(existing, incoming)

    cur = conn.cursor()

    # Determine if we need to log history (status or last_update changed)
    status_changed = False
    last_update_changed = False

    if existing is None:
        # New row – we treat non-empty status/last_update as "changed"
        new_status = normalize_value(incoming.get("status", ""))
        new_last_update = normalize_value(incoming.get("last_update", ""))
        status_changed = new_status != ""
        last_update_changed = new_last_update != ""
    else:
        old_status = normalize_value(existing.get("status"))
        new_status = normalize_value(incoming.get("status", ""))
        old_last_update = normalize_value(existing.get("last_update"))
        new_last_update = normalize_value(incoming.get("last_update", ""))

        status_changed = old_status != new_status
        last_update_changed = old_last_update != new_last_update

    # INSERT path (brand new trial)
    if existing is None:
        cur.execute(
            """
            INSERT INTO trials (
                trial_id, ticker, phase, title, condition, intervention,
                status, last_update, source, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                trial_id,
                incoming.get("ticker", ""),
                incoming.get("phase", ""),
                incoming.get("title", ""),
                incoming.get("condition", ""),
                incoming.get("intervention", ""),
                incoming.get("status", ""),
                incoming.get("last_update", ""),
                incoming.get("source", ""),
                incoming.get("notes", ""),
            ),
        )

    # UPDATE path (existing trial with some changed fields)
    elif changes:
        set_clauses = []
        params = []

        for field, new_value in changes.items():
            set_clauses.append(f"{field} = ?")
            params.append(new_value)

        params.append(trial_id)

        sql = f"UPDATE trials SET {', '.join(set_clauses)} WHERE trial_id = ?;"
        cur.execute(sql, params)

    # Log history only when status or last_update changed
    if status_changed or last_update_changed:
        recorded_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        cur.execute(
            """
            INSERT INTO trial_status_history (
                trial_id, status, last_update, recorded_at
            ) VALUES (?, ?, ?, ?);
            """,
            (
                trial_id,
                incoming.get("status", ""),
                incoming.get("last_update", ""),
                recorded_at,
            ),
        )


def import_trials() -> None:
    """
    Main entry point for importing trials from CSV into SQLite.
    """
    data_dir, db_path = get_paths()
    csv_path = data_dir / "trials.csv"

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Cannot find trials.csv at: {csv_path}\n"
            "Make sure data/trials.csv exists with the correct header."
        )

    conn = sqlite3.connect(db_path)
    try:
        ensure_tables(conn)

        with csv_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            expected_fields = [
                "trial_id",
                "ticker",
                "phase",
                "title",
                "condition",
                "intervention",
                "status",
                "last_update",
                "source",
                "notes",
            ]
            if reader.fieldnames != expected_fields:
                raise ValueError(
                    f"Unexpected trials.csv header.\n"
                    f"Expected: {expected_fields}\n"
                    f"Found:    {reader.fieldnames}"
                )

            num_rows = 0
            num_inserts = 0
            num_updates = 0
            num_history = 0  # approximate: rows where status/last_update changed

            for row in reader:
                num_rows += 1

                trial_id_raw = row.get("trial_id", "")
                ticker_raw = row.get("ticker", "")

                trial_id = normalize_value(trial_id_raw)
                ticker = normalize_value(ticker_raw).upper()

                # Skip rows without a trial_id or ticker
                if not trial_id or not ticker:
                    continue

                # Rebuild incoming dict with normalized values
                incoming = {
                    "ticker": ticker,
                    "phase": normalize_value(row.get("phase", "")),
                    "title": normalize_value(row.get("title", "")),
                    "condition": normalize_value(row.get("condition", "")),
                    "intervention": normalize_value(row.get("intervention", "")),
                    "status": normalize_value(row.get("status", "")),
                    "last_update": normalize_value(row.get("last_update", "")),
                    "source": normalize_value(row.get("source", "")),
                    "notes": normalize_value(row.get("notes", "")),
                }

                # Snapshot before upsert to detect inserts/updates/history
                existing_before = get_existing_trial(conn, trial_id)
                upsert_trial(conn, trial_id, incoming)
                existing_after = get_existing_trial(conn, trial_id)

                if existing_before is None and existing_after is not None:
                    num_inserts += 1
                elif existing_before is not None and existing_after is not None:
                    # Did any field change?
                    changes = compute_changes(existing_before, incoming)
                    if changes:
                        num_updates += 1

                # Approximate history count by checking if status/last_update changed
                if existing_before is None:
                    if incoming["status"] or incoming["last_update"]:
                        num_history += 1
                else:
                    if (
                        normalize_value(existing_before.get("status"))
                        != incoming["status"]
                        or normalize_value(existing_before.get("last_update"))
                        != incoming["last_update"]
                    ):
                        num_history += 1

        conn.commit()

        print(f"Trials import complete.")
        print(f"  Rows read:         {num_rows}")
        print(f"  New trials:        {num_inserts}")
        print(f"  Updated trials:    {num_updates}")
        print(f"  History entries*:  {num_history}")
        print("(* Approximate; see trial_status_history for exact count.)")

    finally:
        conn.close()


if __name__ == "__main__":
    import_trials()
