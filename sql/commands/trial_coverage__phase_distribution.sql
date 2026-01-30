-- Phase distribution for MVTR rows (excluding NULL/empty phase)
-- Requires: TEMP VIEW mvtr_trials

SELECT phase, COUNT(*) AS n
FROM mvtr_trials
WHERE phase IS NOT NULL AND TRIM(phase) <> ''
GROUP BY phase
ORDER BY n DESC, phase;
