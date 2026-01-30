-- Most stale tickers by last_update (raw ordering).
-- Note: last_update is TEXT, so this is best-effort without strict parsing.
-- For true date parsing + bucketing, use the Python diagnostics script.
-- Requires: TEMP VIEW mvtr_trials

SELECT
  ticker,
  MAX(last_update) AS latest_last_update_raw,
  COUNT(*) AS mvtr_count
FROM mvtr_trials
GROUP BY ticker
ORDER BY latest_last_update_raw ASC
LIMIT 50;
