-- trials.sql
-- Read-only helper queries for trials and trial_status_history.

------------------------------------------------------------
-- 1. Peek at the trials table
------------------------------------------------------------
SELECT *
FROM trials
LIMIT 10;

------------------------------------------------------------
-- 2. Trials for a specific ticker
-- Usage: change 'NTLA' to another ticker.
------------------------------------------------------------
SELECT trial_id,
       ticker,
       phase,
       title,
       condition,
       status
FROM trials
WHERE ticker = 'NTLA'
ORDER BY phase, trial_id;

------------------------------------------------------------
-- 3. Count trials by phase
------------------------------------------------------------
SELECT phase,
       COUNT(*) AS trial_count
FROM trials
GROUP BY phase
ORDER BY trial_count DESC;

------------------------------------------------------------
-- 4. Peek at trial_status_history
------------------------------------------------------------
SELECT *
FROM trial_status_history
ORDER BY recorded_at DESC
LIMIT 20;

------------------------------------------------------------
-- 5. Status history for a single trial
-- Usage: plug in a real trial_id you see from the trials table.
------------------------------------------------------------
SELECT h.trial_id,
       h.status,
       h.recorded_at,
       h.notes
FROM trial_status_history h
WHERE h.trial_id = 'PH3_LUPUS'   -- example placeholder
ORDER BY h.recorded_at DESC;

------------------------------------------------------------
-- 6. Latest status per trial (JOIN pattern)
------------------------------------------------------------
SELECT t.trial_id,
       t.ticker,
       t.phase,
       h.status,
       h.recorded_at
FROM trials t
JOIN trial_status_history h
  ON t.trial_id = h.trial_id
WHERE h.recorded_at = (
    SELECT MAX(h2.recorded_at)
    FROM trial_status_history h2
    WHERE h2.trial_id = h.trial_id
)
ORDER BY h.recorded_at DESC
LIMIT 50;
