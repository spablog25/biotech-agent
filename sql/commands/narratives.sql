-- narratives.sql
-- Read-only helper queries for inspecting narratives-related data.

------------------------------------------------------------
-- 1. Peek at narratives table (structure + sample rows)
------------------------------------------------------------
SELECT *
FROM narratives
LIMIT 10;

------------------------------------------------------------
-- 2. Narratives for a specific ticker (most recent first)
-- Usage: change 'IONS' to any ticker you care about.
------------------------------------------------------------
SELECT id,
       ticker,
       narrative_type,
       as_of,
       catalyst_id,
       why_it_matters
FROM narratives
WHERE ticker = 'IONS'
ORDER BY as_of DESC
LIMIT 20;

------------------------------------------------------------
-- 3. Count narratives by ticker (coverage view)
------------------------------------------------------------
SELECT ticker,
       COUNT(*) AS narrative_count
FROM narratives
GROUP BY ticker
ORDER BY narrative_count DESC;

------------------------------------------------------------
-- 4. Count narratives by narrative_type
------------------------------------------------------------
SELECT narrative_type,
       COUNT(*) AS cnt
FROM narratives
GROUP BY narrative_type
ORDER BY cnt DESC;

------------------------------------------------------------
-- 5. Most recently updated narratives (global view)
------------------------------------------------------------
SELECT id,
       ticker,
       narrative_type,
       as_of
FROM narratives
ORDER BY as_of DESC
LIMIT 20;

------------------------------------------------------------
-- 6. Latest narrative per ticker (one row per ticker)
------------------------------------------------------------
SELECT n.*
FROM narratives n
WHERE n.as_of = (
    SELECT MAX(n2.as_of)
    FROM narratives n2
    WHERE n2.ticker = n.ticker
)
ORDER BY n.ticker;
