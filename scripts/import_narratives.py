"""
scripts/import_narratives.py

Slice 6C-1: Narrative System v2 (Schema + Importer Only)
Slice 6C-3: Narrative Metadata Enforcement (Types, Why-It-Matters, Tags)

Responsibilities:
- Ensure narratives and narrative_history tables exist and are upgraded
  to the richer v2 schema (additive changes only).
- Import data from a CSV into narratives.
- Maintain backward compatibility with:
    * Existing scoring engine (v1.1)
    * Existing pipeline (python -m scripts.run_pipeline)
- Append full snapshots to narrative_history on insert or change.
- Enforce narrative_type enum, why_it_matters quality warnings,
  and canonical tag handling via narrative_tags.

Non-responsibilities (MUST NOT do):
- No scoring formula/weight changes.
- No trial schema changes.
- No orchestration/run_pipeline changes.
- No new external data sources.
- No UI/HTML/dashboard changes.
- No LLM logic.

Usage:
    python -m scripts.import_narratives --csv data/narratives.csv --db db/biotech_agent.db
"""

import argparse
import csv
import re
import sqlite3
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

# Allowed enum values for consensus_view and our_view.
ALLOWED_VIEWS = {
    "VERY_NEGATIVE",
    "NEGATIVE",
    "MIXED",
    "POSITIVE",
    "EUPHORIC",
}

# Allowed enum values for narrative_type (Slice 6C-3, Master Chat).
ALLOWED_NARRATIVE_TYPES = {
    "CORE_THESIS",
    "PIPELINE_UPDATE",
    "RISK_FLAG",
    "STREET_VIEW",
    "VALUATION_NOTE",
    "EXECUTION_CHECKIN",
    "STRATEGY_NOTE",
    "UNKNOWN",  # legacy only – not allowed for normal new imports
}

# Placeholder / weak why_it_matters markers (lowercased).
PLACEHOLDER_VALUES = {
    "tbd",
    "todo",
    "n/a",
    "na",
    "see above",
    "-",
    "placeholder",
}

# Tags must be lowercase snake_case.
TAG_PATTERN = re.compile(r"^[a-z0-9_]+$")


def classify_why_it_matters(value: Optional[str]) -> str:
    """
    Classify why_it_matters into:
    - 'MISSING' (None or whitespace)
    - 'WEAK'    (placeholder or < 40 chars)
    - 'OK'      (everything else)
    """
    if value is None:
        return "MISSING"
    s = value.strip()
    if not s:
        return "MISSING"
    if s.lower() in PLACEHOLDER_VALUES:
        return "WEAK"
    if len(s) < 40:
        return "WEAK"
    return "OK"


def normalize_ticker(raw: str) -> str:
    """
    Normalize ticker strings.

    - Strip whitespace.
    - Uppercase.
    - Raise ValueError if empty after stripping.
    """
    if raw is None:
        raise ValueError("ticker is required but missing")
    ticker = raw.strip().upper()
    if not ticker:
        raise ValueError("ticker is required but blank")
    return ticker


def normalize_as_of(raw: str) -> str:
    """
    Normalize the as_of date into YYYY-MM-DD.

    Accepted input formats (examples):
    - 2025-11-28
    - 2025/11/28
    - 11/28/2025
    - 11/28/25

    If parsing fails, raise ValueError with a helpful message.
    """
    if raw is None:
        raise ValueError("as_of is required but missing")
    text = raw.strip()
    if not text:
        raise ValueError("as_of is required but blank")

    # Try a few common formats.
    candidates = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%m/%d/%Y",
        "%m/%d/%y",
    ]
    last_error = None
    for fmt in candidates:
        try:
            dt = datetime.strptime(text, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError as e:
            last_error = e

    raise ValueError(f"Could not parse as_of date '{raw}': {last_error}")


def normalize_view(raw: str, field_name: str) -> str:
    """
    Normalize consensus_view and our_view.

    - Strip, uppercase.
    - Must be in ALLOWED_VIEWS.
    - Raise ValueError if invalid.
    """
    if raw is None:
        raise ValueError(f"{field_name} is required but missing")
    value = raw.strip().upper()
    if value not in ALLOWED_VIEWS:
        raise ValueError(
            f"{field_name}='{raw}' is not valid. "
            f"Allowed values: {', '.join(sorted(ALLOWED_VIEWS))}"
        )
    return value


def parse_float(raw: Optional[str], default: float = 0.0) -> float:
    """
    Parse a float from raw string.

    - If raw is None or blank, return default.
    - If conversion fails, also return default.
    """
    if raw is None:
        return default
    text = raw.strip()
    if not text:
        return default
    try:
        return float(text)
    except ValueError:
        return default


def parse_int(raw: Optional[str], default: int = 1) -> int:
    """
    Parse an integer from raw string.

    Design choice for Slice 6C-1:
    - confidence_in_gap defaults to 1 if missing/invalid (low confidence).

    This is conservative and keeps scoring behavior stable vs. older data.
    """
    if raw is None:
        return default
    text = raw.strip()
    if not text:
        return default
    try:
        return int(text)
    except ValueError:
        return default


def ensure_table_columns(conn: sqlite3.Connection, table: str, new_columns: Dict[str, str]) -> None:
    """
    Ensure that each column in new_columns exists on the given table.

    new_columns: mapping {column_name: "SQL_TYPE [DEFAULT ...]"}

    For existing tables, we only ADD columns (ALTER TABLE).
    We never drop or change existing ones to avoid destructive migrations.
    """
    cur = conn.execute(f"PRAGMA table_info({table})")
    existing_cols = {row[1] for row in cur.fetchall()}  # row[1] = column name

    for col_name, col_def in new_columns.items():
        if col_name not in existing_cols:
            # Example col_def: "TEXT", "TEXT DEFAULT (CURRENT_TIMESTAMP)"
            sql = f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"
            print(f"[schema] {table}: adding missing column {col_name} ({col_def})")
            conn.execute(sql)


def ensure_schema(conn: sqlite3.Connection) -> None:
    """
    Ensure narratives and narrative_history tables exist and match the v2 schema.

    - Create tables if they don't exist.
    - Add new columns if they exist but are missing fields.
    - Create UNIQUE index for (ticker, catalyst_id, as_of) on narratives.
    """
    # 1) Ensure narratives exists.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS narratives (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker              TEXT NOT NULL,
            catalyst_id         TEXT,
            as_of               TEXT NOT NULL,

            consensus_view      TEXT NOT NULL,
            our_view            TEXT NOT NULL,
            confidence_in_gap   INTEGER,
            perception_gap      REAL,

            narrative_summary   TEXT NOT NULL,
            sentiment_raw_text  TEXT,
            narrative_type      TEXT,
            why_it_matters      TEXT,
            confidence_reason   TEXT,

            source_notes        TEXT,
            source_links        TEXT,
            tags                TEXT,

            last_updated        TEXT DEFAULT (CURRENT_TIMESTAMP)
        )
        """
    )

    # 2) Add any missing columns to narratives (for upgrades).
    narratives_new_cols = {
        # Only columns that might be missing in older versions.
        "sentiment_raw_text": "TEXT",
        "narrative_type": "TEXT",
        "why_it_matters": "TEXT",
        "confidence_reason": "TEXT",
        "source_links": "TEXT",
        "tags": "TEXT",
        "last_updated": "TEXT DEFAULT (CURRENT_TIMESTAMP)",
    }
    ensure_table_columns(conn, "narratives", narratives_new_cols)

    # 3) Ensure unique index exists on (ticker, catalyst_id, as_of).
    conn.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_narratives_ticker_catalyst_asof
        ON narratives (ticker, catalyst_id, as_of)
        """
    )

    # 4) Ensure narrative_history exists.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS narrative_history (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker              TEXT NOT NULL,
            catalyst_id         TEXT,
            as_of               TEXT NOT NULL,

            consensus_view      TEXT,
            our_view            TEXT,
            confidence_in_gap   INTEGER,
            perception_gap      REAL,

            narrative_summary   TEXT,
            sentiment_raw_text  TEXT,
            narrative_type      TEXT,
            why_it_matters      TEXT,
            confidence_reason   TEXT,

            source_notes        TEXT,
            source_links        TEXT,
            tags                TEXT,

            recorded_at         TEXT DEFAULT (CURRENT_TIMESTAMP)
        )
        """
    )

    # 5) Add any missing columns to narrative_history (for upgrades).
    history_new_cols = {
        "sentiment_raw_text": "TEXT",
        "narrative_type": "TEXT",
        "why_it_matters": "TEXT",
        "confidence_reason": "TEXT",
        "source_links": "TEXT",
        "tags": "TEXT",
        "recorded_at": "TEXT DEFAULT (CURRENT_TIMESTAMP)",
    }
    ensure_table_columns(conn, "narrative_history", history_new_cols)


def row_has_changes(existing: sqlite3.Row, new_values: Dict[str, Any]) -> bool:
    """
    Compare existing row with new_values for a subset of fields.

    We only care about fields that are narrative-relevant:
    - consensus_view, our_view, confidence_in_gap, perception_gap,
      narrative_summary, sentiment_raw_text, narrative_type,
      why_it_matters, confidence_reason, source_notes, source_links, tags.
    """
    fields_to_check = [
        "consensus_view",
        "our_view",
        "confidence_in_gap",
        "perception_gap",
        "narrative_summary",
        "sentiment_raw_text",
        "narrative_type",
        "why_it_matters",
        "confidence_reason",
        "source_notes",
        "source_links",
        "tags",
    ]
    for field in fields_to_check:
        # sqlite3.Row behaves like a dict (column_name → value).
        if existing[field] != new_values.get(field):
            return True
    return False


def insert_history_snapshot(conn: sqlite3.Connection, values: Dict[str, Any]) -> None:
    """
    Insert a full snapshot into narrative_history.

    values should contain all narrative fields except id.
    We explicitly set recorded_at to satisfy NOT NULL constraints
    in existing databases that may not have a DEFAULT for recorded_at.
    """
    cols = [
        "ticker",
        "catalyst_id",
        "as_of",
        "consensus_view",
        "our_view",
        "confidence_in_gap",
        "perception_gap",
        "narrative_summary",
        "sentiment_raw_text",
        "narrative_type",
        "why_it_matters",
        "confidence_reason",
        "source_notes",
        "source_links",
        "tags",
        "recorded_at",
    ]
    placeholders = ", ".join(["?"] * len(cols))
    sql = f"""
        INSERT INTO narrative_history (
            {", ".join(cols)}
        ) VALUES ({placeholders})
    """
    # Everything except recorded_at
    params = [values.get(c) for c in cols[:-1]]
    # recorded_at: use a current timestamp
    params.append(datetime.now().isoformat(timespec="seconds"))
    conn.execute(sql, params)


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    """Return True if the given table exists in the database."""
    cur = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    )
    return cur.fetchone() is not None


def normalize_tag(raw: str) -> Optional[str]:
    """
    Normalize a raw tag string to lowercase snake_case and validate.

    Returns:
        - normalized tag string, or
        - None if invalid/empty.
    """
    if raw is None:
        return None
    s = raw.strip().lower()
    if not s:
        return None
    s = s.replace("-", "_").replace(" ", "_")
    if not TAG_PATTERN.match(s):
        return None
    return s


def update_narrative_tags(conn: sqlite3.Connection, narrative_id: int, raw_tags: Optional[str]) -> None:
    """
    Canonical tag handling for narratives.

    - If narrative_tags table is missing, this is a no-op (safety).
    - Parse raw comma-separated tags string.
    - Normalize and validate tags.
    - Delete existing tags for this narrative.
    - Insert the new, deduped set into narrative_tags.
    """
    if not table_exists(conn, "narrative_tags"):
        # Migration might not have been run; fail-safe no-op.
        return

    tags_set = set()
    if raw_tags:
        for part in raw_tags.split(","):
            norm = normalize_tag(part)
            if norm is None:
                print(f"[import][tags] skipping invalid tag '{part}' for narrative_id={narrative_id}")
                continue
            tags_set.add(norm)

    cur = conn.cursor()
    # Replace existing tags with the new set.
    cur.execute("DELETE FROM narrative_tags WHERE narrative_id = ?", (narrative_id,))
    for tag in tags_set:
        cur.execute(
            "INSERT OR IGNORE INTO narrative_tags (narrative_id, tag) VALUES (?, ?)",
            (narrative_id, tag),
        )


def upsert_narrative_row(conn: sqlite3.Connection, values: Dict[str, Any]) -> None:
    """
    Insert or update a row in narratives and write to narrative_history when needed.

    Upsert logic:
    - Lookup existing by (ticker, catalyst_id, as_of).
    - If not found:
        * INSERT into narratives.
        * INSERT snapshot into narrative_history.
    - If found:
        * If anything relevant changed:
            - UPDATE narratives.
            - INSERT snapshot into narrative_history.
        * If nothing changed:
            - Do nothing (no new history row).
    """
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    ticker = values["ticker"]
    catalyst_id = values.get("catalyst_id")
    as_of = values["as_of"]

    # Treat empty string catalyst_id as NULL for uniqueness consistency.
    if catalyst_id is not None and catalyst_id.strip() == "":
        catalyst_id = None
        values["catalyst_id"] = None

    # Find existing row using ticker, catalyst_id, as_of.
    existing = cur.execute(
        """
        SELECT
            id,
            ticker,
            catalyst_id,
            as_of,
            consensus_view,
            our_view,
            confidence_in_gap,
            perception_gap,
            narrative_summary,
            sentiment_raw_text,
            narrative_type,
            why_it_matters,
            confidence_reason,
            source_notes,
            source_links,
            tags
        FROM narratives
        WHERE ticker = ?
          AND (catalyst_id IS ? OR (? IS NULL AND catalyst_id IS NULL))
          AND as_of = ?
        """,
        (ticker, catalyst_id, catalyst_id, as_of),
    ).fetchone()

    if existing is None:
        # Insert new row.
        insert_cols = [
            "ticker",
            "catalyst_id",
            "as_of",
            "consensus_view",
            "our_view",
            "confidence_in_gap",
            "perception_gap",
            "narrative_summary",
            "sentiment_raw_text",
            "narrative_type",
            "why_it_matters",
            "confidence_reason",
            "source_notes",
            "source_links",
            "tags",
            "last_updated",
        ]
        placeholders = ", ".join(["?"] * len(insert_cols))
        sql = f"""
            INSERT INTO narratives (
                {", ".join(insert_cols)}
            ) VALUES ({placeholders})
        """
        # Use a current timestamp for last_updated to satisfy NOT NULL constraints
        params = [values.get(c) for c in insert_cols[:-1]]
        params.append(datetime.now().isoformat(timespec="seconds"))
        cur.execute(sql, params)
        narrative_id = cur.lastrowid

        # History snapshot for new insert.
        insert_history_snapshot(conn, values)
        # Canonical tags.
        update_narrative_tags(conn, narrative_id, values.get("tags"))
        print(f"[import] inserted new narrative: ticker={ticker}, catalyst_id={catalyst_id}, as_of={as_of}")

    else:
        # Existing row: check for changes.
        if not row_has_changes(existing, values):
            # Nothing changed; skip.
            print(f"[import] unchanged narrative (skipped): ticker={ticker}, catalyst_id={catalyst_id}, as_of={as_of}")
            return

        # Something changed; update the current row.
        update_cols = [
            "consensus_view",
            "our_view",
            "confidence_in_gap",
            "perception_gap",
            "narrative_summary",
            "sentiment_raw_text",
            "narrative_type",
            "why_it_matters",
            "confidence_reason",
            "source_notes",
            "source_links",
            "tags",
            "last_updated",
        ]
        set_clause = ", ".join(f"{col} = ?" for col in update_cols)
        sql = f"""
            UPDATE narratives
            SET {set_clause}
            WHERE id = ?
        """
        params = [values.get(c) for c in update_cols[:-1]]  # exclude last_updated for now
        params.append(datetime.now().isoformat(timespec="seconds"))
        params.append(existing["id"])
        cur.execute(sql, params)

        # New history snapshot after the update.
        insert_history_snapshot(conn, values)
        # Canonical tags.
        update_narrative_tags(conn, existing["id"], values.get("tags"))
        print(f"[import] updated narrative: ticker={ticker}, catalyst_id={catalyst_id}, as_of={as_of}")


def import_csv(csv_path: Path, db_path: Path) -> None:
    """
    Main import routine:
    - Open database, ensure schema.
    - Read CSV rows.
    - Normalize + validate.
    - Enforce narrative_type rules and why_it_matters warnings.
    - Upsert narratives and write history snapshots + tags.
    """
    if not csv_path.exists():
        raise SystemExit(f"CSV file not found: {csv_path}")

    conn = sqlite3.connect(str(db_path))
    try:
        ensure_schema(conn)

        # Track rows that fail narrative_type validation.
        type_error_rows = 0

        with csv_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            # Basic header check: we require at least these core fields.
            required_columns = ["ticker", "as_of", "consensus_view", "our_view", "narrative_summary"]
            missing_required = [c for c in required_columns if c not in reader.fieldnames]
            if missing_required:
                raise SystemExit(
                    f"CSV is missing required columns: {', '.join(missing_required)}. "
                    f"Present columns: {reader.fieldnames}"
                )

            row_count = 0
            for raw_row in reader:
                row_count += 1

                # Skip completely empty rows (all fields blank/None).
                if all((v is None or str(v).strip() == "") for v in raw_row.values()):
                    print(f"[import] skipping empty CSV row {row_count}")
                    continue

                try:
                    values: Dict[str, Any] = {}

                    # Core fields.
                    values["ticker"] = normalize_ticker(raw_row.get("ticker"))
                    values["catalyst_id"] = (raw_row.get("catalyst_id") or "").strip() or None
                    values["as_of"] = normalize_as_of(raw_row.get("as_of"))
                    values["consensus_view"] = normalize_view(raw_row.get("consensus_view"), "consensus_view")
                    values["our_view"] = normalize_view(raw_row.get("our_view"), "our_view")
                    values["perception_gap"] = parse_float(raw_row.get("perception_gap"), default=0.0)
                    values["confidence_in_gap"] = parse_int(raw_row.get("confidence_in_gap"), default=1)
                    narrative_summary = raw_row.get("narrative_summary")
                    if narrative_summary is None or not narrative_summary.strip():
                        raise ValueError("narrative_summary is required but missing/blank")
                    values["narrative_summary"] = narrative_summary.strip()

                    # === Slice 6C-3: narrative_type enforcement ===
                    raw_ntype = raw_row.get("narrative_type")
                    ntype = (raw_ntype or "").strip()
                    if not ntype:
                        print(
                            f"[import][row {row_count}] ERROR: narrative_type is missing/blank; "
                            f"skipping row (ticker={values['ticker']}, as_of={values['as_of']})"
                        )
                        type_error_rows += 1
                        continue
                    if ntype not in ALLOWED_NARRATIVE_TYPES or ntype == "UNKNOWN":
                        allowed_display = ", ".join(sorted(ALLOWED_NARRATIVE_TYPES - {"UNKNOWN"}))
                        print(
                            f"[import][row {row_count}] ERROR: narrative_type='{ntype}' is invalid; "
                            f"allowed values: {allowed_display}. "
                            f"Skipping row (ticker={values['ticker']}, as_of={values['as_of']})"
                        )
                        type_error_rows += 1
                        continue
                    values["narrative_type"] = ntype

                    # === Slice 6C-3: why_it_matters quality warnings ===
                    raw_why = (raw_row.get("why_it_matters") or "").strip() or None
                    values["why_it_matters"] = raw_why
                    why_class = classify_why_it_matters(raw_why)
                    if why_class in ("MISSING", "WEAK"):
                        print(
                            f"[import][row {row_count}] WARNING: why_it_matters is {why_class} "
                            f"for ticker={values['ticker']}, as_of={values['as_of']}"
                        )

                    # Remaining extended fields (all optional).
                    values["sentiment_raw_text"] = (raw_row.get("sentiment_raw_text") or "").strip() or None
                    values["confidence_reason"] = (raw_row.get("confidence_reason") or "").strip() or None
                    values["source_notes"] = (raw_row.get("source_notes") or "").strip() or None
                    values["source_links"] = (raw_row.get("source_links") or "").strip() or None
                    values["tags"] = (raw_row.get("tags") or "").strip() or None

                    upsert_narrative_row(conn, values)
                except Exception as e:
                    # Fail fast with row context to make debugging easier.
                    raise SystemExit(
                        f"Error processing CSV row {row_count}: {e}\nRow data: {raw_row}"
                    ) from e

        conn.commit()

        # If any rows were skipped due to narrative_type errors, exit non-zero
        # so the pipeline can treat this as a failed import.
        if type_error_rows > 0:
            raise SystemExit(
                f"[import] Completed with {type_error_rows} row(s) skipped due to narrative_type errors."
            )

        print(f"[import] Completed import from {csv_path}")
    finally:
        conn.close()


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Import narratives into SQLite (Slice 6C-1 + 6C-3).")
    parser.add_argument(
        "--csv",
        required=True,
        help="Path to narratives CSV (e.g. data/narratives.csv)",
    )
    parser.add_argument(
        "--db",
        required=True,
        help="Path to SQLite database (e.g. db/biotech_agent.db)",
    )
    args = parser.parse_args(argv)

    csv_path = Path(args.csv)
    db_path = Path(args.db)
    import_csv(csv_path, db_path)


if __name__ == "__main__":
    main()
