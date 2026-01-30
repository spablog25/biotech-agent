-- universe_checks.sql
-- Biotech Agent – Slice 9A
--
-- Purpose:
--   Reusable SQL checks for the Biotech "universe" once it is
--   represented inside the database (e.g., as a table or view).
--
-- Notes:
--   • Slice 9A does NOT create new tables or alter schemas.
--   • These queries assume that in a later slice you will have
--     a table or view called `universe_companies` with, at minimum:
--         ticker TEXT
--         name   TEXT
--         universe_tier TEXT  -- 'CORE' | 'WATCH' | 'LOW'
--   • Today, the Python script `scripts.universe_summary` validates
--     the CSV version at data/universe_companies.csv.
--   • Once `universe_companies` is materialized in SQLite, these
--     queries can be run directly in PyCharm's SQL console.

--------------------------------------------------------------------
-- 1) Universe tickers missing from companies_master
--
-- Use this to confirm that all universe tickers are present in the
-- canonical company catalog. Any rows returned here indicate that
-- either:
--   • the company has not yet been added to the catalog inputs, or
--   • companies_master has not been rebuilt after adding it.
--------------------------------------------------------------------

-- universe_missing_in_companies_master
SELECT
    u.ticker,
    u.name,
    u.universe_tier
FROM universe_companies AS u
LEFT JOIN companies_master AS c
    ON u.ticker = c.ticker
WHERE c.ticker IS NULL
ORDER BY u.universe_tier, u.ticker;


--------------------------------------------------------------------
-- 2) Invalid universe tiers
--
-- Defensive check to ensure that universe_tier values are always
-- one of the approved set: 'CORE', 'WATCH', 'LOW'.
-- Any rows returned here indicate bad or missing tier values that
-- should be corrected at the CSV/source level.
--------------------------------------------------------------------

-- universe_invalid_tiers
SELECT
    u.ticker,
    u.name,
    u.universe_tier
FROM universe_companies AS u
WHERE u.universe_tier NOT IN ('CORE', 'WATCH', 'LOW')
   OR u.universe_tier IS NULL
ORDER BY u.ticker;


--------------------------------------------------------------------
-- 3) Counts by tier
--
-- Simple sanity check to see distribution of companies across
-- tiers. This should roughly match what you see from:
--   python -m scripts.universe_summary
--------------------------------------------------------------------

-- universe_counts_by_tier
SELECT
    u.universe_tier,
    COUNT(*) AS company_count
FROM universe_companies AS u
GROUP BY u.universe_tier
ORDER BY u.universe_tier;
