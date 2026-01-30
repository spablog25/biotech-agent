"""
Biotech Agent — Slice 9B1
Trial Coverage Diagnostics (READ-ONLY)

- Canonical universe: data/universe_companies.csv
- Canonical trials DB: db/biotech_agent.db (table: trials)
- MVTR rule (locked):
    required: trial_id, ticker, source, and (phase OR status)
- Output:
    prints summary + writes data/trial_coverage_report.csv (optional)
"""

from __future__ import annotations

import argparse
import csv
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple


REPO_ROOT = Path(__file__).resolve().parents[1]


# ----------------------------
# Utilities
# ----------------------------

def _norm_str(x: Optional[str]) -> str:
    if x is None:
        return ""
    return str(x).strip()


def _is_nonempty(x: Optional[str]) -> bool:
    return bool(_norm_str(x))


def _parse_date_best_effort(s: str) -> Optional[datetime]:
    """
    Best-effort parser for last_update (TEXT).
    Prefers YYYY-MM-DD, but tolerates MM/DD/YYYY, timestamps, etc.
    Returns naive UTC datetime (timezone-aware UTC).
    """
    s = _norm_str(s)
    if not s:
        return None

    # 1) ISO-ish YYYY-MM-DD
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        pass

    # 2) Common US format MM/DD/YYYY
    for fmt in ("%m/%d/%Y", "%m/%d/%y"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except Exception:
            pass

    # 3) Fallback: try YYYY/MM/DD
    for fmt in ("%Y/%m/%d", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except Exception:
            pass

    return None


def _months_diff(now: datetime, past: datetime) -> float:
    # rough month diff; enough for bucketing
    delta_days = (now - past).total_seconds() / 86400.0
    return delta_days / 30.4375


def _staleness_bucket(latest: Optional[datetime]) -> str:
    if latest is None:
        return "UNKNOWN"
    now = datetime.now(timezone.utc)
    m = _months_diff(now, latest)
    if m <= 6:
        return "<=6mo"
    if m <= 12:
        return "6-12mo"
    return ">12mo"


# ----------------------------
# Domain
# ----------------------------

@dataclass(frozen=True)
class UniverseRow:
    ticker: str
    universe_tier: str


@dataclass
class CoverageRow:
    ticker: str
    universe_tier: str
    trial_count_total: int
    mvtr_count: int
    has_coverage: str  # Y/N
    missing_reason: str
    phases_present: str
    statuses_present: str
    latest_last_update: str
    staleness_bucket: str
    source_set: str


def load_universe(universe_csv: Path) -> List[UniverseRow]:
    rows: List[UniverseRow] = []
    with universe_csv.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"ticker", "universe_tier"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(
                f"Universe CSV missing required columns {required}. "
                f"Found: {reader.fieldnames}"
            )
        for r in reader:
            t = _norm_str(r.get("ticker"))
            tier = _norm_str(r.get("universe_tier"))
            if t:
                rows.append(UniverseRow(ticker=t, universe_tier=tier))
    return rows


def fetch_trials(con: sqlite3.Connection) -> List[dict]:
    # READ-ONLY: select only
    cur = con.execute("""
        SELECT
            trial_id,
            ticker,
            phase,
            status,
            last_update,
            source
        FROM trials
    """)
    cols = [d[0] for d in cur.description]
    out: List[dict] = []
    for row in cur.fetchall():
        out.append({cols[i]: row[i] for i in range(len(cols))})
    return out


def mvtr_ok(tr: dict) -> bool:
    trial_id = _norm_str(tr.get("trial_id"))
    ticker = _norm_str(tr.get("ticker"))
    source = _norm_str(tr.get("source"))
    phase = _norm_str(tr.get("phase"))
    status = _norm_str(tr.get("status"))
    if not (trial_id and ticker and source):
        return False
    if not (phase or status):
        return False
    return True


def run_diagnostics(
    universe_csv: Path,
    db_path: Path,
    export_csv: Optional[Path],
) -> Tuple[List[CoverageRow], Dict[str, int]]:
    universe = load_universe(universe_csv)
    tier_counts: Dict[str, int] = {}
    for u in universe:
        tier_counts[u.universe_tier] = tier_counts.get(u.universe_tier, 0) + 1

    con = sqlite3.connect(str(db_path))
    try:
        trials = fetch_trials(con)
    finally:
        con.close()

    # Index trials by ticker
    trials_by_ticker: Dict[str, List[dict]] = {}
    for tr in trials:
        t = _norm_str(tr.get("ticker"))
        if not t:
            continue
        trials_by_ticker.setdefault(t, []).append(tr)

    # Build report rows (one per universe ticker)
    report: List[CoverageRow] = []

    # For distribution summaries
    phase_dist: Dict[str, int] = {}
    status_dist: Dict[str, int] = {}

    for u in universe:
        t = u.ticker
        tier = u.universe_tier
        t_trials = trials_by_ticker.get(t, [])
        total = len(t_trials)

        mvtrs = [tr for tr in t_trials if mvtr_ok(tr)]
        mvtr_count = len(mvtrs)

        has_cov = "Y" if mvtr_count >= 1 else "N"
        if total == 0:
            missing_reason = "NO_ROWS"
        elif mvtr_count == 0:
            missing_reason = "NO_MVTR_PHASE_AND_STATUS_MISSING_OR_REQUIRED_FIELDS"
        else:
            missing_reason = ""

        phases = sorted({ _norm_str(tr.get("phase")) for tr in mvtrs if _is_nonempty(tr.get("phase")) })
        statuses = sorted({ _norm_str(tr.get("status")) for tr in mvtrs if _is_nonempty(tr.get("status")) })
        sources = sorted({ _norm_str(tr.get("source")) for tr in mvtrs if _is_nonempty(tr.get("source")) })

        # latest last_update among MVTRs
        parsed_dates = []
        raw_dates = []
        for tr in mvtrs:
            lu = _norm_str(tr.get("last_update"))
            if lu:
                raw_dates.append(lu)
                dt = _parse_date_best_effort(lu)
                if dt:
                    parsed_dates.append(dt)

        latest_dt = max(parsed_dates) if parsed_dates else None
        latest_raw = max(raw_dates) if raw_dates else ""
        latest_str = latest_dt.strftime("%Y-%m-%d") if latest_dt else latest_raw

        bucket = _staleness_bucket(latest_dt) if latest_dt else ("UNPARSEABLE" if latest_raw else "UNKNOWN")

        # update distributions (MVTR rows only; exclude empty)
        for p in phases:
            phase_dist[p] = phase_dist.get(p, 0) + sum(1 for tr in mvtrs if _norm_str(tr.get("phase")) == p)
        for s in statuses:
            status_dist[s] = status_dist.get(s, 0) + sum(1 for tr in mvtrs if _norm_str(tr.get("status")) == s)

        report.append(CoverageRow(
            ticker=t,
            universe_tier=tier,
            trial_count_total=total,
            mvtr_count=mvtr_count,
            has_coverage=has_cov,
            missing_reason=missing_reason,
            phases_present="|".join(phases),
            statuses_present="|".join(statuses),
            latest_last_update=latest_str,
            staleness_bucket=bucket,
            source_set="|".join(sources),
        ))

    # Export CSV if requested
    if export_csv:
        export_csv.parent.mkdir(parents=True, exist_ok=True)
        with export_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([
                "ticker",
                "universe_tier",
                "trial_count_total",
                "mvtr_count",
                "has_coverage",
                "missing_reason",
                "phases_present",
                "statuses_present",
                "latest_last_update",
                "staleness_bucket",
                "source_set",
            ])
            for r in report:
                w.writerow([
                    r.ticker,
                    r.universe_tier,
                    r.trial_count_total,
                    r.mvtr_count,
                    r.has_coverage,
                    r.missing_reason,
                    r.phases_present,
                    r.statuses_present,
                    r.latest_last_update,
                    r.staleness_bucket,
                    r.source_set,
                ])

    # Return report + distributions for printing
    # Distributions are secondary; main acceptance is gaps + counts.
    return report, tier_counts


def main() -> int:
    p = argparse.ArgumentParser(description="Trial Coverage Diagnostics (Slice 9B1, read-only)")
    p.add_argument("--universe", default=str(REPO_ROOT / "data" / "universe_companies.csv"))
    p.add_argument("--db", default=str(REPO_ROOT / "db" / "biotech_agent.db"))
    p.add_argument("--export", default=str(REPO_ROOT / "data" / "trial_coverage_report.csv"))
    p.add_argument("--no-export", action="store_true", help="Do not write CSV export")
    args = p.parse_args()

    universe_csv = Path(args.universe)
    db_path = Path(args.db)
    export_csv = None if args.no_export else Path(args.export)

    report, tier_counts = run_diagnostics(universe_csv, db_path, export_csv)

    # Print headline summary
    total_universe = len(report)
    print("==== Trial Coverage Diagnostics (Slice 9B1) ====")
    print(f"Universe file : {universe_csv}")
    print(f"Universe size : {total_universe}")
    print("By tier:")
    for tier, n in sorted(tier_counts.items()):
        print(f"  {tier:10}: {n}")
    print("")
    print(f"Trials DB     : {db_path}")
    print("Trials table  : trials")
    print("")

    # Coverage by tier
    print("Coverage (MVTR) by tier:")
    tiers = sorted({r.universe_tier for r in report})
    for tier in tiers:
        rows = [r for r in report if r.universe_tier == tier]
        covered = sum(1 for r in rows if r.has_coverage == "Y")
        gaps = len(rows) - covered
        print(f"  {tier:10}: covered {covered} / {len(rows)} | gaps {gaps}")

    # CORE gaps list
    core_gaps = sorted([r.ticker for r in report if r.universe_tier == "CORE" and r.has_coverage == "N"])
    print("")
    print(f"CORE gaps (0 MVTR): {len(core_gaps)}")
    for t in core_gaps:
        print(f"  - {t}")

    # All gaps list
    all_gaps = sorted([r.ticker for r in report if r.has_coverage == "N"])
    print("")
    print(f"All universe gaps (0 MVTR): {len(all_gaps)}")
    # print first N to keep console readable
    N = 50
    for t in all_gaps[:N]:
        print(f"  - {t}")
    if len(all_gaps) > N:
        print(f"  ... ({len(all_gaps) - N} more)")

    if export_csv:
        print("")
        print(f"Export written: {export_csv}")

    print("=============================================")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
