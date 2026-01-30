"""
Biotech Agent – Slice 6C-2
Narrative diagnostics tool.

This script:
- Parses CLI arguments
- Connects to db/biotech_agent.db
- Reads companies_master.csv
- Computes coverage, staleness, global sentiment/perception, completeness, and integrity diagnostics
- Optionally exports a per-ticker CSV diagnostics report

IMPORTANT: Read‑only w.r.t. narratives. No scoring or importer changes.
"""

import argparse
import csv
import sqlite3
from pathlib import Path
from typing import List
from datetime import date, datetime

# Default paths (relative to project root)
DEFAULT_DB_PATH = Path("db") / "biotech_agent.db"
DEFAULT_COMPANIES_CSV = Path("data") / "companies_master.csv"

# Staleness thresholds (in days)
STALE_DAYS = 60
WARNING_DAYS = 90
CRITICAL_DAYS = 180

# Allowed sentiment/perception enums (used later for integrity checks)
ALLOWED_VIEWS = {"NEGATIVE", "MIXED", "POSITIVE", "NEUTRAL", "UNKNOWN"}


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Biotech Agent – Narrative Diagnostics (Slice 6C-2)"
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database (default: db/biotech_agent.db)",
    )
    parser.add_argument(
        "--companies",
        type=Path,
        default=DEFAULT_COMPANIES_CSV,
        help="Path to companies_master.csv (default: data/companies_master.csv)",
    )
    parser.add_argument(
        "--ticker",
        type=str,
        help="(future) Restrict diagnostics to a single ticker (e.g., IONS)",
    )
    parser.add_argument(
        "--coverage",
        action="store_true",
        help="Print coverage summary (companies vs narratives).",
    )
    parser.add_argument(
        "--show-stale",
        action="store_true",
        help="Show tickers whose narratives are stale based on as_of date.",
    )
    parser.add_argument(
        "--show-incomplete",
        action="store_true",
        help="Show tickers where narratives are missing non-required fields.",
    )
    parser.add_argument(
        "--show-integrity",
        action="store_true",
        help="Show rows with enum/date/numeric integrity issues.",
    )
    parser.add_argument(
        "--export",
        type=Path,
        help="Export per-ticker diagnostics to CSV.",
    )
    return parser


def load_companies(path: Path) -> List[str]:
    """Return list of tickers from companies_master.csv (if it exists)."""
    if not path.exists():
        print(f"[WARN] companies_master.csv not found at {path}")
        return []

    tickers: List[str] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "ticker" not in reader.fieldnames:
            print(f"[WARN] 'ticker' column not found in {path}")
            return []
        for row in reader:
            t = (row.get("ticker") or "").strip()
            if t:
                tickers.append(t)

    return sorted(set(tickers))


def parse_date_safe(value: str) -> date | None:
    """Try to parse an as_of string into a date. Return None on failure."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None

    formats = ["%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"]
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def bucket_staleness(days: int | None) -> str:
    if days is None:
        return "UNKNOWN"
    if days > CRITICAL_DAYS:
        return "CRITICAL"
    if days > WARNING_DAYS:
        return "WARNING"
    if days > STALE_DAYS:
        return "STALE"
    return "FRESH"


def get_ticker_staleness(conn: sqlite3.Connection) -> dict[str, dict]:
    """Compute latest_as_of, days_since_update, and bucket per ticker."""
    cur = conn.execute(
        "SELECT ticker, as_of FROM narratives "
        "WHERE ticker IS NOT NULL AND ticker <> ''"
    )
    latest_by_ticker: dict[str, date] = {}

    for ticker, as_of_raw in cur.fetchall():
        ticker = str(ticker).strip()
        if not ticker or as_of_raw is None:
            continue
        d = parse_date_safe(str(as_of_raw))
        if d is None:
            continue
        current = latest_by_ticker.get(ticker)
        if current is None or d > current:
            latest_by_ticker[ticker] = d

    today = date.today()
    result: dict[str, dict] = {}

    for ticker in set(latest_by_ticker.keys()):
        latest = latest_by_ticker[ticker]
        days = (today - latest).days if latest is not None else None
        result[ticker] = {
            "latest_as_of": latest,
            "days": days,
            "bucket": bucket_staleness(days),
        }

    # Include tickers with narratives but no valid dates
    cur2 = conn.execute(
        "SELECT DISTINCT ticker FROM narratives "
        "WHERE ticker IS NOT NULL AND ticker <> ''"
    )
    for (ticker,) in cur2.fetchall():
        ticker = str(ticker).strip()
        if not ticker:
            continue
        if ticker not in result:
            result[ticker] = {
                "latest_as_of": None,
                "days": None,
                "bucket": "UNKNOWN",
            }

    return result


def get_global_sentiment_and_perception(
    conn: sqlite3.Connection,
) -> tuple[dict[str, int], dict[str, int], list[float], list[int]]:
    """Global distributions for sentiment & perception metrics."""
    cur = conn.execute(
        "SELECT consensus_view, our_view, perception_gap, confidence_in_gap FROM narratives"
    )

    consensus_counts: dict[str, int] = {}
    our_counts: dict[str, int] = {}
    gaps: list[float] = []
    confidences: list[int] = []

    for consensus_view, our_view, perception_gap, confidence_in_gap in cur.fetchall():
        if consensus_view:
            key = str(consensus_view).strip().upper()
            if key:
                consensus_counts[key] = consensus_counts.get(key, 0) + 1

        if our_view:
            key = str(our_view).strip().upper()
            if key:
                our_counts[key] = our_counts.get(key, 0) + 1

        if perception_gap is not None:
            try:
                gaps.append(float(perception_gap))
            except (TypeError, ValueError):
                pass

        if confidence_in_gap is not None:
            try:
                confidences.append(int(confidence_in_gap))
            except (TypeError, ValueError):
                pass

    return consensus_counts, our_counts, gaps, confidences


def get_completeness_by_ticker(conn: sqlite3.Connection) -> dict[str, dict]:
    """Count missing non-required narrative fields and compute completeness_ratio per ticker."""
    cur = conn.execute(
        """
        SELECT
            ticker,
            sentiment_raw_text,
            why_it_matters,
            narrative_type,
            tags,
            confidence_reason
        FROM narratives
        WHERE ticker IS NOT NULL AND ticker <> ''
        """
    )

    stats: dict[str, dict] = {}
    counts_per_ticker: dict[str, int] = {}

    for (
        ticker,
        sentiment_raw_text,
        why_it_matters,
        narrative_type,
        tags,
        confidence_reason,
    ) in cur.fetchall():
        ticker = str(ticker).strip()
        if not ticker:
            continue

        s = stats.get(ticker)
        if s is None:
            s = {
                "missing_sentiment_raw_text": 0,
                "missing_why_it_matters": 0,
                "missing_narrative_type": 0,
                "missing_tags": 0,
                "missing_confidence_reason": 0,
                "completeness_ratio": None,
            }
            stats[ticker] = s
            counts_per_ticker[ticker] = 0

        counts_per_ticker[ticker] += 1

        if not (sentiment_raw_text or "").strip():
            s["missing_sentiment_raw_text"] += 1
        if not (why_it_matters or "").strip():
            s["missing_why_it_matters"] += 1
        if not (narrative_type or "").strip():
            s["missing_narrative_type"] += 1
        if not (tags or "").strip():
            s["missing_tags"] += 1
        if not (confidence_reason or "").strip():
            s["missing_confidence_reason"] += 1

    for ticker, s in stats.items():
        n_rows = counts_per_ticker.get(ticker, 0)
        denom = n_rows * 5
        missing_total = (
            s["missing_sentiment_raw_text"]
            + s["missing_why_it_matters"]
            + s["missing_narrative_type"]
            + s["missing_tags"]
            + s["missing_confidence_reason"]
        )
        if denom > 0:
            present = denom - missing_total
            s["completeness_ratio"] = present / denom
        else:
            s["completeness_ratio"] = None

    return stats


def get_per_ticker_stats(conn: sqlite3.Connection) -> dict[str, dict]:
    """Per-ticker sentiment & perception stats, used for CSV export."""
    cur = conn.execute(
        """
        SELECT
            ticker,
            consensus_view,
            our_view,
            perception_gap,
            confidence_in_gap
        FROM narratives
        WHERE ticker IS NOT NULL AND ticker <> ''
        """
    )

    stats: dict[str, dict] = {}

    for (
        ticker,
        consensus_view,
        our_view,
        perception_gap,
        confidence_in_gap,
    ) in cur.fetchall():
        ticker = str(ticker).strip()
        if not ticker:
            continue

        s = stats.get(ticker)
        if s is None:
            s = {
                "n_narratives": 0,
                "consensus_counts": {},
                "our_counts": {},
                "gaps": [],
                "confidences": [],
            }
            stats[ticker] = s

        s["n_narratives"] += 1

        if consensus_view:
            key = str(consensus_view).strip().upper()
            if key:
                s["consensus_counts"][key] = s["consensus_counts"].get(key, 0) + 1

        if our_view:
            key = str(our_view).strip().upper()
            if key:
                s["our_counts"][key] = s["our_counts"].get(key, 0) + 1

        if perception_gap is not None:
            try:
                s["gaps"].append(float(perception_gap))
            except (TypeError, ValueError):
                pass

        if confidence_in_gap is not None:
            try:
                s["confidences"].append(int(confidence_in_gap))
            except (TypeError, ValueError):
                pass

    return stats


def get_integrity_issues(conn: sqlite3.Connection) -> tuple[dict[str, int], list[dict]]:
    """Scan the narratives table for basic integrity issues."""
    cur = conn.execute(
        """
        SELECT
            rowid,
            ticker,
            consensus_view,
            our_view,
            perception_gap,
            confidence_in_gap,
            as_of
        FROM narratives
        """
    )

    issue_counts: dict[str, int] = {}
    issue_rows: list[dict] = []

    for (
        rowid,
        ticker,
        consensus_view,
        our_view,
        perception_gap,
        confidence_in_gap,
        as_of_val,
    ) in cur.fetchall():
        issues: list[str] = []
        t = (str(ticker).strip() if ticker is not None else "")

        if consensus_view:
            cv = str(consensus_view).strip().upper()
            if cv not in ALLOWED_VIEWS:
                issues.append("bad_consensus_view")
        if our_view:
            ov = str(our_view).strip().upper()
            if ov not in ALLOWED_VIEWS:
                issues.append("bad_our_view")

        if perception_gap is not None:
            try:
                float(perception_gap)
            except (TypeError, ValueError):
                issues.append("non_numeric_perception_gap")

        if confidence_in_gap is not None:
            try:
                int(confidence_in_gap)
            except (TypeError, ValueError):
                issues.append("non_integer_confidence_in_gap")

        if as_of_val is not None:
            d = parse_date_safe(str(as_of_val))
            if d is None:
                issues.append("invalid_as_of_date")

        if issues:
            for issue in issues:
                issue_counts[issue] = issue_counts.get(issue, 0) + 1

            issue_rows.append(
                {
                    "rowid": rowid,
                    "ticker": t,
                    "issues": issues,
                    "consensus_view": consensus_view,
                    "our_view": our_view,
                    "perception_gap": perception_gap,
                    "confidence_in_gap": confidence_in_gap,
                    "as_of": as_of_val,
                }
            )

    return issue_counts, issue_rows


def count_narratives(conn: sqlite3.Connection) -> int:
    cur = conn.execute("SELECT COUNT(*) FROM narratives")
    (count,) = cur.fetchone()
    return int(count)


def get_narrative_tickers(conn: sqlite3.Connection) -> List[str]:
    cur = conn.execute(
        "SELECT DISTINCT ticker FROM narratives WHERE ticker IS NOT NULL AND ticker <> ''"
    )
    tickers = [str(row[0]).strip() for row in cur.fetchall() if row[0] is not None]
    return sorted(set(tickers))


def export_diagnostics_csv(
    path: Path,
    companies_set: set[str],
    narrative_set: set[str],
    staleness_by_ticker: dict[str, dict],
    completeness_by_ticker: dict[str, dict],
    per_ticker_stats: dict[str, dict],
) -> None:
    """Export a per-ticker diagnostics CSV."""
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)

    all_tickers = sorted(companies_set | narrative_set)

    fieldnames = [
        "ticker",
        "in_companies_master",
        "has_narratives",
        "n_narratives",
        "latest_as_of",
        "days_since_update",
        "staleness_bucket",
        "completeness_ratio",
        "missing_sentiment_raw_text",
        "missing_why_it_matters",
        "missing_narrative_type",
        "missing_tags",
        "missing_confidence_reason",
    ]

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for ticker in all_tickers:
            row: dict[str, object] = {"ticker": ticker}
            row["in_companies_master"] = ticker in companies_set
            row["has_narratives"] = ticker in narrative_set

            stats = per_ticker_stats.get(ticker, {})
            row["n_narratives"] = stats.get("n_narratives", 0)

            st = staleness_by_ticker.get(ticker)
            if st:
                latest = st["latest_as_of"]
                row["latest_as_of"] = latest.isoformat() if latest is not None else ""
                row["days_since_update"] = st["days"]
                row["staleness_bucket"] = st["bucket"]
            else:
                row["latest_as_of"] = ""
                row["days_since_update"] = ""
                row["staleness_bucket"] = "UNKNOWN"

            comp = completeness_by_ticker.get(ticker)
            if comp:
                row["completeness_ratio"] = comp.get("completeness_ratio")
                row["missing_sentiment_raw_text"] = comp.get(
                    "missing_sentiment_raw_text", 0
                )
                row["missing_why_it_matters"] = comp.get("missing_why_it_matters", 0)
                row["missing_narrative_type"] = comp.get("missing_narrative_type", 0)
                row["missing_tags"] = comp.get("missing_tags", 0)
                row["missing_confidence_reason"] = comp.get(
                    "missing_confidence_reason", 0
                )
            else:
                row["completeness_ratio"] = ""
                row["missing_sentiment_raw_text"] = ""
                row["missing_why_it_matters"] = ""
                row["missing_narrative_type"] = ""
                row["missing_tags"] = ""
                row["missing_confidence_reason"] = ""

            writer.writerow(row)


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()

    if not args.db.exists():
        print(f"[ERROR] Database not found at {args.db}")
        return

    try:
        conn = sqlite3.connect(str(args.db))
    except sqlite3.Error as e:
        print(f"[ERROR] Failed to connect to database at {args.db}")
        print(f"        {e}")
        return

    try:
        try:
            total_narratives = count_narratives(conn)
            narrative_tickers = get_narrative_tickers(conn)
            staleness_by_ticker = get_ticker_staleness(conn)
            (
                global_consensus,
                global_our,
                global_gaps,
                global_confidences,
            ) = get_global_sentiment_and_perception(conn)
            completeness_by_ticker = get_completeness_by_ticker(conn)
            integrity_counts, integrity_rows = get_integrity_issues(conn)
            per_ticker_stats = get_per_ticker_stats(conn)
        except sqlite3.OperationalError as e:
            print("[ERROR] Failed to query 'narratives' table.")
            print(f"        {e}")
            return

        companies = load_companies(args.companies)

    finally:
        conn.close()

    print("==== Narrative Diagnostics (coverage + staleness + sentiment) ====")
    print(f"Database path           : {args.db}")
    print(f"Companies CSV path      : {args.companies}")
    print(f"# narratives rows       : {total_narratives}")
    print(f"# tickers w/ narratives : {len(narrative_tickers)}")

    if companies:
        companies_set = set(companies)
        narrative_set = set(narrative_tickers)
        covered = sorted(companies_set & narrative_set)
        missing = sorted(companies_set - narrative_set)
        extra = sorted(narrative_set - companies_set)

        print(f"# companies (CSV)       : {len(companies)}")
        print(f"# companies w/ coverage : {len(covered)}")
        print(f"# companies missing     : {len(missing)}")
    else:
        companies_set = set()
        narrative_set = set(narrative_tickers)
        covered = []
        missing = []
        extra = sorted(narrative_set)
        print("# companies (CSV)       : (none loaded)")

    bucket_counts: dict[str, int] = {}
    for info in staleness_by_ticker.values():
        bucket = info["bucket"]
        bucket_counts[bucket] = bucket_counts.get(bucket, 0) + 1

    if bucket_counts:
        print("\nStaleness (by ticker, latest as_of):")
        for bucket in ("FRESH", "STALE", "WARNING", "CRITICAL", "UNKNOWN"):
            if bucket in bucket_counts:
                print(f"  {bucket:8s}: {bucket_counts[bucket]}")
    else:
        print("\nStaleness (by ticker): no data")

    print("\nGlobal sentiment (all narratives):")
    if global_consensus:
        parts = [f"{k} ({v})" for k, v in sorted(global_consensus.items())]
        print("  consensus_view :", ", ".join(parts))
    else:
        print("  consensus_view : no data")

    if global_our:
        parts = [f"{k} ({v})" for k, v in sorted(global_our.items())]
        print("  our_view       :", ", ".join(parts))
    else:
        print("  our_view       : no data")

    from statistics import mean, pstdev

    if global_gaps:
        print("\nGlobal perception_gap stats:")
        print(f"  mean  : {mean(global_gaps):.2f}")
        if len(global_gaps) > 1:
            print(f"  stdev : {pstdev(global_gaps):.2f}")
        print(f"  min   : {min(global_gaps):.2f}")
        print(f"  max   : {max(global_gaps):.2f}")
    else:
        print("\nGlobal perception_gap stats: no data")

    if global_confidences:
        print("\nGlobal confidence_in_gap stats:")
        print(f"  mean  : {mean(global_confidences):.2f}")
        if len(global_confidences) > 1:
            print(f"  stdev : {pstdev(global_confidences):.2f}")
        print(f"  min   : {min(global_confidences)}")
        print(f"  max   : {max(global_confidences)}")
    else:
        print("\nGlobal confidence_in_gap stats: no data")

    if completeness_by_ticker:
        ratios = [
            v["completeness_ratio"]
            for v in completeness_by_ticker.values()
            if v["completeness_ratio"] is not None
        ]
        incomplete = [
            t
            for t, v in completeness_by_ticker.items()
            if v["completeness_ratio"] is not None and v["completeness_ratio"] < 1.0
        ]

        print("\nGlobal narrative completeness (per ticker):")
        if ratios:
            print(f"  avg completeness_ratio : {mean(ratios):.2%}")
            if len(ratios) > 1:
                print(f"  stdev                  : {pstdev(ratios):.2%}")
        else:
            print("  completeness_ratio     : no data")
        print(f"  tickers with incomplete narratives : {len(incomplete)}")
    else:
        print("\nGlobal narrative completeness: no data")

    print("\nGlobal narrative integrity issues:")
    if integrity_counts:
        for issue_type, count in sorted(integrity_counts.items()):
            print(f"  {issue_type:30s}: {count}")
    else:
        print("  none detected (enums, dates, numeric fields look clean)")

    if args.coverage:
        print("\n==== Coverage Analysis (companies vs narratives) ====")
        if companies_set:
            print(f"Total companies in CSV        : {len(companies_set)}")
            print(f"Tickers with narratives (CSV) : {len(covered)}")
            print(f"Tickers missing narratives    : {len(missing)}")
            if missing:
                print("Missing coverage (no narratives):")
                print("  " + ", ".join(missing))
        else:
            print("No companies CSV loaded; coverage based only on narratives universe.")

        if extra:
            print("\nTickers in narratives but not in companies_master:")
            print("  " + ", ".join(extra))

    if args.show_stale:
        print("\n==== Stale Narratives (by ticker) ====")
        any_stale = False
        for ticker in sorted(staleness_by_ticker.keys()):
            info = staleness_by_ticker[ticker]
            bucket = info["bucket"]
            if bucket in ("STALE", "WARNING", "CRITICAL"):
                any_stale = True
                latest = info["latest_as_of"].isoformat() if info["latest_as_of"] else "N/A"
                days = info["days"]
                print(
                    f"{ticker}: {bucket}, latest_as_of={latest}, "
                    f"days_since_update={days}"
                )
        if not any_stale:
            print("No stale narratives by current thresholds.")

    if args.show_incomplete:
        print("\n==== Incomplete Narratives (by ticker) ====")
        any_incomplete = False
        for ticker in sorted(completeness_by_ticker.keys()):
            stats = completeness_by_ticker[ticker]
            ratio = stats["completeness_ratio"]
            if ratio is not None and ratio < 1.0:
                any_incomplete = True
                print(
                    f"{ticker}: completeness_ratio={ratio:.2%}, "
                    f"missing sentiment_raw_text={stats['missing_sentiment_raw_text']}, "
                    f"missing why_it_matters={stats['missing_why_it_matters']}, "
                    f"missing narrative_type={stats['missing_narrative_type']}, "
                    f"missing tags={stats['missing_tags']}, "
                    f"missing confidence_reason={stats['missing_confidence_reason']}"
                )
        if not any_incomplete:
            print("All tickers have fully complete non-required fields (for the 5 tracked fields).")

    if args.show_integrity:
        print("\n==== Integrity Issues (per row) ====")
        if not integrity_rows:
            print("No integrity issues found in narratives table.")
        else:
            for row in integrity_rows:
                issues_str = ", ".join(row["issues"])
                print(
                    f"rowid={row['rowid']}, ticker={row['ticker'] or 'N/A'}, "
                    f"issues=[{issues_str}], "
                    f"consensus_view={row['consensus_view']}, "
                    f"our_view={row['our_view']}, "
                    f"perception_gap={row['perception_gap']}, "
                    f"confidence_in_gap={row['confidence_in_gap']}, "
                    f"as_of={row['as_of']}"
                )

    if args.export:
        export_diagnostics_csv(
            args.export,
            companies_set=companies_set,
            narrative_set=narrative_set,
            staleness_by_ticker=staleness_by_ticker,
            completeness_by_ticker=completeness_by_ticker,
            per_ticker_stats=per_ticker_stats,
        )
        print(f"\n[OK] Exported narrative diagnostics to {args.export}")

    print("\nSlice 6C-2 diagnostics complete.")


if __name__ == "__main__":
    main()
