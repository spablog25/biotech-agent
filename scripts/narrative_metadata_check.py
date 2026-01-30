"""
scripts/narrative_metadata_check.py

Slice 6C-3 – Narrative Metadata Validator

This script is READ-ONLY and does NOT modify any data.
It checks:
- narrative_type validity against the approved enum set
- why_it_matters completeness/strength
- tag formatting & orphaned tags (narrative_tags)
- suggestion enum validity (narrative_suggestions)

Outputs:
- Console summary
- data/narratives_metadata_issues.csv with row-level issues
"""

import csv
import re
import sqlite3
from pathlib import Path

DB_PATH = Path("db/biotech_agent.db")
OUTPUT_CSV = Path("data/narratives_metadata_issues.csv")

# Approved narrative_type values (Master Chat v1)
ALLOWED_NARRATIVE_TYPES = {
    "CORE_THESIS",
    "PIPELINE_UPDATE",
    "RISK_FLAG",
    "STREET_VIEW",
    "VALUATION_NOTE",
    "EXECUTION_CHECKIN",
    "STRATEGY_NOTE",
    "UNKNOWN",  # legacy only, not allowed for new imports
}

# Placeholder / weak why_it_matters values (lowercased)
PLACEHOLDER_VALUES = {
    "tbd",
    "todo",
    "n/a",
    "na",
    "see above",
    "-",
    "placeholder",
}

# Tags must be lowercase snake_case
TAG_PATTERN = re.compile(r"^[a-z0-9_]+$")

# narrative_suggestions enums
ALLOWED_SUGGESTION_STATUS = {"PENDING", "ACCEPTED", "REJECTED"}
ALLOWED_SUGGESTION_TYPES = {
    "IMPROVE_WHY_IT_MATTERS",
    "ADD_TAGS",
    "CHECK_TYPE",
}


def classify_why_it_matters(value: str) -> str:
    """
    Return classification of why_it_matters:
    - 'MISSING'
    - 'WEAK'
    - 'OK'
    """
    if value is None:
        return "MISSING"
    s = value.strip()
    if not s:
        return "MISSING"
    # Placeholder text (case-insensitive)
    if s.lower() in PLACEHOLDER_VALUES:
        return "WEAK"
    # Too short
    if len(s) < 40:
        return "WEAK"
    return "OK"


def table_exists(con: sqlite3.Connection, table_name: str) -> bool:
    cur = con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    )
    return cur.fetchone() is not None


def main() -> None:
    print("==== Narrative Metadata Check ====")
    print(f"DB path: {DB_PATH}")

    if not DB_PATH.exists():
        print("ERROR: Database not found.")
        return

    # Ensure output directory exists
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    # Counters for summary
    counters = {
        "narratives_total": 0,
        "type_missing": 0,
        "type_invalid": 0,
        "type_unknown": 0,
        "why_missing": 0,
        "why_weak": 0,
        "tags_total": 0,
        "tags_invalid_format": 0,
        "tags_orphaned": 0,
        "sugg_total": 0,
        "sugg_invalid_status": 0,
        "sugg_invalid_type": 0,
    }

    # Collect all issues as rows for CSV
    issues = []

    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    try:
        # --------------------------------
        # 1) Check narratives
        # --------------------------------
        cur = con.execute(
            "SELECT id, ticker, catalyst_id, narrative_type, why_it_matters "
            "FROM narratives"
        )
        narrative_rows = cur.fetchall()
        counters["narratives_total"] = len(narrative_rows)

        valid_narrative_ids = set()

        for row in narrative_rows:
            nid = row["id"]
            ticker = row["ticker"]
            catalyst_id = row["catalyst_id"]
            ntype = row["narrative_type"]
            why = row["why_it_matters"]

            valid_narrative_ids.add(nid)

            # --- narrative_type checks ---
            if ntype is None or str(ntype).strip() == "":
                counters["type_missing"] += 1
                issues.append(
                    {
                        "table_name": "narratives",
                        "primary_key": nid,
                        "ticker": ticker,
                        "catalyst_id": catalyst_id,
                        "issue_type": "MISSING_NARRATIVE_TYPE",
                        "details": "",
                    }
                )
            else:
                ntype_str = str(ntype).strip()
                if ntype_str not in ALLOWED_NARRATIVE_TYPES:
                    counters["type_invalid"] += 1
                    issues.append(
                        {
                            "table_name": "narratives",
                            "primary_key": nid,
                            "ticker": ticker,
                            "catalyst_id": catalyst_id,
                            "issue_type": "INVALID_NARRATIVE_TYPE",
                            "details": ntype_str,
                        }
                    )
                elif ntype_str == "UNKNOWN":
                    counters["type_unknown"] += 1
                    issues.append(
                        {
                            "table_name": "narratives",
                            "primary_key": nid,
                            "ticker": ticker,
                            "catalyst_id": catalyst_id,
                            "issue_type": "LEGACY_UNKNOWN_TYPE",
                            "details": "",
                        }
                    )

            # --- why_it_matters checks ---
            why_class = classify_why_it_matters(why)
            if why_class == "MISSING":
                counters["why_missing"] += 1
                issues.append(
                    {
                        "table_name": "narratives",
                        "primary_key": nid,
                        "ticker": ticker,
                        "catalyst_id": catalyst_id,
                        "issue_type": "MISSING_WHY_IT_MATTERS",
                        "details": "",
                    }
                )
            elif why_class == "WEAK":
                counters["why_weak"] += 1
                issues.append(
                    {
                        "table_name": "narratives",
                        "primary_key": nid,
                        "ticker": ticker,
                        "catalyst_id": catalyst_id,
                        "issue_type": "WEAK_WHY_IT_MATTERS",
                        "details": "",
                    }
                )

        # --------------------------------
        # 2) Check narrative_tags (if present)
        # --------------------------------
        has_tags_table = table_exists(con, "narrative_tags")

        if has_tags_table:
            cur = con.execute("SELECT narrative_id, tag FROM narrative_tags")
            tag_rows = cur.fetchall()
            counters["tags_total"] = len(tag_rows)

            for tr in tag_rows:
                nid = tr["narrative_id"]
                tag = tr["tag"]

                # Tag format
                tag_str = "" if tag is None else str(tag)
                if not TAG_PATTERN.match(tag_str):
                    counters["tags_invalid_format"] += 1
                    issues.append(
                        {
                            "table_name": "narrative_tags",
                            "primary_key": f"{nid}:{tag_str}",
                            "ticker": None,
                            "catalyst_id": None,
                            "issue_type": "INVALID_TAG_FORMAT",
                            "details": tag_str,
                        }
                    )

                # Orphaned tag (narrative_id without a narrative)
                if nid not in valid_narrative_ids:
                    counters["tags_orphaned"] += 1
                    issues.append(
                        {
                            "table_name": "narrative_tags",
                            "primary_key": f"{nid}:{tag_str}",
                            "ticker": None,
                            "catalyst_id": None,
                            "issue_type": "ORPHANED_TAG",
                            "details": "",
                        }
                    )

        # --------------------------------
        # 3) Check narrative_suggestions (if present)
        # --------------------------------
        has_suggestions_table = table_exists(con, "narrative_suggestions")

        if has_suggestions_table:
            cur = con.execute(
                "SELECT id, narrative_id, suggestion_type, status "
                "FROM narrative_suggestions"
            )
            sugg_rows = cur.fetchall()
            counters["sugg_total"] = len(sugg_rows)

            for sr in sugg_rows:
                sid = sr["id"]
                stype = sr["suggestion_type"]
                status = sr["status"]

                if stype not in ALLOWED_SUGGESTION_TYPES:
                    counters["sugg_invalid_type"] += 1
                    issues.append(
                        {
                            "table_name": "narrative_suggestions",
                            "primary_key": sid,
                            "ticker": None,
                            "catalyst_id": None,
                            "issue_type": "INVALID_SUGGESTION_TYPE",
                            "details": stype,
                        }
                    )

                if status not in ALLOWED_SUGGESTION_STATUS:
                    counters["sugg_invalid_status"] += 1
                    issues.append(
                        {
                            "table_name": "narrative_suggestions",
                            "primary_key": sid,
                            "ticker": None,
                            "catalyst_id": None,
                            "issue_type": "INVALID_SUGGESTION_STATUS",
                            "details": status,
                        }
                    )

    finally:
        con.close()

    # --------------------------------
    # 4) Write issues CSV
    # --------------------------------
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "table_name",
                "primary_key",
                "ticker",
                "catalyst_id",
                "issue_type",
                "details",
            ],
        )
        writer.writeheader()
        writer.writerows(issues)

    # --------------------------------
    # 5) Print summary
    # --------------------------------
    print()
    print(f"Narratives: {counters['narratives_total']}")
    print("  narrative_type:")
    print(f"    missing : {counters['type_missing']}")
    print(f"    invalid : {counters['type_invalid']}")
    print(f"    UNKNOWN : {counters['type_unknown']}")
    print()
    print("  why_it_matters:")
    print(f"    missing : {counters['why_missing']}")
    print(f"    weak    : {counters['why_weak']}")
    print()

    if has_tags_table:
        print("Tags:")
        print(f"  total_tag_rows     : {counters['tags_total']}")
        print(f"  invalid_tag_format : {counters['tags_invalid_format']}")
        print(f"  orphaned_tags      : {counters['tags_orphaned']}")
        print()

    if has_suggestions_table:
        print("Suggestions:")
        print(f"  total_suggestions      : {counters['sugg_total']}")
        print(f"  invalid_status         : {counters['sugg_invalid_status']}")
        print(f"  invalid_suggestion_type: {counters['sugg_invalid_type']}")
        print()

    print(f"Detailed issues written to: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
