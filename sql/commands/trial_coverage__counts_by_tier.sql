-- Coverage counts by tier: total tickers, covered tickers, uncovered tickers
-- Requires:
--   TEMP TABLE universe_companies
--   TEMP VIEW mvtr_trials

WITH mvtr_counts AS (
  SELECT ticker, COUNT(*) AS mvtr_count
  FROM mvtr_trials
  GROUP BY ticker
)
SELECT
  u.universe_tier,
  COUNT(*) AS total_tickers,
  SUM(CASE WHEN COALESCE(m.mvtr_count, 0) >= 1 THEN 1 ELSE 0 END) AS covered_tickers,
  SUM(CASE WHEN COALESCE(m.mvtr_count, 0) = 0 THEN 1 ELSE 0 END) AS uncovered_tickers
FROM universe_companies u
LEFT JOIN mvtr_counts m ON m.ticker = u.ticker
GROUP BY u.universe_tier
ORDER BY u.universe_tier;
