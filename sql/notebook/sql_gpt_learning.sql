--Which IONS narratives currently have no suggestions?
SELECT n.id               AS narrative_id,
       n.ticker,
       n.narrative_type,
       n.as_of,
       s.id              AS suggestion_id,
       s.narrative_id,
       s.suggestion_type,
       s.status
FROM narratives n
LEFT JOIN narrative_suggestions s
      ON n.id = s.narrative_id
WHERE n.ticker = 'IONS'
AND s.narrative_id IS NULL
ORDER BY as_of DESC
LIMIT 20;

--Which tickers have narratives with no suggestions, and how many?
Select n.id                 AS narrative_id,
       n.ticker,
       n.narrative_type,
       s.narrative_id      AS suggestion_id,
        COUNT(s.narrative_id is NULL) as cnt,
       s.suggestion_type,
       s.status
FROM narratives n
LEFT JOIN narrative_suggestions s
    ON n.id = s.narrative_id
WHERE s.narrative_id is NULL
GROUP BY n.ticker
ORDER BY cnt desc

--Correct
SELECT n.ticker,
       COUNT(*) AS narratives_without_suggestions
FROM narratives n
LEFT JOIN narrative_suggestions s
      ON n.id = s.narrative_id
WHERE s.narrative_id IS NULL
GROUP BY n.ticker
ORDER BY narratives_without_suggestions DESC;

--For each ticker, how many narratives are missing why_it_matters (either NULL or just an empty string)?

SELECT
        ticker,
        COUNT(*) AS missing_why_it_matters
FROM narratives
Where why_it_matters IS NULL
GROUP BY  ticker
ORDER BY missing_why_it_matters

--PRAGMA
PRAGMA table_info(narratives);
PRAGMA table_info(narrative_suggestions);
PRAGMA table_info(trials);


--For each ticker, how many trial narratives are in bad shape — meaning they have no suggestions
--AND are missing why_it_matters?

SELECT
    n.ticker,
    COUNT(*) AS bad_trials_narratives
FROM narratives n
LEFT JOIN narrative_suggestions s
      ON n.id = s.narrative_id
WHERE n.narrative_type = 'TRIAL'
    AND n.why_it_matters IS NULL
    AND s.narrative_id IS NULL
GROUP BY n.ticker
ORDER BY bad_trials_narratives DESC;


--“Trials with Missing Narrative Coverage AND Missing Suggestions”
SELECT
    t.ticker,
    COUNT(*) AS no_cov_sug
FROM trials t
LEFT JOIN narratives n
    ON t.ticker = n.ticker
LEFT JOIN narrative_suggestions s
    ON t.ticker = s.narrative_id
WHERE t.trial_id
  AND n.narrative_type IS NULL
  AND s.suggestion_type IS NULL
GROUP BY t.ticker
ORDER BY no_cov_sug DESC;

--CORRECT
SELECT
    t.ticker,
    COUNT(DISTINCT t.trial_id) AS num_undercovered_trials
FROM trials t
LEFT JOIN narratives n
    ON n.catalyst_id = t.trial_id
LEFT JOIN narrative_suggestions s
    ON s.narrative_id = n.id
WHERE n.id IS NULL                           -- no narrative for this trial
   OR (n.id IS NOT NULL AND s.id IS NULL)    -- narrative exists, but no suggestions
GROUP BY t.ticker
ORDER BY num_undercovered_trials DESC;

--data review
SELECT
    t.trial_id,
    t.ticker,
    n.id AS narrative_id,
    n.catalyst_id
FROM trials t
LEFT JOIN narratives n
    ON n.catalyst_id = t.trial_id;


--Write a query that lists all trials that do not have any narrative linked to them.
SELECT
    t.trial_id AS trial_id,
    t.ticker,
    n.id AS narrative_id,
    n.catalyst_id,
    n.narrative_summary,
    n.ticker
FROM trials t
LEFT JOIN narratives n
    ON t.trial_id=n.catalyst_id
WHERE n.narrative_summary is NULL
GROUP BY t.ticker

--solve
SELECT
    t.trial_id,
    t.ticker,
    t.phase  -- if this column exists; otherwise drop it
FROM trials t
LEFT JOIN narratives n
    ON t.trial_id = n.catalyst_id
WHERE n.id IS NULL
ORDER BY t.ticker, t.trial_id;

--Write a query that returns narratives that have zero suggestions.
SELECT
    n.id,
    n.ticker
FROM narratives n
LEFT JOIN narrative_suggestions s
    ON n.id = s.narrative_id
WHERE s.narrative_id IS NULL
GROUP BY n.ticker

--How many total rows exist in trials?

SELECT COUNT(*) AS total_rows FROM trials;

--2) How many rows qualify as MVTR under our rule?

SELECT COUNT(*) AS mvtr_rows
FROM trials
WHERE
  trial_id IS NOT NULL AND TRIM(trial_id) <> ''
  AND ticker  IS NOT NULL AND TRIM(ticker)  <> ''
  AND source  IS NOT NULL AND TRIM(source)  <> ''
  AND (
    (phase  IS NOT NULL AND TRIM(phase)  <> '')
    OR
    (status IS NOT NULL AND TRIM(status) <> '')
  );