"""
Command-line entry point for Slice 6 scoring engine.

Usage (from project root: C:\\dev\\biotech-agent):

    python -m scripts.run_scoring

This will:
  - Load config/scoring_config.yaml
  - Load data/companies_master.csv
  - Load db/biotech_agent.db (trials & narratives)
  - Compute scores for each ticker
  - Write data/company_scores.csv
  - Print top-ranked tickers and subscores
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from utils.scoring_engine import ScoringEngine


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Biotech Agent scoring engine (Slice 6).")
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to scoring_config.yaml (default: config/scoring_config.yaml)",
    )
    parser.add_argument(
        "--companies",
        type=str,
        default=None,
        help="Path to companies_master.csv (default: data/companies_master.csv)",
    )
    parser.add_argument(
        "--db",
        type=str,
        default=None,
        help="Path to biotech SQLite DB (default: db/biotech_agent.db)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Path to output company_scores.csv (default: data/company_scores.csv)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of top tickers to display in the console.",
    )

    args = parser.parse_args()

    # Resolve project root as parent of scripts/
    script_path = Path(__file__).resolve()
    project_root = script_path.parents[1]

    config_path = Path(args.config) if args.config else project_root / "config" / "scoring_config.yaml"
    companies_path = Path(args.companies) if args.companies else project_root / "data" / "companies_master.csv"
    db_path = Path(args.db) if args.db else project_root / "db" / "biotech_agent.db"
    output_path = Path(args.output) if args.output else project_root / "data" / "company_scores.csv"

    # Load engine and score
    engine = ScoringEngine.from_yaml(config_path)
    scores_df = engine.score_companies(companies_path, db_path)

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scores_df.to_csv(output_path, index=False)

    # Print summary to console
    top_n = scores_df.head(args.top)

    print("\n=== Biotech Agent – Slice 6 Scoring Results ===")
    print(f"Config:   {config_path}")
    print(f"Input:    {companies_path}")
    print(f"DB:       {db_path}")
    print(f"Output:   {output_path}")
    print(f"Total companies scored: {len(scores_df)}\n")

    display_cols = [
        "ticker",
        "name",
        "total_score",
        "financial_score",
        "trial_score",
        "catalyst_score",
        "perception_score",
    ]
    # Only keep columns that actually exist (defensive)
    display_cols = [c for c in display_cols if c in top_n.columns]

    print(top_n[display_cols].to_string(index=False, float_format=lambda x: f"{x:6.1f}"))


if __name__ == "__main__":
    main()
