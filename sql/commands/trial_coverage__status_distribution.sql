-- Status distribution for MVTR rows (excluding NULL/empty status)
-- Requires: TEMP VIEW mvtr_trials

SELECT status, COUNT(*) AS n
FROM mvtr_trials
WHERE status IS NOT NULL AND TRIM(status) <> ''
GROUP BY status
ORDER BY n DESC, status;
