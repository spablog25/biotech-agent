-- Slice 9B1 (READ-ONLY)
-- MVTR definition using actual trials schema:
-- required: trial_id, ticker, source, and (phase OR status)

-- This is written as a view so other queries can reuse it in-session.
DROP VIEW IF EXISTS mvtr_trials;

CREATE TEMP VIEW mvtr_trials AS
SELECT *
FROM trials
WHERE
  trial_id IS NOT NULL AND TRIM(trial_id) <> ''
  AND ticker IS NOT NULL AND TRIM(ticker) <> ''
  AND source IS NOT NULL AND TRIM(source) <> ''
  AND (
    (phase IS NOT NULL AND TRIM(phase) <> '')
    OR
    (status IS NOT NULL AND TRIM(status) <> '')
  );
