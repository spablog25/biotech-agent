-- Slice 9B1 (READ-ONLY)
-- Creates a TEMP universe_companies table for this SQLite session.
-- NOTE: This does NOT populate data. Populate via:
--   - DB Browser for SQLite: Import CSV into TEMP table (or import into a normal table if you prefer)
--   - sqlite3 CLI: .mode csv  then .import data/universe_companies.csv universe_companies
-- Universe table schema must be:
--   universe_companies(ticker TEXT, universe_tier TEXT)

DROP TABLE IF EXISTS universe_companies;

CREATE TEMP TABLE universe_companies (
  ticker TEXT PRIMARY KEY,
  universe_tier TEXT
);
