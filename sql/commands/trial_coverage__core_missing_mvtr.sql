-- CORE tickers with 0 MVTR
-- Requires:
--   TEMP TABLE universe_companies
--   TEMP VIEW mvtr_trials

SELECT u.ticker
FROM universe_companies u
LEFT JOIN (
  SELECT ticker, COUNT(*) AS mvtr_count
  FROM mvtr_trials
  GROUP BY ticker
) m ON m.ticker = u.ticker
WHERE u.universe_tier = 'CORE'
  AND COALESCE(m.mvtr_count, 0) = 0
ORDER BY u.ticker;
