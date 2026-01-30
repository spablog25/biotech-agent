-- ============================================================
-- SQL Learning Notebook (Biotech Agent)
--
-- This is YOUR playground.
-- - Safe to experiment
-- - Safe to break things (SELECT-only; no writes)
-- - A place to explore and learn at your own pace
--
-- Recommended rules for yourself:
--  1) Don’t delete old attempts; comment them out instead.
--  2) Add dates above sections when you practice.
--  3) Write notes to “future you” about what you learned.
--
-- Dialect: SQLite
-- Data source: biotech_agent.db
-- ============================================================


-- ############################################################
-- SECTION 0: WARMUPS – GET COMFORTABLE
-- ############################################################

-- 0.1: List all tables
-- Goal: Remember how to see what's in the DB.
-- Try to write this yourself before peeking at integrity_checks.sql.

-- TODO: Write a query that lists all tables from sqlite_master.
-- Example starter:
-- SELECT ... FROM sqlite_master WHERE ... = 'table';


-- 0.2: Peek at a table
-- Goal: Quickly inspect the first few rows of any table.

-- TODO: Pick any table (companies, narratives, trials) and:
--   - SELECT * from it
--   - LIMIT the result to 5–10 rows


-- 0.3: Simple filtering
-- Goal: Use WHERE to narrow down to one ticker.

-- TODO:
--   - Show all rows from narratives for ticker 'IONS'
--   - Then change it to 'MRUS'
--   - Then change it to a ticker that has NO narratives
--     (What happens? What do you see?)



-- ############################################################
-- SECTION 1: NARRATIVES PRACTICE
-- ############################################################

-- 1.1: All narratives for a ticker
-- Scenario: “You heard ABC was acquired. Do we have any narratives?”
-- Goal: Use WHERE and ORDER BY.

-- TODO:
--   - Write a query to show all narratives for 'IONS'
--   - Columns: id, ticker, narrative_type, as_of, catalyst_id
--   - Order by most recent as_of first.


-- 1.2: Latest narrative per ticker (challenge)
-- Scenario: “For each ticker, what is our most recent narrative?”
-- Goal: Use a subquery or a clever pattern.

-- HINTS:
--   - You can use MAX(as_of)
--   - You can correlate on ticker

-- TODO:
--   - Try to write a query that returns ONE row per ticker
--   - Then compare later with the version in narratives.sql #6.


-- 1.3: Narrative freshness
-- Scenario: “Which tickers look stale (no narratives since a certain date)?”
-- Goal: Use WHERE with a date cutoff.

-- TODO:
--   - Decide a cutoff date (e.g. '2025-10-01')
--   - Find all narratives older than that date.
--   - Optional: Group by ticker to see which tickers are stale.



-- ############################################################
-- SECTION 2: TRIALS & STATUS HISTORY
-- ############################################################

-- 2.1: Trials for a ticker
-- Scenario: “NTLA had trial news. What trials do we have logged?”
-- Goal: Filter the trials table.

-- TODO:
--   - Show trial_id, ticker, phase, title, condition, status
--   - Filter on ticker = 'NTLA'
--   - Order by phase and trial_id


-- 2.2: Latest status for a trial
-- Scenario: “For a specific trial, what is the most recent status?”
-- Goal: Work with trial_status_history.

-- TODO:
--   - Pick a trial_id you see in the trials table (e.g. 'PH3_LUPUS')
--   - Query trial_status_history where trial_id = that value
--   - Order by recorded_at DESC
--   - LIMIT 1 to see the latest status


-- 2.3: Active vs non-active trials (design your own)
-- Scenario: “How many active trials do we have?”
-- Goal: Use COUNT and WHERE.

-- TODO:
--   - Decide what “active” means (based on status values present)
--   - Count how many trials meet your active definition
--   - Write notes above your query explaining your logic



-- ############################################################
-- SECTION 3: SUGGESTIONS & JOINS
-- ############################################################

-- 3.1: Suggestions for a single narrative
-- Scenario: “Narrative 10 for IONS looks important. What suggestions exist?”
-- Goal: Filter narrative_suggestions by narrative_id.

-- TODO:
--   - Show suggestion_type, status, created_at
--   - WHERE narrative_id = 10  (or another id you see)


-- 3.2: JOIN narratives → suggestions (basic)
-- Scenario: “For IONS narratives, see suggestions side by side.”
-- Goal: LEFT JOIN.

-- TODO:
--   - SELECT from narratives as n
--   - LEFT JOIN narrative_suggestions as s ON n.id = s.narrative_id
--   - WHERE n.ticker = 'IONS'
--   - Show n.id, n.narrative_type, s.suggestion_type, s.status


-- 3.3: Narratives with NO suggestions (core debug pattern)
-- Scenario: “Which narratives have no suggestions at all?”
-- Goal: Use LEFT JOIN + NULL filter.

-- HINTS:
--   - When a LEFT JOIN finds no match, joined columns are NULL.
--   - You can check for NULL with: WHERE s.narrative_id IS NULL

-- TODO:
--   - Find all narratives with no suggestions (any ticker)
--   - Then restrict it to a single ticker of your choice
--   - Optional: Group by ticker to see which tickers are missing the most suggestions



-- ############################################################
-- SECTION 4: COVERAGE & INTEGRITY CHECKS
-- ############################################################

-- 4.1: Row counts per table (recreate from memory)
-- Scenario: “Did the pipeline actually write data into all key tables?”
-- Goal: Use COUNT(*) and UNION ALL.

-- TODO:
--   - Recreate the “row counts per key table” query WITHOUT copying.
--   - Tables: companies, financial_snapshots, trials, trial_status_history,
--             narratives, narrative_history, narrative_tags, narrative_suggestions


-- 4.2: Companies with no narratives
-- Scenario: “Diagnostics say X companies are missing narratives. Who are they?”
-- Goal: LEFT JOIN companies → narratives.

-- TODO:
--   - LEFT JOIN companies c to narratives n ON ticker
--   - Filter where n.ticker IS NULL
--   - Show c.ticker, c.name


-- 4.3: Tickers with narratives but no suggestions
-- Scenario: “Are there tickers where we wrote narratives but have not generated suggestions?”
-- Goal: LEFT JOIN narratives → suggestions, group by ticker.

-- TODO:
--   - LEFT JOIN narratives n to narrative_suggestions s
--   - Filter where s.narrative_id IS NULL
--   - Group by n.ticker
--   - Count how many narratives per ticker are suggestion-less



-- ############################################################
-- SECTION 5: YOUR OWN QUESTIONS (WRITE THEM!)
-- ############################################################

-- Use this section to write *your own* questions and answer them in SQL.
-- Ideas:
--   - “Show me the top 5 tickers by number of narratives”
--   - “Show me which narrative_types we use most often”
--   - “Show me the last 10 things that changed in trial_status_history”
--   - “Show me all narratives where why_it_matters is NULL or empty”

-- TEMPLATE FOR A NEW SELF-GUIDED QUESTION:
-- ---------------------------------------------------------
-- Q5.X (date) – <your question here>
-- Scenario: <why you care>
-- TODO:
--   - Step 1:
--   - Step 2:
--   - Step 3:
-- Your query attempt(s):
--   SELECT ...
-- Notes to future me:
--   - <what you learned / what surprised you>
-- ---------------------------------------------------------


-- ############################################################
-- END OF NOTEBOOK
-- ############################################################
