"""
view_narratives.py

Simple CLI viewer for the narratives / narrative_history tables.

Examples (run from project root):

    # View current narratives for a ticker
    python -m scripts.view_narratives --ticker ABC

    # View current narratives for a catalyst
    python -m scripts.view_narratives --catalyst-id CAT123

    # Narrow to a specific ticker + catalyst combo
    python -m scripts.view_narratives --ticker ABC --catalyst-id CAT123

    # Show history (time-series) for a ticker
    python -m scripts.view_narratives --ticker ABC --show-history
"""

import argparse
import sqlite3
from pathlib import Path
from typing import Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="View public vs internal narratives from SQLite."
    )
    parser.add_argument(
        "--db",
        default="db/biotech_agent.db",
        help="Path to SQLite DB (default: db/biotech_agent.db)",
    )
    parser.add_argument(
        "--ticker",
        help="Filter by ticker (e.g., ABC)",
    )
    parser.add_argument(
        "--catalyst-id",
        help="Filter by catalyst_id (e.g., CAT123)",
    )
    parser.add_argument(
        "--show-history",
        action="store_true",
        help="Also show narrative_history time series.",
    )
    return parser.parse_args()


def connect_db(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def build_where_clause(
    ticker: Optional[str], catalyst_id: Optional[str]
) -> tuple[str, list]:
    """
    Build the WHERE clause and parameters for narratives queries.

    Rules:
      - If both ticker and catalyst_id are provided, filter on both.
      - If only ticker is provided, filter by ticker.
      - If only catalyst_id is provided, filter by catalyst_id.
    """
    conditions = []
    params: list = []

    if ticker:
        conditions.append("ticker = ?")
        params.append(ticker.upper().strip())

    if catalyst_id:
        conditions.append("(catalyst_id = ?)")
        params.append(catalyst_id.strip())

    if not conditions:
        # Should not happen; we check in main
        return "1=1", []

    where_clause = " AND ".join(conditions)
    return where_clause, params


def print_header(title: str) -> None:
    print()
    print(title)
    print("-" * len(title))


def view_current(conn: sqlite3.Connection, ticker: str | None, catalyst_id: str | None) -> int:
    """
    View current narratives from narratives table.

    Returns the number of rows printed.
    """
    where_clause, params = build_where_clause(ticker, catalyst_id)
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT
            ticker,
            catalyst_id,
            as_of,
            consensus_view,
            our_view,
            perception_gap,
            confidence_in_gap,
            narrative_summary,
            source_notes,
            last_updated
        FROM narratives
        WHERE {where_clause}
        ORDER BY as_of DESC, ticker, catalyst_id
        """,
        params,
    )
    rows = cur.fetchall()
    if not rows:
        # Friendly message depending on filters
        if ticker and catalyst_id:
            print(
                f"No entries found for ticker '{ticker.upper()}' "
                f"and catalyst_id '{catalyst_id}'."
            )
        elif ticker:
            print(f"No entries found for ticker '{ticker.upper()}'.")
        else:
            print(f"No entries found for catalyst_id '{catalyst_id}'.")
        return 0

    print_header("Current narratives")
    for row in rows:
        print(f"{row['ticker']} / {row['catalyst_id'] or '(no catalyst id)'}")
        print(f"  as_of:           {row['as_of']}")
        print(
            f"  consensus / our: {row['consensus_view']}  /  {row['our_view']}  "
            f"(gap={row['perception_gap']:+.1f}, conf={row['confidence_in_gap']})"
        )
        print(f"  last_updated:    {row['last_updated']}")
        if row["narrative_summary"]:
            print(f"  summary:         {row['narrative_summary']}")
        if row["source_notes"]:
            print(f"  sources:         {row['source_notes']}")
        print()

    return len(rows)


def view_history(conn: sqlite3.Connection, ticker: str | None, catalyst_id: str | None) -> int:
    """
    View narrative history time series for the given filter.

    Returns the number of rows printed.
    """
    where_clause, params = build_where_clause(ticker, catalyst_id)
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT
            ticker,
            catalyst_id,
            as_of,
            consensus_view,
            our_view,
            perception_gap,
            confidence_in_gap,
            narrative_summary,
            source_notes,
            recorded_at
        FROM narrative_history
        WHERE {where_clause}
        ORDER BY ticker, catalyst_id, recorded_at
        """,
        params,
    )
    rows = cur.fetchall()
    if not rows:
        # Friendly message depending on filters
        if ticker and catalyst_id:
            print(
                f"No history entries found for ticker '{ticker.upper()}' "
                f"and catalyst_id '{catalyst_id}'."
            )
        elif ticker:
            print(f"No history entries found for ticker '{ticker.upper()}'.")
        else:
            print(f"No history entries found for catalyst_id '{catalyst_id}'.")
        return 0

    print_header("Narrative history")
    for row in rows:
        print(f"{row['ticker']} / {row['catalyst_id'] or '(no catalyst id)'}")
        print(f"  as_of:      {row['as_of']}")
        print(
            f"  consensus:  {row['consensus_view']} | "
            f"our: {row['our_view']} "
            f"(gap={row['perception_gap']:+.1f}, conf={row['confidence_in_gap']})"
        )
        if row["narrative_summary"]:
            print(f"  summary:    {row['narrative_summary']}")
        if row["source_notes"]:
            print(f"  sources:    {row['source_notes']}")
        print(f"  recorded_at:{row['recorded_at']}")
        print()

    return len(rows)


def main() -> None:
    args = parse_args()
    if not args.ticker and not args.catalyst_id:
        print(
            "You must provide at least one of --ticker or --catalyst-id.\n\n"
            "Examples:\n"
            "  python -m scripts.view_narratives --ticker ABC\n"
            "  python -m scripts.view_narratives --catalyst-id CAT123\n"
            "  python -m scripts.view_narratives --ticker ABC --catalyst-id CAT123\n"
        )
        return

    db_path = Path(args.db)
    if not db_path.exists():
        print(f"DB not found: {db_path}")
        return

    conn = connect_db(db_path)
    try:
        printed = view_current(conn, args.ticker, args.catalyst_id)
        if args.show_history:
            view_history(conn, args.ticker, args.catalyst_id)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
