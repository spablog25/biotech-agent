from pathlib import Path
from datetime import datetime
import pandas as pd


# Paths are all resolved relative to this file so that you can run:
#   python -m scripts.build_company_master
# from the project root (C:\dev\biotech-agent).
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

COMPANIES_ENRICHED_PATH = DATA_DIR / "companies_enriched.csv"
CATALYSTS_PATH = DATA_DIR / "catalysts.csv"
OUTPUT_PATH = DATA_DIR / "companies_master.csv"


def load_companies_enriched() -> pd.DataFrame:
    """
    Load the companies_enriched.csv file and validate that the columns
    needed for the master view are present.

    Expected columns in data/companies_enriched.csv:
        - ticker
        - name
        - platform
        - category
        - price
        - market_cap
        - fifty_two_week_high
        - fifty_two_week_low
    """
    if not COMPANIES_ENRICHED_PATH.exists():
        raise SystemExit(f"Missing input file: {COMPANIES_ENRICHED_PATH}")

    df = pd.read_csv(COMPANIES_ENRICHED_PATH)

    required_cols = [
        "ticker",
        "name",
        "platform",
        "category",
        "price",
        "market_cap",
        "fifty_two_week_high",
        "fifty_two_week_low",
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise SystemExit(
            "companies_enriched.csv is missing required columns: "
            + ", ".join(missing)
        )

    # Keep only the core columns needed for the master view.
    return df[required_cols].copy()


def load_primary_catalysts(today: datetime | None = None) -> pd.DataFrame:
    """
    Load catalysts.csv and compute the *primary* catalyst for each ticker.

    We define the primary catalyst as:
      - The earliest *future* catalyst by expected_date for that ticker.

    Expected columns in data/catalysts.csv (extra columns are fine, ignored):
        - ticker
        - catalyst_id
        - catalyst_type
        - phase
        - description
        - expected_date   (ISO-ish date string: 'YYYY-MM-DD', etc.)
        - confidence
        - (plus optional: source, status, notes, last_reviewed, ...)

    Returns a DataFrame with one row per ticker and columns:
        - ticker
        - primary_catalyst_id
        - primary_catalyst_type
        - primary_catalyst_phase
        - primary_catalyst_description
        - primary_catalyst_expected_date
        - primary_catalyst_confidence
    """
    if not CATALYSTS_PATH.exists():
        raise SystemExit(f"Missing input file: {CATALYSTS_PATH}")

    df = pd.read_csv(CATALYSTS_PATH)

    required_cols = [
        "ticker",
        "catalyst_id",
        "catalyst_type",
        "phase",
        "description",
        "expected_date",
        "confidence",
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise SystemExit(
            "catalysts.csv is missing required columns: " + ", ".join(missing)
        )

    # Normalise ticker symbols (strip whitespace, upper-case).
    df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()

    # Parse expected_date -> datetime; drop rows we can't interpret.
    df["expected_date_parsed"] = pd.to_datetime(
        df["expected_date"], errors="coerce"
    )
    df = df.dropna(subset=["expected_date_parsed"])

    # Decide what "today" is for the purpose of "future" catalysts.
    if today is None:
        today_ts = pd.Timestamp.today().normalize()
    else:
        today_ts = pd.Timestamp(today.date())

    # Keep only catalysts whose expected date is today or in the future.
    future = df[df["expected_date_parsed"] >= today_ts].copy()

    if future.empty:
        # All catalysts may be historical; return an empty frame with the
        # correct schema so the merge still works.
        return pd.DataFrame(
            columns=[
                "ticker",
                "primary_catalyst_id",
                "primary_catalyst_type",
                "primary_catalyst_phase",
                "primary_catalyst_description",
                "primary_catalyst_expected_date",
                "primary_catalyst_confidence",
            ]
        )

    # Sort by ticker + expected_date so the earliest future catalyst
    # per ticker comes first.
    future = future.sort_values(["ticker", "expected_date_parsed"])

    # For each ticker, pick the *first* row (earliest expected_date_parsed).
    idx = future.groupby("ticker")["expected_date_parsed"].idxmin()
    primary = future.loc[idx].copy()

    # Rename columns into the "primary_*" schema that the master table wants.
    primary = primary.rename(
        columns={
            "catalyst_id": "primary_catalyst_id",
            "catalyst_type": "primary_catalyst_type",
            "phase": "primary_catalyst_phase",
            "description": "primary_catalyst_description",
            "expected_date": "primary_catalyst_expected_date",
            "confidence": "primary_catalyst_confidence",
        }
    )

    # Trim to only the columns we want to merge into the master view.
    primary_cols = [
        "ticker",
        "primary_catalyst_id",
        "primary_catalyst_type",
        "primary_catalyst_phase",
        "primary_catalyst_description",
        "primary_catalyst_expected_date",
        "primary_catalyst_confidence",
    ]
    return primary[primary_cols].copy()


def build_company_master(today: datetime | None = None) -> pd.DataFrame:
    """
    Construct the companies_master DataFrame by joining:

        companies_enriched  (one row per ticker)
    with
        primary_catalysts   (at most one row per ticker)

    The join key is 'ticker'. The result is one row per ticker with
    the master fields requested in the Slice 3 spec.
    """
    companies = load_companies_enriched()
    primary_catalysts = load_primary_catalysts(today=today)

    # Normalise ticker symbols on the companies side as well.
    companies["ticker"] = companies["ticker"].astype(str).str.strip().str.upper()

    # Left join so every company stays, even if it has no future catalyst.
    master = companies.merge(primary_catalysts, on="ticker", how="left")

    return master


def main() -> None:
    """
    Entry point when running:

        python -m scripts.build_company_master

    This will:
      1. Read data/companies_enriched.csv
      2. Read data/catalysts.csv
      3. Compute the primary catalyst per ticker
      4. Write data/companies_master.csv

    The output file will always be overwritten atomically.
    """
    master = build_company_master()

    # Ensure the data directory exists.
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Write to a temporary file first, then move into place.
    tmp_path = OUTPUT_PATH.with_suffix(".tmp.csv")
    master.to_csv(tmp_path, index=False)
    tmp_path.replace(OUTPUT_PATH)

    print(f"Wrote {len(master)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
