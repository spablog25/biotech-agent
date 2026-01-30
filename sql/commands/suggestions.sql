-- suggestions.sql
-- Read-only helper queries for narrative_suggestions.

------------------------------------------------------------
-- 1. Peek at narrative_suggestions table
------------------------------------------------------------
SELECT *
FROM narrative_suggestions
LIMIT 10;

------------------------------------------------------------
-- 2. Count suggestions by suggestion_type
------------------------------------------------------------
SELECT suggestion_type,
       COUNT(*) AS cnt
FROM narrative_suggestions
GROUP BY suggestion_type
ORDER BY cnt DESC;

------------------------------------------------------------
-- 3. Count suggestions by status (PENDING, APPROVED, etc.)
------------------------------------------------------------
SELECT status,
       COUNT(*) AS cnt
FROM narrative_suggestions
GROUP BY status
ORDER BY cnt DESC;

------------------------------------------------------------
-- 4. Pending suggestions only (global)
------------------------------------------------------------
SELECT id,
       narrative_id,
       suggestion_type,
       status,
       created_at
FROM narrative_suggestions
WHERE status = 'PENDING'
ORDER BY created_at DESC
LIMIT 50;

------------------------------------------------------------
-- 5. Suggestions for a specific ticker (via JOIN on narratives)
-- Usage: change 'IONS' to another ticker.
------------------------------------------------------------
SELECT n.id                  AS narrative_id,
       n.ticker,
       n.narrative_type,
       s.id                  AS suggestion_id,
       s.suggestion_type,
       s.status,
       s.created_at
FROM narratives n
JOIN narrative_suggestions s
  ON n.id = s.narrative_id
WHERE n.ticker = 'IONS'
ORDER BY s.created_at DESC
LIMIT 50;

------------------------------------------------------------
-- 6. Narratives that currently have NO suggestions
-- Core debug pattern using LEFT JOIN.
------------------------------------------------------------
SELECT n.id,
       n.ticker,
       n.narrative_type,
       n.as_of
FROM narratives n
LEFT JOIN narrative_suggestions s
  ON n.id = s.narrative_id
WHERE s.narrative_id IS NULL
ORDER BY n.ticker, n.id
LIMIT 50;

