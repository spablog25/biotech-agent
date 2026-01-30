"""finance.py

Financial and market-data helpers for the Biotech Analytics Agent.

Right now this uses `yfinance` as a simple, free data source.
Later, you can swap in CapIQ, Polygon, etc. while keeping the
interface the same.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any

import yfinance as yf

from .logging_utils import get_logger

logger = get_logger(__name__)


@dataclass
class BasicFinancials:
    ticker: str
    price: Optional[float] = None
    currency: Optional[str] = None
    market_cap: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    volume: Optional[float] = None
    source: str = "yfinance"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def fetch_basic_financials(ticker: str) -> BasicFinancials:
    """
    Fetch basic financial information for a single ticker using yfinance.

    Parameters
    ----------
    ticker : str
        The ticker symbol (e.g., "IONS").

    Returns
    -------
    BasicFinancials
        Dataclass with core fields populated. If something fails, fields
        may be None but the object will still be returned.
    """
    logger.info(f"Fetching financials for {ticker!r} via yfinance...")
    t = yf.Ticker(ticker)

    # Use fast_info when possible (fewer API calls, quicker)
    try:
        fast = t.fast_info
    except Exception as exc:
        logger.warning(f"fast_info not available for {ticker}: {exc}")
        fast = {}

    bf = BasicFinancials(ticker=ticker)

    # Price and market cap from fast_info where possible
    try:
        bf.price = float(getattr(fast, "last_price", None) or fast.get("last_price"))
    except Exception:
        try:
            bf.price = float(getattr(fast, "last_close", None) or fast.get("last_close"))
        except Exception:
            bf.price = None

    try:
        bf.market_cap = float(
            getattr(fast, "market_cap", None) or fast.get("market_cap")
        )
    except Exception:
        bf.market_cap = None

    try:
        bf.currency = getattr(fast, "currency", None) or fast.get("currency")
    except Exception:
        bf.currency = None

    try:
        bf.fifty_two_week_high = float(
            getattr(fast, "year_high", None) or fast.get("year_high")
        )
    except Exception:
        bf.fifty_two_week_high = None

    try:
        bf.fifty_two_week_low = float(
            getattr(fast, "year_low", None) or fast.get("year_low")
        )
    except Exception:
        bf.fifty_two_week_low = None

    try:
        bf.volume = float(
            getattr(fast, "last_volume", None) or fast.get("last_volume")
        )
    except Exception:
        bf.volume = None

    # As a fallback, we *could* inspect t.info, but it's slower and sometimes flaky.
    # Leaving it out for now to keep things stable. We can add it later if needed.

    logger.info(
        f"Done: {ticker} price={bf.price}, mkt_cap={bf.market_cap}, "
        f"52w_range=({bf.fifty_two_week_low}, {bf.fifty_two_week_high})"
    )
    return bf
