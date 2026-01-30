"""
Biotech Agent – Slice 6C-4
narrative_suggestions_cli.py

Human review console for narrative_suggestions:
- list
- show
- accept / reject
- apply
- validate
- load-mock
"""

import argparse
import json
import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

# --- Constants ----------------------------------------------------------------

DEFAULT_DB_PATH = os.path.join("db", "biotech_agent.db")

ALLOWED_SUGGESTION_TYPES = {
    "IMPROVE_WHY_IT_MATTERS",
    "ADD_TAGS",
    "CHECK_TYPE",
}

ALLOWED_STATUSES = {
    "PENDING",
    "ACCEPTED",
    "REJECTED",
}

ALLOWED_NARRATIVE_TYPES = {
    # Must match Slice 6C-3 taxonomy / your real data
    "CORE_THESIS",
    "RISK",
    "UPSIDE",
    "BACKGROUND",
    "OTHER",
    "TRIAL",
    "PLATFORM",
}

ALLOWED_CONFIDENCE_BUCKETS = {"LOW", "MEDIUM", "HIGH"}


# --- Helpers ------------------------------------------------------------------

def now_iso() -> str:
    """Return current timestamp as ISO string in local time."""
    return datetime.now().isoformat(timespec="seconds")


def connect_db(db_path: str) -> sqlite3.Connection:
    """Open a connection to the SQLite database."""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    return con


def print_table(rows: List[sqlite3.Row], columns: List[str]) -> None:
    """Print a simple ASCII table for the given rows and column names."""
    if not rows:
        print("No rows.")
        return

    # Compute widths
    widths = {col: len(col) for col in columns}
    for row in rows:
        for col in columns:
            val = row[col]
            s = "" if val is None else str(val)
            widths[col] = max(widths[col], len(s))

    # Header
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    sep = "-+-".join("-" * widths[col] for col in columns)
    print(header)
    print(sep)

    # Rows
    for row in rows:
        line = " | ".join(
            ("" if row[col] is None else str(row[col])).ljust(widths[col])
            for col in columns
        )
        print(line)


def load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_payload(payload_json: str, suggestion_id: int) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(payload_json)
    except json.JSONDecodeError as e:
        print(f"[ERROR] id={suggestion_id}: payload_json is invalid JSON: {e}")
        return None


def find_narrative_by_id(
    con: sqlite3.Connection,
    narrative_id: int,
) -> Optional[sqlite3.Row]:
    """
    Find the narrative row referenced by narrative_id.

    Assumes narratives(id, ticker, catalyst_id, narrative_type, why_it_matters, ...)
    exists, as set up in earlier slices.
    """
    cur = con.execute(
        "SELECT * FROM narratives WHERE id = ? LIMIT 1",
        (narrative_id,),
    )
    return cur.fetchone()


def get_existing_tags(
    con: sqlite3.Connection,
    narrative_id: int,
) -> List[str]:
    """
    Return list of existing tag values for the given narrative_id.

    Matches your schema: narrative_tags(narrative_id, tag, ...).
    """
    cur = con.execute(
        "SELECT tag FROM narrative_tags WHERE narrative_id = ?",
        (narrative_id,),
    )
    return [row["tag"] for row in cur.fetchall()]


def insert_tags(
    con: sqlite3.Connection,
    narrative_id: int,
    tags_to_add: List[str],
) -> None:
    """
    Insert the given tags for a narrative.

    Matches your schema: narrative_tags(narrative_id, tag) with either
    a UNIQUE(narrative_id, tag) constraint or INSERT OR IGNORE behavior.
    """
    if not tags_to_add:
        return

    records = [(narrative_id, tag) for tag in tags_to_add]

    con.executemany(
        """
        INSERT OR IGNORE INTO narrative_tags (narrative_id, tag)
        VALUES (?, ?)
        """,
        records,
    )

# --- Validation Logic ---------------------------------------------------------

class ValidationResult:
    def __init__(self, suggestion_id: int) -> None:
        self.suggestion_id = suggestion_id
        self.errors: List[str] = []
        self.warnings: List[str] = []

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


def validate_base_fields(
    row: sqlite3.Row,
    payload: Dict[str, Any],
    result: ValidationResult,
) -> None:
    """Validate fields common to all suggestion types."""

    # suggestion_type
    stype = row["suggestion_type"]
    if stype not in ALLOWED_SUGGESTION_TYPES:
        result.add_error(f"INVALID_SUGGESTION_TYPE: {stype}")

    # status
    status = row["status"]
    if status not in ALLOWED_STATUSES:
        result.add_error(f"INVALID_STATUS: {status}")

    # base payload fields
    reason = payload.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        result.add_error("MISSING_OR_EMPTY_REASON")

    mm = payload.get("model_metadata")
    if not isinstance(mm, dict):
        result.add_error("MISSING_MODEL_METADATA")
    else:
        model_name = mm.get("model")
        if not isinstance(model_name, str) or not model_name.strip():
            result.add_error("MISSING_OR_EMPTY_MODEL_METADATA_MODEL")


def validate_improve_why_it_matters(
    row: sqlite3.Row,
    payload: Dict[str, Any],
    result: ValidationResult,
) -> None:
    original = payload.get("original_text")
    proposed = payload.get("proposed_text")

    if not isinstance(original, str) or not original.strip():
        result.add_error("MISSING_ORIGINAL_TEXT")
    if not isinstance(proposed, str) or not proposed.strip():
        result.add_error("MISSING_PROPOSED_TEXT")

    if isinstance(original, str) and isinstance(proposed, str):
        if original.strip() == proposed.strip():
            result.add_warning("NO_TEXT_CHANGE")


def validate_add_tags(
    row: sqlite3.Row,
    payload: Dict[str, Any],
    result: ValidationResult,
) -> None:
    proposed_tags = payload.get("proposed_tags")
    if not isinstance(proposed_tags, list) or not proposed_tags:
        result.add_error("MISSING_OR_EMPTY_PROPOSED_TAGS")
        return

    # All must be non-empty strings (snake_case check is optional here)
    clean_tags = []
    for tag in proposed_tags:
        if not isinstance(tag, str) or not tag.strip():
            result.add_error("INVALID_TAG_VALUE")
        else:
            clean_tags.append(tag)

    # existing_tags_snapshot is optional
    existing_snapshot = payload.get("existing_tags_snapshot") or []
    if not isinstance(existing_snapshot, list):
        result.add_warning("EXISTING_TAGS_SNAPSHOT_NOT_LIST")

    # If all proposed tags are already in snapshot, warn only
    if clean_tags and isinstance(existing_snapshot, list) and existing_snapshot:
        if all(tag in existing_snapshot for tag in clean_tags):
            result.add_warning("ALL_TAGS_ALREADY_PRESENT")


def validate_check_type(
    row: sqlite3.Row,
    payload: Dict[str, Any],
    result: ValidationResult,
) -> None:
    current = payload.get("current_type")
    proposed = payload.get("proposed_type")

    if current not in ALLOWED_NARRATIVE_TYPES:
        result.add_error(f"INVALID_CURRENT_TYPE: {current}")
    if proposed not in ALLOWED_NARRATIVE_TYPES:
        result.add_error(f"INVALID_PROPOSED_TYPE: {proposed}")

    if (
        isinstance(current, str)
        and isinstance(proposed, str)
        and current == proposed
    ):
        result.add_warning("NO_TYPE_CHANGE")

    cb = payload.get("confidence_bucket")
    if cb is not None and cb not in ALLOWED_CONFIDENCE_BUCKETS:
        result.add_error(f"INVALID_CONFIDENCE_BUCKET: {cb}")


def validate_suggestion_row(
    con: sqlite3.Connection,
    row: sqlite3.Row,
) -> ValidationResult:
    """Validate a single suggestion row."""
    result = ValidationResult(suggestion_id=row["id"])

    payload = parse_payload(row["payload_json"], row["id"])
    if payload is None:
        result.add_error("INVALID_JSON")
        return result

    # Base checks
    validate_base_fields(row, payload, result)

    # Orphan detection: narrative_id must map to a narratives row
    narrative_id = row["narrative_id"]
    nar = find_narrative_by_id(con, narrative_id)
    if nar is None:
        result.add_error("INVALID_ORPHANED")

    # Type-specific checks
    stype = row["suggestion_type"]
    if stype == "IMPROVE_WHY_IT_MATTERS":
        validate_improve_why_it_matters(row, payload, result)
    elif stype == "ADD_TAGS":
        validate_add_tags(row, payload, result)
    elif stype == "CHECK_TYPE":
        validate_check_type(row, payload, result)
    else:
        # Already flagged as invalid base, nothing more to do
        pass

    return result


# --- Subcommands --------------------------------------------------------------

def cmd_list(args: argparse.Namespace) -> None:
    con = connect_db(args.db)
    base_sql = """
        SELECT
            ns.id,
            ns.status,
            ns.suggestion_type,
            ns.narrative_id,
            ns.created_at,
            ns.updated_at,
            n.ticker,
            n.catalyst_id,
            n.narrative_type
        FROM narrative_suggestions ns
        LEFT JOIN narratives n ON ns.narrative_id = n.id
    """
    params: Tuple[Any, ...] = ()

    if args.status:
        base_sql += " WHERE ns.status = ?"
        params = (args.status,)

    base_sql += " ORDER BY ns.created_at DESC"

    rows = list(con.execute(base_sql, params))
    con.close()

    columns = [
        "id",
        "status",
        "suggestion_type",
        "narrative_id",
        "ticker",
        "catalyst_id",
        "narrative_type",
        "created_at",
        "updated_at",
    ]
    print_table(rows, columns)
def cmd_summary(args: argparse.Namespace) -> None:
    """
    Read-only overview of narrative_suggestions for operators.

    Usage:
      python -m scripts.narrative_suggestions_cli summary [--db PATH]
    """
    con = connect_db(args.db)

    # Total suggestions
    cur = con.execute("SELECT COUNT(*) AS cnt FROM narrative_suggestions")
    total = cur.fetchone()["cnt"]

    print("==== Narrative Suggestions Summary ====\n")

    if total == 0:
        print("No suggestions are currently recorded in narrative_suggestions.")
        print(
            "(Diagnostics may not have been run yet, or all issues were resolved.)"
        )
        con.close()
        return

    print(f"Total suggestions   : {total}\n")

    # By status
    cur = con.execute(
        """
        SELECT status, COUNT(*) AS cnt
        FROM narrative_suggestions
        GROUP BY status
        """
    )
    status_counts = {row["status"]: row["cnt"] for row in cur.fetchall()}

    print("By status:")
    for status in ["PENDING", "ACCEPTED", "REJECTED"]:
        if status in status_counts:
            print(f"  {status:<16}: {status_counts[status]}")
    # Show any unexpected statuses defensively
    for status, cnt in status_counts.items():
        if status not in {"PENDING", "ACCEPTED", "REJECTED"}:
            print(f"  {status:<16}: {cnt}")
    print()

    # Pending by suggestion_type
    cur = con.execute(
        """
        SELECT suggestion_type, COUNT(*) AS cnt
        FROM narrative_suggestions
        WHERE status = 'PENDING'
        GROUP BY suggestion_type
        """
    )
    pending_by_type = {row["suggestion_type"]: row["cnt"] for row in cur.fetchall()}

    print("Pending suggestions by type:")
    if not pending_by_type:
        print("  (none pending)")
    else:
        for stype in ["ADD_TAGS", "IMPROVE_WHY_IT_MATTERS", "CHECK_TYPE"]:
            if stype in pending_by_type:
                print(f"  {stype:<24}: {pending_by_type[stype]}")
        for stype, cnt in pending_by_type.items():
            if stype not in {"ADD_TAGS", "IMPROVE_WHY_IT_MATTERS", "CHECK_TYPE"}:
                print(f"  {stype:<24}: {cnt}")
    print()

    # Optional: triage view – where to start
    cur = con.execute(
        """
        SELECT n.ticker, ns.narrative_id, COUNT(*) AS cnt
        FROM narrative_suggestions ns
        LEFT JOIN narratives n ON ns.narrative_id = n.id
        WHERE ns.status = 'PENDING'
        GROUP BY ns.narrative_id, n.ticker
        ORDER BY cnt DESC, ns.narrative_id ASC
        LIMIT 10
        """
    )
    rows = cur.fetchall()

    if not rows:
        print("Top tickers by PENDING suggestions:")
        print("  (none; all suggestions are resolved)")
        con.close()
        return

    # If at least one ticker is non-null, show ticker view; otherwise fall back
    has_ticker = any(row["ticker"] is not None for row in rows)
    if has_ticker:
        print("Top tickers by PENDING suggestions (limit 10):")
        for row in rows:
            ticker = row["ticker"] or f"(narrative_id={row['narrative_id']})"
            print(f"  {ticker:<8}: {row['cnt']}")
    else:
        print("Top narratives by PENDING suggestions (limit 10):")
        for row in rows:
            print(f"  narrative_id={row['narrative_id']:<4} : {row['cnt']}")

    con.close()

def cmd_show(args: argparse.Namespace) -> None:
    con = connect_db(args.db)
    cur = con.execute(
        """
        SELECT
            ns.*,
            n.ticker,
            n.catalyst_id,
            n.narrative_type,
            n.why_it_matters AS current_why_it_matters
        FROM narrative_suggestions ns
        LEFT JOIN narratives n ON ns.narrative_id = n.id
        WHERE ns.id = ?
        """,
        (args.id,),
    )
    row = cur.fetchone()
    con.close()

    if row is None:
        print(f"[ERROR] No suggestion found with id={args.id}")
        raise SystemExit(1)

    print(f"Suggestion id={row['id']}")
    print(f"  narrative_id     : {row['narrative_id']}")
    print(f"  ticker           : {row['ticker']}")
    print(f"  catalyst_id      : {row['catalyst_id']}")
    print(f"  narrative_type   : {row['narrative_type']}")
    print(f"  suggestion_type  : {row['suggestion_type']}")
    print(f"  status           : {row['status']}")
    print(f"  created_at       : {row['created_at']}")
    print(f"  updated_at       : {row['updated_at']}")
    print("  payload_json     :")
    try:
        payload = json.loads(row["payload_json"])
        print(json.dumps(payload, indent=2))
    except json.JSONDecodeError:
        print("    [INVALID JSON PAYLOAD]")


def cmd_accept_reject(args: argparse.Namespace, new_status: str) -> None:
    if new_status not in {"ACCEPTED", "REJECTED"}:
        raise ValueError("new_status must be ACCEPTED or REJECTED")

    con = connect_db(args.db)
    cur = con.execute(
        "SELECT id, status FROM narrative_suggestions WHERE id = ?", (args.id,)
    )
    row = cur.fetchone()
    if row is None:
        con.close()
        print(f"[ERROR] No suggestion found with id={args.id}")
        raise SystemExit(1)

    if row["status"] != "PENDING":
        con.close()
        print(
            f"[ERROR] Cannot change status from {row['status']} to {new_status}; "
            "only PENDING suggestions can be accepted or rejected."
        )
        raise SystemExit(1)

    decided_by = args.user or "HUMAN_SG"
    decided_at = now_iso()

    print(
        f"Will set suggestion id={args.id} status "
        f"{row['status']} -> {new_status}, decided_by={decided_by}"
    )

    if args.dry_run:
        print("[DRY-RUN] No changes written.")
        con.close()
        return

    # We don’t have decided_by/decided_at columns in this schema,
    # so we only update status + updated_at (status change is still explicit).
    con.execute(
        """
        UPDATE narrative_suggestions
        SET status = ?, updated_at = ?
        WHERE id = ?
        """,
        (new_status, decided_at, args.id),
    )
    con.commit()
    con.close()
    print("[OK] Status updated.")


def cmd_accept(args: argparse.Namespace) -> None:
    cmd_accept_reject(args, new_status="ACCEPTED")


def cmd_reject(args: argparse.Namespace) -> None:
    cmd_accept_reject(args, new_status="REJECTED")


def apply_add_tags(
    con: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
    dry_run: bool,
) -> None:
    narrative_id = row["narrative_id"]

    proposed_tags = payload.get("proposed_tags") or []
    if not isinstance(proposed_tags, list):
        print("[ERROR] payload.proposed_tags must be a list.")
        raise SystemExit(1)

    existing = get_existing_tags(con, narrative_id)
    to_add = [t for t in proposed_tags if t not in existing]

    print(f"Existing tags for narrative_id={narrative_id}: {existing}")
    print(f"Proposed tags: {proposed_tags}")
    print(f"Will add tags: {to_add}")

    if dry_run:
        print("[DRY-RUN] No changes written.")
        return

    if not to_add:
        print("[INFO] No new tags to add (all already present).")
        return

    insert_tags(con, narrative_id, to_add)
    con.commit()
    print("[OK] Tags applied.")


def apply_improve_why_it_matters(
    con: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
    dry_run: bool,
    force: bool,
) -> None:
    narrative_id = row["narrative_id"]

    nar = find_narrative_by_id(con, narrative_id)
    if nar is None:
        print("[ERROR] Narrative not found (orphaned suggestion).")
        raise SystemExit(1)

    original = payload.get("original_text") or ""
    proposed = payload.get("proposed_text") or ""
    current_db = nar["why_it_matters"]

    print(f"Current DB why_it_matters: {current_db!r}")
    print(f"Payload original_text    : {original!r}")
    print(f"Payload proposed_text    : {proposed!r}")

    # Drift check
    if (isinstance(current_db, str) and isinstance(original, str)
            and current_db.strip() != original.strip()):
        if not force:
            print(
                "[ERROR] Narrative changed since suggestion was created.\n"
                "        Use --force to override."
            )
            raise SystemExit(1)
        else:
            print(
                "[WARN] Applying with --force even though current DB text "
                "differs from payload.original_text."
            )

    if dry_run:
        print("[DRY-RUN] Would update why_it_matters to:")
        print(proposed)
        return

    con.execute(
        """
        UPDATE narratives
        SET why_it_matters = ?
        WHERE id = ?
        """,
        (proposed, narrative_id),
    )
    con.commit()
    print("[OK] why_it_matters applied.")


def apply_check_type(
    con: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
    dry_run: bool,
) -> None:
    narrative_id = row["narrative_id"]

    nar = find_narrative_by_id(con, narrative_id)
    if nar is None:
        print("[ERROR] Narrative not found (orphaned suggestion).")
        raise SystemExit(1)

    current_type_db = nar["narrative_type"]
    current_payload = payload.get("current_type")
    proposed = payload.get("proposed_type")

    print(f"DB narrative_type        : {current_type_db}")
    print(f"Payload current_type     : {current_payload}")
    print(f"Payload proposed_type    : {proposed}")

    if current_type_db != current_payload:
        print(
            "[ERROR] DB narrative_type does not match payload.current_type.\n"
            "        Refusing to apply (update payload or narrative first)."
        )
        raise SystemExit(1)

    if dry_run:
        print(f"[DRY-RUN] Would update narrative_type to {proposed!r}.")
        return

    con.execute(
        """
        UPDATE narratives
        SET narrative_type = ?
        WHERE id = ?
        """,
        (proposed, narrative_id),
    )
    con.commit()
    print("[OK] narrative_type applied.")


def cmd_apply(args: argparse.Namespace) -> None:
    """Apply an ACCEPTED suggestion to narratives / tags."""
    con = connect_db(args.db)
    cur = con.execute(
        "SELECT * FROM narrative_suggestions WHERE id = ?", (args.id,)
    )
    row = cur.fetchone()
    if row is None:
        con.close()
        print(f"[ERROR] No suggestion found with id={args.id}")
        raise SystemExit(1)

    if row["status"] != "ACCEPTED":
        con.close()
        print(
            f"[ERROR] Cannot apply suggestion with status={row['status']}; "
            "only ACCEPTED suggestions can be applied."
        )
        raise SystemExit(1)

    stype = row["suggestion_type"]
    what = args.what

    # Map --what to suggestion_type
    expected_type = {
        "tags": "ADD_TAGS",
        "why_it_matters": "IMPROVE_WHY_IT_MATTERS",
        "type": "CHECK_TYPE",
    }.get(what)

    if expected_type is None:
        con.close()
        print(f"[ERROR] Unknown --what value: {what}")
        raise SystemExit(1)

    if stype != expected_type:
        con.close()
        print(
            f"[ERROR] --what={what} expects suggestion_type={expected_type}, "
            f"but this row has suggestion_type={stype}."
        )
        raise SystemExit(1)

    payload = parse_payload(row["payload_json"], row["id"])
    if payload is None:
        con.close()
        raise SystemExit(1)

    # Full validation (defense in depth)
    vres = validate_suggestion_row(con, row)
    if not vres.is_valid:
        print(
            f"[ERROR] Suggestion id={row['id']} failed validation; "
            "refusing to apply."
        )
        for err in vres.errors:
            print(f"  - {err}")
        con.close()
        raise SystemExit(1)

    # Apply logic
    try:
        if what == "tags":
            apply_add_tags(con, row, payload, dry_run=args.dry_run)
        elif what == "why_it_matters":
            apply_improve_why_it_matters(
                con, row, payload, dry_run=args.dry_run, force=args.force
            )
        elif what == "type":
            apply_check_type(con, row, payload, dry_run=args.dry_run)
        else:
            print(f"[ERROR] Unsupported --what value: {what}")
            raise SystemExit(1)
    finally:
        con.close()


def cmd_validate(args: argparse.Namespace) -> None:
    con = connect_db(args.db)
    cur = con.execute("SELECT * FROM narrative_suggestions")
    rows = list(cur.fetchall())

    total = len(rows)
    valid_count = 0
    invalid_count = 0

    csv_rows: List[Dict[str, Any]] = []

    for row in rows:
        vres = validate_suggestion_row(con, row)
        if vres.is_valid:
            valid_count += 1
        else:
            invalid_count += 1

        csv_rows.append(
            {
                "id": row["id"],
                "narrative_id": row["narrative_id"],
                "suggestion_type": row["suggestion_type"],
                "status": row["status"],
                "is_valid": vres.is_valid,
                "errors": ";".join(vres.errors),
                "warnings": ";".join(vres.warnings),
            }
        )

    con.close()

    print("=== Suggestion Validation Summary ===")
    print(f"Total suggestions : {total}")
    print(f"Valid             : {valid_count}")
    print(f"Invalid           : {invalid_count}")

    if args.output:
        import csv

        with open(args.output, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "id",
                    "narrative_id",
                    "suggestion_type",
                    "status",
                    "is_valid",
                    "errors",
                    "warnings",
                ],
            )
            writer.writeheader()
            writer.writerows(csv_rows)
        print(f"[OK] Validation report written to {args.output}")


def cmd_load_mock(args: argparse.Namespace) -> None:
    db_path = args.db

    # Production safeguard
    if os.path.normpath(db_path) == os.path.normpath(DEFAULT_DB_PATH) and not args.allow_prod:
        print(
            "[ERROR] Refusing to load mock data into production DB "
            f"({DEFAULT_DB_PATH}). Use --allow-prod to override."
        )
        raise SystemExit(1)

    data = load_json(args.path)
    if not isinstance(data, list):
        print("[ERROR] Mock file must contain a JSON list.")
        raise SystemExit(1)

    con = connect_db(db_path)

    to_insert: List[Tuple[Any, ...]] = []
    for entry in data:
        narrative_id = entry.get("narrative_id")
        suggestion_type = entry.get("suggestion_type")
        payload = entry.get("payload")

        if narrative_id is None or not suggestion_type or payload is None:
            print(f"[WARN] Skipping malformed mock entry: {entry}")
            continue

        if suggestion_type not in ALLOWED_SUGGESTION_TYPES:
            print(
                f"[WARN] Mock entry has invalid suggestion_type={suggestion_type}; skipping."
            )
            continue

        payload_json = json.dumps(payload, ensure_ascii=False)
        created_at = now_iso()

        to_insert.append(
            (
                narrative_id,
                suggestion_type,
                payload_json,
                "PENDING",
                created_at,
                created_at,
            )
        )

    if not to_insert:
        print("[INFO] No valid mock entries to insert.")
        con.close()
        return

    print(f"Will insert {len(to_insert)} mock suggestions into {db_path}.")

    if args.dry_run:
        print("[DRY-RUN] No changes written.")
        con.close()
        return

    con.executemany(
        """
        INSERT INTO narrative_suggestions
        (narrative_id, suggestion_type, payload_json, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        to_insert,
    )
    con.commit()
    con.close()
    print("[OK] Mock suggestions inserted.")


# --- Argument Parsing ---------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Narrative suggestions CLI (Slice 6C-4)."
    )

    # Parent parser so --db / --dry-run work AFTER the subcommand
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument(
        "--db",
        default=DEFAULT_DB_PATH,
        help=f"Path to SQLite DB (default: {DEFAULT_DB_PATH})",
    )
    parent.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform a dry run without writing changes.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # list
    p_list = subparsers.add_parser(
        "list", parents=[parent], help="List suggestions."
    )
    p_list.add_argument(
        "--status",
        choices=sorted(ALLOWED_STATUSES),
        help="Filter by status.",
    )
    p_list.set_defaults(func=cmd_list)

    # show
    p_show = subparsers.add_parser(
        "show", parents=[parent], help="Show a single suggestion."
    )
    p_show.add_argument("--id", type=int, required=True, help="Suggestion id.")
    p_show.set_defaults(func=cmd_show)

    # accept
    p_accept = subparsers.add_parser(
        "accept", parents=[parent], help="Accept a suggestion."
    )
    p_accept.add_argument("--id", type=int, required=True, help="Suggestion id.")
    p_accept.add_argument(
        "--user",
        help="Reviewer identity (e.g. HUMAN_SG).",
    )
    p_accept.set_defaults(func=cmd_accept)

    # reject
    p_reject = subparsers.add_parser(
        "reject", parents=[parent], help="Reject a suggestion."
    )
    p_reject.add_argument("--id", type=int, required=True, help="Suggestion id.")
    p_reject.add_argument(
        "--user",
        help="Reviewer identity (e.g. HUMAN_SG).",
    )
    p_reject.set_defaults(func=cmd_reject)

    # apply
    p_apply = subparsers.add_parser(
        "apply", parents=[parent], help="Apply an ACCEPTED suggestion."
    )
    p_apply.add_argument("--id", type=int, required=True, help="Suggestion id.")
    p_apply.add_argument(
        "--what",
        required=True,
        choices=["tags", "why_it_matters", "type"],
        help="What aspect to apply.",
    )
    p_apply.add_argument(
        "--force",
        action="store_true",
        help="Force apply in cases such as why_it_matters drift.",
    )
    p_apply.set_defaults(func=cmd_apply)

    # validate
    p_validate = subparsers.add_parser(
        "validate", parents=[parent], help="Validate all suggestions."
    )
    p_validate.add_argument(
        "--output",
        help="Optional CSV path for validation report.",
    )
    p_validate.set_defaults(func=cmd_validate)

    # load-mock
    p_mock = subparsers.add_parser(
        "load-mock", parents=[parent], help="Load mock suggestions from JSON."
    )
    p_mock.add_argument(
        "--path",
        required=True,
        help="Path to mock JSON file.",
    )
    p_mock.add_argument(
        "--allow-prod",
        action="store_true",
        help="Allow loading mocks into the default production DB.",
    )
    p_mock.set_defaults(func=cmd_load_mock)
    # summary
    p_summary = subparsers.add_parser(
        "summary", parents=[parent], help="Show a read-only summary of suggestions."
    )
    p_summary.set_defaults(func=cmd_summary)

    return parser


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
