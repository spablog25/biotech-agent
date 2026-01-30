"""
utils/scoring_engine.py

Slice 6B – v1.1 scoring engine.

PUBLIC CONTRACT (unchanged from v1.0):
- The main entry point expected by scripts.run_scoring is `score_universe(...)`,
  which takes:
    - companies_df: DataFrame of companies_master
    - trials_df:    DataFrame of trials table (may be empty)
    - narratives_df:DataFrame of narratives table (may be empty)
    - scoring_cfg:  dict for scoring config (config["scoring"])

- Returns: DataFrame of scores with at least:
    ["ticker", "financial_score", "trial_score",
     "catalyst_score", "perception_score", "total_score"]
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import math
import sqlite3
import pandas as pd
import yaml


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    """Clamp x between lo and hi."""
    return max(lo, min(hi, x))


@dataclass
class SeriesStats:
    """Aggregate statistics used for normalization.

    [v1.1 NOTE] We keep this minimal: only store what we actually need,
    currently market_cap_max for linear scaling in case log scaling is off.
    """
    market_cap_max: Optional[float] = None


def compute_series_stats(companies_df: pd.DataFrame, scoring_cfg: Dict) -> SeriesStats:
    """Compute global stats used for normalization (e.g., max market cap)."""
    f_cfg = scoring_cfg["financial"]
    mc_max_cfg = f_cfg.get("market_cap_max", "auto")

    if mc_max_cfg == "auto":
        # [v1.1 CHANGE] We still support auto, but we now:
        #   - ignore NaNs
        #   - guard against empty series
        mc_series = companies_df["market_cap"].dropna()
        market_cap_max = float(mc_series.max()) if not mc_series.empty else 1.0
    else:
        market_cap_max = float(mc_max_cfg)

    return SeriesStats(market_cap_max=market_cap_max)


# ---------------------------------------------------------------------------
# Financial Scoring
# ---------------------------------------------------------------------------

def normalize_market_cap(
    market_cap: Optional[float],
    scoring_cfg: Dict,
    series_stats: SeriesStats,
    default_norm: float,
) -> float:
    """
    Normalize market cap to [0,1].

    [v1.1 CHANGE]
    - Adds optional log scaling controlled by:
        scoring.financial.use_log_market_cap
        scoring.financial.log_market_cap_min/max
    - Still supports the v1.0 linear behavior when log scaling is disabled.
    """
    f_cfg = scoring_cfg["financial"]
    if market_cap is None or market_cap <= 0:
        return default_norm

    use_log = f_cfg.get("use_log_market_cap", False)

    if not use_log:
        # v1.0-style linear scaling
        mc_min = float(f_cfg.get("market_cap_min", 0.0))
        mc_max = float(series_stats.market_cap_max or 1.0)
        if mc_max <= mc_min:
            return default_norm
        return clamp((market_cap - mc_min) / (mc_max - mc_min))

    # v1.1 log scaling for stability across big ranges
    log_mc = math.log10(max(market_cap, 1))
    log_min = float(f_cfg.get("log_market_cap_min", 7.0))
    log_max = float(f_cfg.get("log_market_cap_max", 12.0))
    if log_max <= log_min:
        return default_norm
    return clamp((log_mc - log_min) / (log_max - log_min))


def normalize_price_ratio(
    price: Optional[float],
    fifty_two_week_high: Optional[float],
    scoring_cfg: Dict,
    default_norm: float,
) -> float:
    """
    Normalize price / 52-week-high ratio to [0,1].

    [v1.1 CHANGE]
    - Applies configurable clamping using price_ratio_min/max from config to
      avoid extreme penalties for very low ratios and weird behavior when
      price slightly exceeds the 52-week high.
    """
    f_cfg = scoring_cfg["financial"]

    if price is None or fifty_two_week_high in (None, 0, 0.0):
        return default_norm

    raw_ratio = price / fifty_two_week_high

    pr_min = float(f_cfg.get("price_ratio_min", 0.0))
    pr_max = float(f_cfg.get("price_ratio_max", 1.0))
    if pr_max <= pr_min:
        # Fall back to simple 0–1 clamp
        return clamp(raw_ratio)

    # Clamp the raw ratio into [pr_min, pr_max] and then map to [0,1]
    clamped = clamp(raw_ratio, pr_min, pr_max)
    return (clamped - pr_min) / (pr_max - pr_min)


def compute_financial_score(
    row: pd.Series,
    scoring_cfg: Dict,
    defaults: Dict,
    series_stats: SeriesStats,
) -> float:
    """
    Compute financial_score on a 0–100 scale.

    [v1.1 CHANGE]
    - Uses optional log scaling for market cap.
    - Uses config-defined subweights for market_cap vs price_ratio.
    - Uses clamped price_ratio normalization.
    """
    f_cfg = scoring_cfg["financial"]
    default_norm = defaults.get("financial", 0.5)

    mc_norm = normalize_market_cap(
        market_cap=row.get("market_cap"),
        scoring_cfg=scoring_cfg,
        series_stats=series_stats,
        default_norm=default_norm,
    )

    pr_norm = normalize_price_ratio(
        price=row.get("price"),
        fifty_two_week_high=row.get("fifty_two_week_high"),
        scoring_cfg=scoring_cfg,
        default_norm=default_norm,
    )

    subw = f_cfg.get("subweights", {})
    w_mc = float(subw.get("market_cap", 0.5))
    w_pr = float(subw.get("price_ratio", 0.5))
    total = (w_mc + w_pr) or 1.0
    w_mc /= total
    w_pr /= total

    combined_norm = w_mc * mc_norm + w_pr * pr_norm
    return 100.0 * clamp(combined_norm)


# ---------------------------------------------------------------------------
# Trial Scoring
# ---------------------------------------------------------------------------

def compute_trial_score_for_ticker(
    trials_for_ticker: pd.DataFrame,
    scoring_cfg: Dict,
    defaults: Dict,
) -> float:
    """
    Compute trial_score on a 0–100 scale.

    [v1.1 CHANGE]
    - Uses missing_phase_default when phase is unknown.
    - Applies bad_status_penalty from config more clearly.
    - Clamps final normalized value using min_score / max_score from config.
    """
    t_cfg = scoring_cfg["trial"]
    phase_scores = t_cfg.get("phase_scores", {})
    penalties = t_cfg.get("bad_status_penalty", {})
    missing_phase_default = float(t_cfg.get("missing_phase_default", 0.3))

    if trials_for_ticker is None or trials_for_ticker.empty:
        norm = float(defaults.get("trial", 0.3))
    else:
        best_val = 0.0
        # For now we use the best (max) phase+penalty across all rows
        for _, tr in trials_for_ticker.iterrows():
            phase = tr.get("phase")
            status = tr.get("status")

            base = float(phase_scores.get(phase, missing_phase_default))
            penalty = float(penalties.get(status, 0.0))

            val = base + penalty
            if val > best_val:
                best_val = val

        norm = best_val

    min_s = float(t_cfg.get("min_score", 0.0))
    max_s = float(t_cfg.get("max_score", 1.0))
    norm_clamped = clamp(norm, min_s, max_s)

    return 100.0 * norm_clamped


# ---------------------------------------------------------------------------
# Catalyst Scoring
# ---------------------------------------------------------------------------

def compute_catalyst_score_for_ticker(
    company_row: pd.Series,
    scoring_cfg: Dict,
    defaults: Dict,
) -> float:
    """
    Compute catalyst_score on a 0–100 scale.

    [v1.1 NOTE]
    - Keeps v1.0's simple has_primary vs no_primary behavior.
    - Adds an optional timing hook (currently disabled in config).
    """
    c_cfg = scoring_cfg["catalyst"]

    has_primary = bool(company_row.get("primary_catalyst_id"))
    base = float(c_cfg["has_primary"] if has_primary else c_cfg["no_primary"])

    timing_cfg = c_cfg.get("timing", {})
    if timing_cfg.get("enabled", False):
        # [v1.1 READY HOOK] This will only activate when you add a
        # primary_catalyst_days_to_event field and set timing.enabled = true.
        days_to_event = company_row.get("primary_catalyst_days_to_event")
        if days_to_event is not None:
            soon_days = float(timing_cfg.get("soon_days", 90))
            far_days = float(timing_cfg.get("far_days", 365))
            soon_boost = float(timing_cfg.get("soon_boost", 0.1))
            far_penalty = float(timing_cfg.get("far_penalty", -0.05))

            if days_to_event <= soon_days:
                base += soon_boost
            elif days_to_event >= far_days:
                base += far_penalty

    min_s = float(timing_cfg.get("min_score", 0.0))
    max_s = float(timing_cfg.get("max_score", 1.0))
    norm = clamp(base, min_s, max_s)
    return 100.0 * norm


# ---------------------------------------------------------------------------
# Perception Scoring
# ---------------------------------------------------------------------------

def compute_perception_score_for_ticker(
    narrative_row: Optional[pd.Series],
    scoring_cfg: Dict,
    defaults: Dict,
) -> float:
    """
    Compute perception_score on a 0–100 scale.

    [v1.1 CHANGE]
    - Still maps perception_gap from [gap_min, gap_max] to [0,1].
    - Centers around 0.5 and scales by confidence in the gap.
    - Uses max_influence to cap how far from 0.5 we can move at max confidence.
    - Falls back to default (50) when there is no narrative.
    """
    p_cfg = scoring_cfg["perception"]

    if narrative_row is None:
        norm = float(defaults.get("perception", 0.5))
        return 100.0 * norm

    gap = narrative_row.get("perception_gap")
    conf = narrative_row.get("confidence")

    # Fallbacks if data is missing
    if gap is None:
        return 100.0 * float(defaults.get("perception", 0.5))
    if conf is None:
        conf = p_cfg.get("confidence_max", 5)

    gmin = float(p_cfg.get("gap_min", -4))
    gmax = float(p_cfg.get("gap_max", 4))
    if gmax <= gmin:
        raw = 0.5
    else:
        raw = (gap - gmin) / (gmax - gmin)  # 0..1

    # Center around neutral 0.5
    centered = raw - 0.5  # -0.5..+0.5

    cmin = float(p_cfg.get("confidence_min", 1))
    cmax = float(p_cfg.get("confidence_max", 5))
    if cmax <= cmin:
        conf_norm = 1.0
    else:
        conf_norm = clamp((conf - cmin) / (cmax - cmin))

    max_influence = float(p_cfg.get("max_influence", 0.5))
    # When centered == 0.5 and conf_norm == 1.0, we want to move
    # up to +/- max_influence from neutral.
    scale_factor = max_influence / 0.5 if max_influence > 0 else 0.0

    adjusted = 0.5 + centered * conf_norm * scale_factor

    min_s = float(p_cfg.get("min_score", 0.0))
    max_s = float(p_cfg.get("max_score", 1.0))
    norm = clamp(adjusted, min_s, max_s)

    return 100.0 * norm


# ---------------------------------------------------------------------------
# Total Score
# ---------------------------------------------------------------------------

def compute_total_score(
    financial_score: float,
    trial_score: float,
    catalyst_score: float,
    perception_score: float,
    scoring_cfg: Dict,
) -> float:
    """
    Compute total_score as a weighted sum of component scores.

    [v1.1 CHANGE]
    - Reads weights from scoring_config.scoring.weights.
    - Normalizes weights defensively if they do not sum to 1.0.
    """
    w_cfg = scoring_cfg["weights"]
    w_fin = float(w_cfg.get("financial", 0.3))
    w_trial = float(w_cfg.get("trial", 0.3))
    w_cat = float(w_cfg.get("catalyst", 0.2))
    w_per = float(w_cfg.get("perception", 0.2))

    total_w = w_fin + w_trial + w_cat + w_per
    if total_w <= 0:
        # Fall back to equal weights if misconfigured
        w_fin = w_trial = w_cat = w_per = 0.25
        total_w = 1.0

    w_fin /= total_w
    w_trial /= total_w
    w_cat /= total_w
    w_per /= total_w

    total = (
        w_fin * financial_score
        + w_trial * trial_score
        + w_cat * catalyst_score
        + w_per * perception_score
    )
    return total

# ---------------------------------------------------------------------------
# Public Entry – Score Universe
# ---------------------------------------------------------------------------

def score_universe(
    companies_df: pd.DataFrame,
    trials_df: pd.DataFrame,
    narratives_df: pd.DataFrame,
    scoring_cfg: Dict,
) -> pd.DataFrame:
    """Main scoring function used by scripts.run_scoring.

    [v1.1 NOTE]
    - Interface is unchanged.
    - Internals now call the updated v1.1 component functions.
    """
    defaults = scoring_cfg.get("defaults", {})
    series_stats = compute_series_stats(companies_df, scoring_cfg)

    # Prepare trial and narrative lookups keyed by ticker for efficiency.
    trials_by_ticker = (
        trials_df.groupby("ticker") if not trials_df.empty else {}
    )

    # For narratives we only want the "current" one per ticker.
    # Assumption: narratives_df already contains current rows only.
    narratives_by_ticker: Dict[str, pd.Series] = {}
    if narratives_df is not None and not narratives_df.empty:
        # If multiple rows per ticker, we take the last (arbitrary but stable).
        narratives_by_ticker = (
            narratives_df
            .sort_values("as_of")
            .groupby("ticker")
            .tail(1)
            .set_index("ticker")
        )

    scores = []
    for _, row in companies_df.iterrows():
        ticker = row.get("ticker")

        # Select all trials for this ticker, or an empty DataFrame if none.
        if (
            isinstance(trials_by_ticker, pd.core.groupby.generic.DataFrameGroupBy)
            and ticker in trials_by_ticker.groups
        ):
            trials_for_ticker = trials_by_ticker.get_group(ticker)
        else:
            trials_for_ticker = pd.DataFrame()

        # Select the current narrative row for this ticker, if any.
        if ticker in getattr(narratives_by_ticker, "index", []):
            narrative_row = narratives_by_ticker.loc[ticker]
        else:
            narrative_row = None

        financial = compute_financial_score(row, scoring_cfg, defaults, series_stats)
        trial = compute_trial_score_for_ticker(trials_for_ticker, scoring_cfg, defaults)
        catalyst = compute_catalyst_score_for_ticker(row, scoring_cfg, defaults)
        perception = compute_perception_score_for_ticker(narrative_row, scoring_cfg, defaults)

        total = compute_total_score(
            financial_score=financial,
            trial_score=trial,
            catalyst_score=catalyst,
            perception_score=perception,
            scoring_cfg=scoring_cfg,
        )

        scores.append(
            {
                "ticker": ticker,
                "financial_score": financial,
                "trial_score": trial,
                "catalyst_score": catalyst,
                "perception_score": perception,
                "total_score": total,
            }
        )

    scores_df = pd.DataFrame(scores)
    return scores_df

# ---------------------------------------------------------------------------
# Backwards-compatible class wrapper (for run_scoring.py)
# ---------------------------------------------------------------------------

class ScoringEngine:
    """Thin wrapper around the v1.1 functional API.

    This exists so legacy code like:

        from utils.scoring_engine import ScoringEngine

        engine = ScoringEngine.from_yaml(config_path)
        scores_df = engine.score_companies(companies_path, db_path)

    continues to work without changes.
    """

    def __init__(self, scoring_cfg: dict):
        self.scoring_cfg = scoring_cfg

    @classmethod
    def from_yaml(cls, path: str) -> "ScoringEngine":
        """Factory used by run_scoring.py to build an engine from YAML."""
        import yaml

        with open(path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}

        # Your config is shaped as:
        # scoring:
        #   version: "v1.1"
        #   weights: ...
        #   financial: ...
        #   trial: ...
        #   catalyst: ...
        #   perception: ...
        scoring_cfg = cfg.get("scoring", cfg)
        return cls(scoring_cfg=scoring_cfg)

    def score_universe(
        self,
        companies_df: pd.DataFrame,
        trials_df: pd.DataFrame,
        narratives_df: pd.DataFrame,
    ) -> pd.DataFrame:
        """Delegate to the top-level score_universe function."""
        return score_universe(
            companies_df=companies_df,
            trials_df=trials_df,
            narratives_df=narratives_df,
            scoring_cfg=self.scoring_cfg,
        )

    def score_companies(
        self,
        companies_path: str,
        db_path: str,
    ) -> pd.DataFrame:
        """Compatibility layer used by run_scoring.py.

        - Loads companies from CSV (companies_master).
        - Loads trials and narratives from the SQLite database.
        - Delegates to score_universe(...) with the current scoring config.
        """
        # Load companies
        companies_df = pd.read_csv(companies_path)

        # Load trials and narratives from SQLite
        con = sqlite3.connect(db_path)
        try:
            try:
                trials_df = pd.read_sql_query("SELECT * FROM trials", con)
            except Exception:
                # If table doesn't exist yet, use empty DataFrame
                trials_df = pd.DataFrame()

            try:
                narratives_df = pd.read_sql_query("SELECT * FROM narratives", con)
            except Exception:
                narratives_df = pd.DataFrame()
        finally:
            con.close()

        # Use the v1.1 functional core
        return score_universe(
            companies_df=companies_df,
            trials_df=trials_df,
            narratives_df=narratives_df,
            scoring_cfg=self.scoring_cfg,
        )