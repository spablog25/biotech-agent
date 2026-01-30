# Biotech Agent – Catalyst System

# This canvas will hold the core pieces for the hybrid catalyst engine:
# - data/catalysts.csv schema (as a comment block)
# - scripts/fetch_catalysts.py (hybrid: suggest catalysts)
# - scripts/review_catalysts.py (for weekly confirmation workflow)
# - utils/catalyst_utils.py (parsing, validation helpers)
#
# ---
# data/catalysts.csv (schema as reference)
# ticker,catalyst_id,trial_id,catalyst_type,phase,description,expected_date,confidence,source,status,notes,last_reviewed
#
# - ticker: stock ticker symbol, e.g. IONS, NTLA
# - catalyst_id: stable ID you define, e.g. IONS_TTR_P3_1 or NTLA_HAE_P2_2026
# - trial_id: optional trial identifier (e.g. NCT number) if known
# - catalyst_type: e.g. PH2_TOPLINE, PH3_TOPLINE, PDUFA, ADCOM, RnD_DAY, INTERIM, LABEL_EXPANSION
# - phase: numeric/short phase string, e.g. 1, 1/2, 2, 2b, 3, Post
# - description: human-readable summary of the catalyst
# - expected_date: free-form date or quarter, e.g. 2026-03-31 or 2026H1 or 2025Q4
# - confidence: 0.0–1.0 subjective confidence the date/timing is roughly right
# - source: where you got the timing from (IR deck, CT.gov, BPC, 10-K, etc.)
# - status: e.g. PLANNED, CONFIRMED, SLIPPED, COMPLETED_POS, COMPLETED_NEG, CANCELLED
# - notes: extra free-text detail
# - last_reviewed: date you last consciously touched/validated this row
#
# ---
# scripts/fetch_catalysts.py (scaffold)
# - Reads data/companies.csv
# - Writes data/catalysts_suggested.csv with one blank row per ticker
#   so you can start filling in real catalysts manually while we
#   incrementally add automation.

from __future__ import annotations

import csv
from pathlib import Path

from utils.config import get_data_dir
from utils.logging_utils import get_logger

logger = get_logger(__name__)


def get_catalysts_suggested_path() -> Path:
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "catalysts_suggested.csv"


def build_empty_suggested_from_companies() -> Path:
    """Create catalysts_suggested.csv with one empty row per ticker.

    This is the first step in the hybrid catalyst workflow:
    - You run this script to generate a structured CSV.
    - You then research and fill in real catalysts per ticker.
    - Later, automation will propose rows here instead of blanks.
    """
    data_dir = get_data_dir()
    companies_path = data_dir / "companies.csv"
    out_path = get_catalysts_suggested_path()

    if not companies_path.exists():
        raise FileNotFoundError(f"companies.csv not found at {companies_path}")

    logger.info(f"Loading companies from {companies_path}")
    with companies_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        tickers = [row["ticker"].strip() for row in reader if row.get("ticker")]

    logger.info(f"Preparing blank catalyst suggestions for {len(tickers)} tickers")

    header = [
        "ticker",
        "catalyst_id",
        "trial_id",
        "catalyst_type",
        "phase",
        "description",
        "expected_date",
        "confidence",
        "source",
        "status",
        "notes",
        "last_reviewed",
    ]

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        for ticker in tickers:
            writer.writerow({
                "ticker": ticker,
                "status": "PLANNED",
                "confidence": "",
                "notes": "",
            })

    logger.info(f"Wrote catalysts_suggested.csv to {out_path}")
    return out_path


def main() -> None:
    logger.info("Building initial catalysts_suggested.csv from companies.csv...")
    out_path = build_empty_suggested_from_companies()
    logger.info(f"Done. You can now open and fill: {out_path}")


if __name__ == "__main__":
    main()
