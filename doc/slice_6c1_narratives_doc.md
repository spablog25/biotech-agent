# Biotech Agent – Slice 6C-1 Documentation

## Narrative System v2 – Schema + Importer Upgrade

### (Slice 6C-1 Completion Document)

---

# 1. Overview

Slice 6C-1 upgrades the **narrative subsystem** of Biotech Agent to support a richer research object while maintaining **full backward compatibility** with:

- Scoring Engine v1.1
- Existing orchestration (`run_pipeline`)
- Existing CSV inputs that predate this slice

This slice introduces **only schema + importer upgrades**. It does **not** modify scoring formulas, add new data sources, or include LLM logic.

---

# 2. Updated Schema Definitions

## 2.1 `narratives` (Current Version Table)

The `narratives` table now stores enriched narrative metadata. All new columns are **additive** and do not affect scoring.

```
CREATE TABLE IF NOT EXISTS narratives (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker              TEXT NOT NULL,
    catalyst_id         TEXT,
    as_of               TEXT NOT NULL,

    consensus_view      TEXT NOT NULL,
    our_view            TEXT NOT NULL,
    confidence_in_gap   INTEGER,
    perception_gap      REAL,

    narrative_summary   TEXT NOT NULL,
    sentiment_raw_text  TEXT,
    narrative_type      TEXT,
    why_it_matters      TEXT,
    confidence_reason   TEXT,

    source_notes        TEXT,
    source_links        TEXT,
    tags                TEXT,

    last_updated        TEXT DEFAULT (CURRENT_TIMESTAMP)
);
```

### Unique Index

A unique index enforces one canonical narrative per `(ticker, catalyst_id, as_of)`:

```
CREATE UNIQUE INDEX IF NOT EXISTS idx_narratives_ticker_catalyst_asof
ON narratives (ticker, catalyst_id, as_of);
```

---

## 2.2 `narrative_history` (Versioned Snapshots)

Each import triggers versioning into `narrative_history`.

```
CREATE TABLE IF NOT EXISTS narrative_history (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker              TEXT NOT NULL,
    catalyst_id         TEXT,
    as_of               TEXT NOT NULL,

    consensus_view      TEXT,
    our_view            TEXT,
    confidence_in_gap   INTEGER,
    perception_gap      REAL,

    narrative_summary   TEXT,
    sentiment_raw_text  TEXT,
    narrative_type      TEXT,
    why_it_matters      TEXT,
    confidence_reason   TEXT,

    source_notes        TEXT,
    source_links        TEXT,
    tags                TEXT,

    recorded_at         TEXT DEFAULT (CURRENT_TIMESTAMP)
);
```

---

# 3. CSV Specification (`data/narratives.csv`)

### Canonical Header

```
ticker,catalyst_id,as_of,consensus_view,our_view,perception_gap,confidence_in_gap,narrative_summary,sentiment_raw_text,narrative_type,why_it_matters,confidence_reason,source_notes,source_links,tags
```

### Header Rules

- **ticker** – required, auto-normalized to uppercase.
- **catalyst\_id** – optional; empty → stored as NULL.
- **as\_of** – required, normalized to YYYY-MM-DD from formats such as 11/28/2025 or 2025-11-28.
- **consensus\_view**, **our\_view** – required; must be:
  - VERY\_NEGATIVE, NEGATIVE, MIXED, POSITIVE, EUPHORIC
- **perception\_gap** – float, blank/invalid → 0.0
- **confidence\_in\_gap** – int, blank/invalid → 1
- **narrative\_summary** – required
- All other new fields → optional

### Backward Compatibility

Old CSVs missing new fields still import cleanly; missing columns become NULL.

---

# 4. Importer Behavior (`scripts/import_narratives.py`)

The importer now:

### 4.1 Ensures Schema

- Creates tables if missing
- Adds missing columns with `ALTER TABLE`
- Creates unique index

### 4.2 Normalizes Input

- Ticker uppercased
- Dates standardized
- View enums validated
- Blank/invalid numbers default to safe values

### 4.3 Upsert Logic

For each `(ticker, catalyst_id, as_of)`:

- **If new:** INSERT + snapshot into `narrative_history`
- **If exists and changed:** UPDATE + new snapshot
- **If exists and unchanged:** skip (no version added)

### 4.4 Automatic Versioning

Snapshots include all narrative fields plus a `recorded_at` timestamp.

### 4.5 Empty Row Protection

Rows that are fully blank are skipped silently.

---

# 5. Testing Summary

A test CSV with two IONS rows (one catalyst-level, one company-level) successfully imported:

- New rows appeared in `narratives`
- Corresponding entries logged to `narrative_history`

Debug view command:

```
python -m scripts.debug_narratives_view
```

Example REPL query:

```
import sqlite3
con = sqlite3.connect("db/biotech_agent.db")
cur = con.execute("SELECT ticker, catalyst_id, as_of, consensus_view, our_view FROM narratives")
for row in cur.fetchall():
    print(row)
con.close()
```

---

# 6. Troubleshooting Notes

### Issue: "ticker is required but blank"

Cause: Extra blank row at end of CSV. Fix: Importer now auto-skips blank rows.

### Issue: "NOT NULL constraint failed: narratives.last\_updated"

Cause: Legacy DB had NOT NULL last\_updated with no default. Fix: Insert now explicitly writes a timestamp.

### Issue: "NOT NULL constraint failed: narrative\_history.recorded\_at"

Cause: Legacy DB had NOT NULL recorded\_at. Fix: Snapshot insert writes recorded\_at explicitly.

### Issue: Python REPL SyntaxErrors

Cause: User entered REPL prompts (`>>>`) manually or ended block incorrectly. Fix: Do not type prompts; close blocks with blank line.

---

# 7. Future-Slice Notes (Context Only)

Slice 6C-1 sets foundation for:

- Narrative diagnostics
- LLM-based narrative summarization/extraction
- Integration of sentiment\_raw\_text into dashboards
- Narrative-driven scoring enhancements (6C-2+)

No such features are included here.

---

# 8. Completion Statement

Slice 6C-1 is **fully completed**:

- Schema upgraded
- Importer upgraded
- Backward compatibility preserved
- Tests confirmed

This document serves as the formal wrap-up of Slice 6C-1 for Biotech Agent.

