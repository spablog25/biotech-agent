# Biotech Agent — Slice 9B1 (Trials Coverage Framework)

**Status:** Implemented + validated (read-only)

This slice defines what “trials coverage” means operationally, and provides reproducible diagnostics (CLI + SQL) to show **where trial data exists today** across the **Slice 9A universe**.

> Mantra: **Coverage before completeness. Structure before intelligence.**

---

## What we built in 9B1

### Canonical sources (locked)

- **Universe list (authoritative):** `data/universe_companies.csv`
- **Trials ingestion input:** `data/trials.csv`
- **Operational trials store (queried for diagnostics):** `db/biotech_agent.db`, table `trials`
- **Canonical writer:** `scripts.import_trials` (CSV → SQLite)

### Trials table schema (authoritative)

From `PRAGMA table_info(trials)`:

- `trial_id` (TEXT)
- `ticker` (TEXT)
- `phase` (TEXT)
- `title` (TEXT)
- `condition` (TEXT)
- `intervention` (TEXT)
- `status` (TEXT)
- `last_update` (TEXT)
- `source` (TEXT)
- `notes` (TEXT)

---

## Definitions (operational)

### Trial (in this system)

A trial is a row in the `trials` SQLite table linked to a company by `ticker`.

### MVTR — Minimal Viable Trial Record

A trial row counts as MVTR if it has:

- **Required:** `trial_id`, `ticker`, `source`
- **And at least one of:** `phase` **OR** `status`

### Trial coverage

A ticker has coverage if it has **≥ 1 MVTR**.

### Coverage gap

A universe ticker is a gap if it has **0 MVTR**.

### Tier expectations (9B1)

- **CORE:** must have ≥ 1 MVTR
- **WATCH:** presence tracked; gaps reported
- **LOW:** presence optional; gaps reported

---

## How to run the CLI diagnostics

From repo root:

```powershell
python -m scripts.trial_coverage_diagnostics
```

This prints:

- universe size + tier counts
- MVTR coverage by tier
- list of CORE tickers with 0 MVTR
- list of all universe tickers with 0 MVTR
- writes `data/trial_coverage_report.csv`

Optional: disable export

```powershell
python -m scripts.trial_coverage_diagnostics --no-export
```

---

## What we observed in your run (facts only)

- `trials` table row count: **22**
- MVTR-qualified rows: **22**
- Meaning: **all existing trial rows are valid MVTR**.
- Coverage gaps reflect **absence of trial rows**, not a data-quality/MVTR failure.

---

## SQL Commands — walkthrough (what each does)

All commands live under: `sql/commands/`

> These are designed to be **single-purpose**, copy/pasteable, and read-only.

### 0) `trial_coverage__bootstrap_universe.sql`

**Purpose:** Create a session-scoped TEMP table called `universe_companies` with columns:

- `ticker`
- `universe_tier`

**Why it exists:** The universe is stored as a CSV. SQL needs a table to join against.

**What it does:**

- Drops any existing `universe_companies`
- Creates a **TEMP** table `universe_companies`

**Important:** This script **does not populate** rows. Population happens via DB Browser import or sqlite import.

---

### 1) `trial_coverage__mvtr_rule.sql`

**Purpose:** Encode the MVTR logic *once* as a reusable view.

**What it creates:**

- TEMP VIEW `mvtr_trials`

**What’s inside the view:** Filters `trials` to only rows where:

- `trial_id`, `ticker`, `source` are non-empty
- and (`phase` OR `status`) is non-empty

**Why it matters:** Every other coverage query can join to `mvtr_trials` instead of repeating the MVTR definition.

---

### 2) `trial_coverage__universe_missing_mvtr.sql`

**Purpose:** List every universe ticker with **0 MVTR**.

**How it works:**

- LEFT JOIN universe tickers to MVTR counts per ticker
- Select where MVTR count is 0

**Output:**

- `ticker`, `universe_tier` for all uncovered names

---

### 3) `trial_coverage__core_missing_mvtr.sql`

**Purpose:** Produce the headline list: **CORE tickers with 0 MVTR**.

**How it works:**

- Same as “universe\_missing\_mvtr” but filtered to `universe_tier = 'CORE'`

**Output:**

- `ticker` only (CORE gaps)

---

### 4) `trial_coverage__counts_by_tier.sql`

**Purpose:** Summarize coverage by tier.

**How it works:**

- Builds MVTR counts per ticker
- Joins to universe tiers
- Computes:
  - total tickers
  - covered tickers
  - uncovered tickers

**Output:** A compact table by tier, e.g.:

- CORE total/covered/uncovered
- WATCH total/covered/uncovered
- LOW total/covered/uncovered

---

### 5) `trial_coverage__phase_distribution.sql`

**Purpose:** Phase distribution for MVTR-qualified rows.

**How it works:**

- Reads from `mvtr_trials`
- Excludes null/empty `phase`
- Groups by `phase`

**Output:**

- `phase`, `n`

**Note:** This reports **as-is** (no normalization in 9B1).

---

### 6) `trial_coverage__status_distribution.sql`

**Purpose:** Status distribution for MVTR-qualified rows.

**How it works:**

- Reads from `mvtr_trials`
- Excludes null/empty `status`
- Groups by `status`

**Output:**

- `status`, `n`

---

### 7) `trial_coverage__staleness_top.sql`

**Purpose:** Show “oldest” tickers by `last_update` **in SQL**.

**How it works:**

- Uses `mvtr_trials`
- Computes `MAX(last_update)` per ticker
- Orders ascending by that value

**Important caveat:** `last_update` is TEXT. SQL ordering can be misleading unless all dates are consistently formatted.

**Best practice:** Use the **Python CLI diagnostics** for robust date parsing and bucketing.

---

## How to run the SQL checks in **DB Browser for SQLite** (canonical)

DB Browser for SQLite maintains a single session while you execute queries, which makes it well-suited for **TEMP TABLE / TEMP VIEW** workflows. For Slice 9B1, DB Browser is the **canonical SQL execution environment**.

### Step-by-step (DB Browser)

**0) Open the database**
- Launch **DB Browser for SQLite**
- Open database: `db/biotech_agent.db`
- Navigate to the **Execute SQL** tab

---

### 1) Create the TEMP universe table
Run:

```sql
-- sql/commands/trial_coverage__bootstrap_universe.sql
DROP TABLE IF EXISTS universe_companies;

CREATE TEMP TABLE universe_companies (
  ticker TEXT PRIMARY KEY,
  universe_tier TEXT
);
```

---

### 2) Populate `universe_companies` from CSV
- Menu: **File → Import → Table from CSV file…**
- Select: `data/universe_companies.csv`
- Table name: `universe_companies`
- Ensure columns map correctly:
  - `ticker` → ticker
  - `universe_tier` → universe_tier

Verify:

```sql
SELECT COUNT(*) AS universe_rows FROM universe_companies;
```

Expected: **42**

---

### 3) Create the MVTR TEMP view
Run:

```sql
-- sql/commands/trial_coverage__mvtr_rule.sql
DROP VIEW IF EXISTS mvtr_trials;

CREATE TEMP VIEW mvtr_trials AS
SELECT *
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
```

Verify:

```sql
SELECT COUNT(*) AS mvtr_rows FROM mvtr_trials;
```

Expected: **22** (based on current data)

---

### 4) Run the coverage checks

**CORE gaps:**

```sql
SELECT u.ticker
FROM universe_companies u
LEFT JOIN (
  SELECT ticker, COUNT(*) AS mvtr_count
  FROM mvtr_trials
  GROUP BY ticker
) m ON m.ticker = u.ticker
WHERE u.universe_tier = 'CORE'
  AND COALESCE(m.mvtr_count, 0) = 0
ORDER BY u.ticker;
```

**All universe gaps:**

```sql
SELECT u.ticker, u.universe_tier
FROM universe_companies u
LEFT JOIN (
  SELECT ticker, COUNT(*) AS mvtr_count
  FROM mvtr_trials
  GROUP BY ticker
) m ON m.ticker = u.ticker
WHERE COALESCE(m.mvtr_count, 0) = 0
ORDER BY u.universe_tier, u.ticker;
```

**Counts by tier:**

```sql
WITH mvtr_counts AS (
  SELECT ticker, COUNT(*) AS mvtr_count
  FROM mvtr_trials
  GROUP BY ticker
)
SELECT
  u.universe_tier,
  COUNT(*) AS total_tickers,
  SUM(CASE WHEN COALESCE(m.mvtr_count, 0) >= 1 THEN 1 ELSE 0 END) AS covered_tickers,
  SUM(CASE WHEN COALESCE(m.mvtr_count, 0) = 0 THEN 1 ELSE 0 END) AS uncovered_tickers
FROM universe_companies u
LEFT JOIN mvtr_counts m ON m.ticker = u.ticker
GROUP BY u.universe_tier
ORDER BY u.universe_tier;
```

---

### When to rerun steps 1–3

Redo these steps if:
- `data/universe_companies.csv` changes (tiers or tickers updated)
- `trials` table changes (new imports or backfills)

> Guardrail: `universe_companies` and `mvtr_trials` are **session-scoped diagnostic helpers**. The canonical universe remains the CSV; the canonical trials data remains `trials`.

---

## How to run the SQL checks (DB Browser / sqlite session)

### Session order (recommended)

1. Run `trial_coverage__bootstrap_universe.sql`
2. Populate `universe_companies` from `data/universe_companies.csv`
3. Run `trial_coverage__mvtr_rule.sql`
4. Run whichever checks you need:
   - core gaps
   - all gaps
   - counts by tier
   - phase/status distributions
   - staleness top

---

## What Slice 9B2 will do (later) (later)

Slice 9B2 is where we will:

- ingest/backfill trials for missing tickers
- improve completeness (assets/indications, status/phase coverage)
- tighten staleness handling if needed

**9B1 does not:** backfill, automate, score, or touch narratives.

