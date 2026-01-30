"""
scripts/universe_summary.py

Read-only summary of the Biotech Agent universe.

- Loads data/universe_companies.csv
- Prints universe size and counts by tier
- Performs basic sanity checks:
    * duplicate tickers within the universe file
    * invalid universe_tier values
    * (optional) missing from companies_master.csv, if present

Usage (from project root):

    python -m scripts.universe_summary
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Tuple

import csv


# Paths are relative to project root (C:\dev\biotech-agent)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

UNIVERSE_CSV = DATA_DIR / "universe_companies.csv"
COMPANIES_MASTER_CSV = DATA_DIR / "companies_master.csv"

ALLOWED_TIERS = {"CORE", "WATCH", "LOW"}


def load_universe() -> List[dict]:
    if not UNIVERSE_CSV.exists():
        print(f"[ERROR] Universe file not found: {UNIVERSE_CSV}", file=sys.stderr)
        sys.exit(1)

    rows: List[dict] = []
    with UNIVERSE_CSV.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required_cols = {"ticker", "name", "universe_tier"}
        missing = required_cols - set(reader.fieldnames or [])
        if missing:
            print(f"[ERROR] Universe file is missing required columns: {sorted(missing)}", file=sys.stderr)
            sys.exit(1)

        for raw in reader:
            # Normalize core fields
            ticker = (raw.get("ticker") or "").strip().upper()
            name = (raw.get("name") or "").strip()
            tier = (raw.get("universe_tier") or "").strip().upper()

            row = dict(raw)
            row["ticker"] = ticker
            row["name"] = name
            row["universe_tier"] = tier

            rows.append(row)

    return rows


def load_companies_master_tickers() -> set[str]:
    """
    Optional helper: returns the set of tickers in companies_master.csv
    If the file does not exist yet, returns an empty set and prints a notice.
    """
    if not COMPANIES_MASTER_CSV.exists():
        print(f"[INFO] companies_master.csv not found at {COMPANIES_MASTER_CSV}. "
              f"Universe tickers will not be cross-checked.", file=sys.stderr)
        return set()

    tickers: set[str] = set()
    with COMPANIES_MASTER_CSV.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if "ticker" not in (reader.fieldnames or []):
            print("[WARN] companies_master.csv has no 'ticker' column. Skipping cross-check.",
                  file=sys.stderr)
            return set()

        for row in reader:
            ticker = (row.get("ticker") or "").strip().upper()
            if ticker:
                tickers.add(ticker)

    return tickers


def analyze_universe(rows: List[dict]) -> Tuple[dict, dict, dict]:
    """
    Returns:
        tier_counts: dict[str, int]
        tier_issues: dict[str, List[str]]  # ticker -> invalid tier
        duplicate_tickers: dict[str, int]  # ticker -> count
    """
    tier_counts: dict[str, int] = {"CORE": 0, "WATCH": 0, "LOW": 0}
    tier_issues: dict[str, List[str]] = {}
    ticker_counts: dict[str, int] = {}

    for row in rows:
        ticker = row["ticker"]
        tier = row["universe_tier"]

        # Count tiers (only for valid tiers)
        if tier in ALLOWED_TIERS:
            tier_counts[tier] = tier_counts.get(tier, 0) + 1
        else:
            # Record invalid tiers
            tier_issues.setdefault(ticker, []).append(tier or "<blank>")

        # Count ticker occurrences
        if ticker:
            ticker_counts[ticker] = ticker_counts.get(ticker, 0) + 1

    # Find duplicates
    duplicates = {t: c for t, c in ticker_counts.items() if c > 1}

    return tier_counts, tier_issues, duplicates


def cross_check_with_companies_master(universe_rows: List[dict]) -> List[str]:
    """
    Returns list of universe tickers that are NOT present in companies_master.csv.
    If companies_master is missing or unreadable, returns an empty list.
    """
    cm_tickers = load_companies_master_tickers()
    if not cm_tickers:
        return []

    missing: List[str] = []
    for row in universe_rows:
        ticker = row["ticker"]
        if ticker and ticker not in cm_tickers:
            missing.append(ticker)

    # Deduplicate while preserving order
    seen: set[str] = set()
    uniq_missing: List[str] = []
    for t in missing:
        if t not in seen:
            uniq_missing.append(t)
            seen.add(t)

    return uniq_missing


def print_summary(universe_rows: List[dict]) -> None:
    size = len(universe_rows)
    tier_counts, tier_issues, duplicates = analyze_universe(universe_rows)
    missing_from_cm = cross_check_with_companies_master(universe_rows)

    print("==== Biotech Agent – Universe Summary ====\n")
    print(f"Universe file       : {UNIVERSE_CSV}")
    print(f"Universe size       : {size}\n")

    print("By tier:")
    for tier in ("CORE", "WATCH", "LOW"):
        print(f"  {tier:<12}: {tier_counts.get(tier, 0)}")
    print()

    # Diagnostics
    print("Diagnostic checks:")

    if duplicates:
        print("  [WARN] Duplicate tickers found in universe_companies.csv:")
        for t, c in sorted(duplicates.items()):
            print(f"         - {t} appears {c} times")
    else:
        print("  ✔ No duplicate tickers within universe_companies.csv")

    if tier_issues:
        print("  [WARN] Invalid universe_tier values detected:")
        for t, bad_vals in tier_issues.items():
            vals_str = ", ".join(sorted(set(bad_vals)))
            print(f"         - {t}: {vals_str}")
    else:
        print("  ✔ All universe_tier values are valid (CORE/WATCH/LOW)")

    if missing_from_cm:
        print("  [WARN] Universe tickers missing from companies_master.csv:")
        for t in missing_from_cm:
            print(f"         - {t}")
        print("        (Run scripts.build_company_master after adding new companies.)")
    else:
        print("  ✔ All universe tickers are present in companies_master.csv "
              "(or companies_master not available)")

    print("\nSample (first 10 rows):")
    header = f"{'Ticker':<8} {'Tier':<8} Name"
    print(f"  {header}")
    print("  " + "-" * len(header))
    for row in universe_rows[:10]:
        print(f"  {row['ticker']:<8} {row['universe_tier']:<8} {row['name']}")


def main() -> None:
    rows = load_universe()
    if not rows:
        print("[WARN] Universe file has no rows.", file=sys.stderr)
    print_summary(rows)


if __name__ == "__main__":
    main()
