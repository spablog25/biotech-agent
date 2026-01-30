"""scripts/scoring_diagnostics.py

Biotech Agent – Slice 6B
Diagnostics & transparency tools for the scoring engine.

Usage (from project root):

    python -m scripts.scoring_diagnostics

    # Optional: compare two different score runs
    python -m scripts.scoring_diagnostics \
        --old data/company_scores_v1.0.csv \
        --new data/company_scores_v1.1.csv

This script:
- Loads a scores CSV (defaults to data/company_scores.csv).
- Prints Top 10 by each component.
- Shows distribution stats for key scores.
- Optionally compares rank changes between two versions.
"""

from __future__ import annotations

import argparse
import os
from typing import Optional

import pandas as pd


DEFAULT_SCORES_PATH = "data/company_scores.csv"


def load_scores(path: Optional[str], default_path: str = DEFAULT_SCORES_PATH) -> pd.DataFrame:
    """Load scores CSV from a given path or a default location.

    Raises FileNotFoundError if neither exists.
    """
    if path:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Scores file not found at {path!r}")
        return pd.read_csv(path)

    if os.path.exists(default_path):
        return pd.read_csv(default_path)

    raise FileNotFoundError(f"Scores file not found at {default_path!r}")


def show_top10_by_component(df: pd.DataFrame) -> None:
    """Print Top 10 tickers by each score component.

    Components expected (if present):
    - financial_score
    - trial_score
    - catalyst_score
    - perception_score
    - total_score
    """
    components = [
        "financial_score",
        "trial_score",
        "catalyst_score",
        "perception_score",
        "total_score",
    ]

    for col in components:
        if col not in df.columns:
            continue

        print(f"\n=== Top 10 by {col} ===")
        subset = df[["ticker", col]].sort_values(col, ascending=False).head(10)
        # to_string gives a clean terminal table
        print(subset.to_string(index=False))


def show_distributions(df: pd.DataFrame) -> None:
    """Print summary statistics for key score columns."""
    components = [
        "financial_score",
        "trial_score",
        "catalyst_score",
        "perception_score",
        "total_score",
    ]

    available = [c for c in components if c in df.columns]
    if not available:
        print("No known score columns found for distribution analysis.")
        return

    print("\n=== Score Distributions (summary stats) ===")
    print(
        df[available].describe(percentiles=[0.1, 0.25, 0.5, 0.75, 0.9])
    )


def compare_versions(old_df: pd.DataFrame, new_df: pd.DataFrame) -> None:
    """Compare rank changes between two score runs.

    Focuses on total_score and reports:
    - Top 10 upward movers (biggest positive rank_change)
    - Top 10 downward movers (biggest negative rank_change)
    """
    key = "ticker"
    col = "total_score"

    if col not in old_df.columns or col not in new_df.columns:
        print("Cannot compare versions: total_score not present in one of the files.")
        return

    # Prepare old rankings
    old = (
        old_df[[key, col]]
        .dropna()
        .sort_values(col, ascending=False)
        .reset_index(drop=True)
    )
    old["old_rank"] = old.index + 1

    # Prepare new rankings
    new = (
        new_df[[key, col]]
        .dropna()
        .sort_values(col, ascending=False)
        .reset_index(drop=True)
    )
    new["new_rank"] = new.index + 1

    merged = old.merge(new, on=key, suffixes=("_old", "_new"))
    merged["rank_change"] = merged["old_rank"] - merged["new_rank"]

    # Positive rank_change: moved up (better rank in new)
    movers_up = merged.sort_values("rank_change", ascending=False)
    print("\n=== Top 10 Upward Movers (better rank in new version) ===")
    print(
        movers_up.head(10)[[key, "old_rank", "new_rank", "rank_change"]]
        .to_string(index=False)
    )

    # Negative rank_change: moved down (worse rank in new)
    movers_down = merged.sort_values("rank_change", ascending=True)
    print("\n=== Top 10 Downward Movers (worse rank in new version) ===")
    print(
        movers_down.head(10)[[key, "old_rank", "new_rank", "rank_change"]]
        .to_string(index=False)
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Biotech Agent – scoring diagnostics and version comparison.",
    )
    parser.add_argument(
        "--old",
        help="Path to old scores CSV (e.g., data/company_scores_v1.0.csv).",
    )
    parser.add_argument(
        "--new",
        help=(
            "Path to new scores CSV (defaults to data/company_scores.csv if "
            "not provided)."
        ),
    )
    args = parser.parse_args()

    # Load the "new" scores (or default)
    new_path = args.new or DEFAULT_SCORES_PATH
    new_df = load_scores(new_path)

    show_top10_by_component(new_df)
    show_distributions(new_df)

    # If an old file is provided, compare versions
    if args.old:
        old_df = load_scores(args.old, default_path=args.old)
        compare_versions(old_df, new_df)


if __name__ == "__main__":
    main()
