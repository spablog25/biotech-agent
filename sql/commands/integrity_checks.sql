-- integrity_checks.sql
-- Read-only integrity and coverage checks across key tables.

------------------------------------------------------------
-- 1. List all tables in the database
------------------------------------------------------------
SELECT name
FROM sqlite_master
WHERE type = 'table'
ORDER BY name;

------------------------------------------------------------
-- 2. Row counts per key table
------------------------------------------------------------
SELECT 'companies'              AS table_name, COUNT(*) AS row_count FROM companies
UNION ALL
SELECT 'financial_snapshots'   AS table_name, COUNT(*) AS row_count FROM financial_snapshots
UNION ALL
SELECT 'trials'                AS table_name, COUNT(*) AS row_count FROM trials
UNION ALL
SELECT 'trial_status_history'  AS table_name, COUNT(*) AS row_count FROM trial_status_history
UNION ALL
SELECT 'narratives'            AS table_name, COUNT(*) AS row_count FROM narratives
UNION ALL
SELECT 'narrative_history'     AS table_name, COUNT(*) AS row_count FROM narrative_history
UNION ALL
SELECT 'narrative_tags'        AS table_name, COUNT(*) AS row_count FROM narrative_tags
UNION ALL
SELECT 'narrative_suggestions' AS table_name, COUNT(*) AS row_count FROM narrative_suggestions
ORDER BY table_name;

------------------------------------------------------------
-- 3. Companies that currently have NO narratives
-- Core coverage check: left join companies → narratives.
------------------------------------------------------------
SELECT c.ticker,
       c.name
FROM companies c
LEFT JOIN narratives n
  ON c.ticker = n.ticker
WHERE n.ticker IS NULL
ORDER BY c.ticker;

------------------------------------------------------------
-- 4. Tickers that have narratives but no suggestions
------------------------------------------------------------
SELECT n.ticker,
       COUNT(*) AS narrative_count
FROM narratives n
LEFT JOIN narrative_suggestions s
  ON n.id = s.narrative_id
WHERE s.narrative_id IS NULL
GROUP BY n.ticker
ORDER BY narrative_count DESC;

------------------------------------------------------------
-- 5. Suggestion status distribution by suggestion_type
------------------------------------------------------------
SELECT suggestion_type,
       status,
       COUNT(*) AS cnt
FROM narrative_suggestions
GROUP BY suggestion_type, status
ORDER BY suggestion_type, status;

------------------------------------------------------------
-- 6. Most recently updated narratives (sanity check)
------------------------------------------------------------
SELECT ticker,
       narrative_type,
       as_of
FROM narratives
ORDER BY as_of DESC
LIMIT 20;

------------------------------------------------------------
-- 7. Most recent trial_status_history records (sanity check)
------------------------------------------------------------
SELECT trial_id,
       status,
       recorded_at
FROM trial_status_history
ORDER BY recorded_at DESC
LIMIT 20;
