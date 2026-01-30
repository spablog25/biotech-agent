"""
Slice 4 – Trial Viewer

Tiny helper script to inspect trials and their status history.

Usage (from project root):

    # View all trials for a ticker
    python -m scripts.view_trials --ticker VRTX

    # View a single trial by trial_id
    python -m scripts.view_trials --trial-id NCT01234567
"""

import argparse
import sqlite3
from pathlib import Path
from typing import Optional, Iterable, Tuple


def get_db_path() -> Path:
    """
    Resolve the SQLite DB path relative to this file.
    """
    project_root = Path(__file__).resolve().parents[1]
    return project_root / "db" / "biotech_agent.db"


def connect_db() -> sqlite3.Connection:
    """
    Open a connection to the biotech_agent.db database.
    """
    db_path = get_db_path()
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at: {db_path}")
    return sqlite3.connect(db_path)


def fetch_trials_by_ticker(conn: sqlite3.Connection, ticker: str) -> Iterable[Tuple]:
    """
    Fetch all trials for a given ticker.
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT trial_id, ticker, phase, title, status, last_update
        FROM trials
        WHERE ticker = ?
        ORDER BY trial_id;
        """,
        (ticker.upper().strip(),),
    )
    return cur.fetchall()


def fetch_trial_by_id(conn: sqlite3.Connection, trial_id: str) -> Iterable[Tuple]:
    """
    Fetch a single trial by trial_id.
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT trial_id, ticker, phase, title, status, last_update
        FROM trials
        WHERE trial_id = ?
        """,
        (trial_id.strip(),),
    )
    return cur.fetchall()


def fetch_history(conn: sqlite3.Connection, trial_id: str) -> Iterable[Tuple]:
    """
    Fetch recent status history entries for a trial.
    """
    cur = conn.cursor()
    cur.execute(
        """
        SELECT status, last_update, recorded_at
        FROM trial_status_history
        WHERE trial_id = ?
        ORDER BY recorded_at DESC
        LIMIT 5;
        """,
        (trial_id.strip(),),
    )
    return cur.fetchall()


def print_trials(rows: Iterable[Tuple], conn: sqlite3.Connection) -> None:
    """
    Pretty-print trials and their recent history to the console.
    """
    rows = list(rows)
    if not rows:
        print("No matching trials found.")
        return

    print("-" * 100)
    print(
        f"{'trial_id':<15} {'ticker':<8} {'phase':<8} {'status':<15} {'last_update':<20} title"
    )
    print("-" * 100)

    for trial_id, ticker, phase, title, status, last_update in rows:
        print(
            f"{(trial_id or ''):<15} "
            f"{(ticker or ''):<8} "
            f"{(phase or ''):<8} "
            f"{(status or ''):<15} "
            f"{(last_update or ''):<20} "
            f"{(title or '')}"
        )

        # Show recent history beneath each trial
        history_rows = list(fetch_history(conn, trial_id))
        if history_rows:
            print("    History:")
            for h_status, h_last_update, recorded_at in history_rows:
                print(
                    f"      - [{recorded_at}] status='{h_status or ''}', last_update='{h_last_update or ''}'"
                )

        print("-" * 100)


def parse_args() -> argparse.Namespace:
    """
    Parse CLI arguments for the viewer script.
    """
    parser = argparse.ArgumentParser(
        description="View trials and their status history."
    )
    parser.add_argument(
        "--ticker",
        help="Filter by ticker symbol (e.g., VRTX).",
    )
    parser.add_argument(
        "--trial-id",
        help="Filter by trial_id (e.g., NCT01234567).",
    )

    args = parser.parse_args()

    if not args.ticker and not args.trial_id:
        parser.error("You must provide either --ticker or --trial-id")

    if args.ticker and args.trial_id:
        parser.error("Please provide only one of --ticker or --trial-id")

    return args


def main() -> None:
    args = parse_args()
    conn = connect_db()
    try:
        if args.ticker:
            rows = fetch_trials_by_ticker(conn, args.ticker)
        else:
            rows = fetch_trial_by_id(conn, args.trial_id)

        print_trials(rows, conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
