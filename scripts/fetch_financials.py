"""fetch_financials.py

Module to enrich `data/companies.csv` with live market data
and save the result as `data/companies_enriched.csv`.

Run with:
    python -m scripts.fetch_financials

This script:
- Loads your current companies universe from `data/companies.csv`.
- For each ticker, calls `utils.finance.fetch_basic_financials`.
- Merges those results into the DataFrame.
- Writes `data/companies_enriched.csv` (atomic write).
"""


from __future__ import annotations

import os
from pathlib import Path
from typing import List

import pandas as pd


from utils.config import get_data_dir
from utils.finance import fetch_basic_financials
from utils.logging_utils import get_logger
import sqlite3
from datetime import datetime
from utils.config import get_project_root  # you already import get_data_dir; this adds root
logger = get_logger(__name__)


def _atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    """
    Write a CSV atomically: write to temp file, then rename.

    This reduces the chance of ending up with a half-written file
    if something goes wrong mid-write.
    """
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp_path, index=False)
    os.replace(tmp_path, path)
    logger.info(f"Wrote CSV atomically to {path}")

def _write_financial_snapshots_to_db(df: pd.DataFrame, run_id: str) -> None:
    """
    Append one row per ticker into the financial_snapshots table.

    We intentionally keep this simple: price/market_cap/volume/52w range.
    More fields can be added later without changing the call site.
    """
    db_path = get_project_root() / "db" / "biotech_agent.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"Writing financial snapshots to DB at {db_path} (run_id={run_id})")
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        as_of = datetime.utcnow().strftime("%Y-%m-%d")

        # Ensure required columns exist; if they don't, just treat them as None
        columns = df.columns

        for _, row in df.iterrows():
            ticker = str(row["ticker"])
            price = float(row["price"]) if "price" in columns and pd.notna(row["price"]) else None
            market_cap = float(row["market_cap"]) if "market_cap" in columns and pd.notna(row["market_cap"]) else None
            volume = float(row["volume"]) if "volume" in columns and pd.notna(row["volume"]) else None
            fifty_two_week_high = float(row["fifty_two_week_high"]) if "fifty_two_week_high" in columns and pd.notna(row["fifty_two_week_high"]) else None
            fifty_two_week_low = float(row["fifty_two_week_low"]) if "fifty_two_week_low" in columns and pd.notna(row["fifty_two_week_low"]) else None
            currency = str(row["currency"]) if "currency" in columns and pd.notna(row["currency"]) else None
            source = str(row["source"]) if "source" in columns and pd.notna(row["source"]) else None

            cur.execute(
                """
                INSERT INTO financial_snapshots (
                    run_id, as_of, ticker, price, market_cap,
                    volume, fifty_two_week_high, fifty_two_week_low,
                    currency, source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    run_id,
                    as_of,
                    ticker,
                    price,
                    market_cap,
                    volume,
                    fifty_two_week_high,
                    fifty_two_week_low,
                    currency,
                    source,
                ),
            )

        conn.commit()
        logger.info("Financial snapshots written to DB successfully.")
    finally:
        conn.close()
        logger.info("SQLite connection (financial snapshots) closed.")

def enrich_companies() -> Path:
    """
    Load `companies.csv`, fetch basic financials for each ticker,
    and save an enriched CSV.

    Returns
    -------
    Path
        Path to the enriched CSV file.
    """
    data_dir = get_data_dir()
    src_path = data_dir / "companies.csv"
    out_path = data_dir / "companies_enriched.csv"

    if not src_path.exists():
        raise FileNotFoundError(f"companies.csv not found at {src_path}")

    logger.info(f"Loading companies from {src_path}")
    df = pd.read_csv(src_path)

    if "ticker" not in df.columns:
        raise ValueError("Expected a 'ticker' column in companies.csv")

    tickers: List[str] = df["ticker"].astype(str).tolist()
    logger.info(f"Found {len(tickers)} tickers: {tickers}")

    records = []
    for ticker in tickers:
        try:
            bf = fetch_basic_financials(ticker)
            records.append(bf.to_dict())
        except Exception as exc:
            logger.error(f"Failed to fetch financials for {ticker}: {exc}")
            # still append something so the join doesn't break
            records.append({"ticker": ticker})

    fin_df = pd.DataFrame.from_records(records)

    # Merge on 'ticker'
    logger.info("Merging financial data into companies DataFrame")
    merged = df.merge(fin_df, on="ticker", how="left", suffixes=("", "_fin"))

    _atomic_write_csv(merged, out_path)
    # Write snapshot to SQLite for historical tracking
    run_id = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    _write_financial_snapshots_to_db(merged, run_id=run_id)
    logger.info(f"Enriched companies file written to: {out_path}")

    return out_path


def main() -> None:
    logger.info("Starting financial enrichment pipeline...")
    out_path = enrich_companies()
    logger.info(f"Financial enrichment complete. Output: {out_path}")


if __name__ == "__main__":
    main()
