# Biotech Agent – Slice 5 Documentation

## Overview
Slice 5 adds a structured qualitative layer to the Biotech Agent pipeline: **public perception vs. our internal view**. This slice introduces a new CSV file, two SQLite tables, and two scripts for importing and viewing narrative data. All logic is designed to remain manual and structured, with future automation reserved for later slices.

---

# 1. narratives.csv Specification

**File:** `data/narratives.csv`

**Header (exact):**
```
ticker,catalyst_id,as_of,consensus_view,our_view,perception_gap,confidence_in_gap,narrative_summary,source_notes
```

### Field Definitions
- **ticker** – Uppercase stock symbol. Must match companies_master.csv.
- **catalyst_id** – Optional; ties narrative to a specific catalyst. May be empty.
- **as_of** – ISO date (`YYYY-MM-DD`). Represents assessment date.
- **consensus_view** – One of: `VERY_NEGATIVE, NEGATIVE, MIXED, POSITIVE, EUPHORIC`.
- **our_view** – Same allowed values.
- **perception_gap** – *Ignored on import.* Auto-recomputed based on view scores.
- **confidence_in_gap** – Integer 1–5 representing conviction.
- **narrative_summary** – 1–3 sentence qualitative note.
- **source_notes** – Where the view came from: X, Reddit, reports, headlines.

### Internal Logic
`perception_gap = score(our_view) - score(consensus_view)`

Where scores are:
```
VERY_NEGATIVE = 0
NEGATIVE      = 1
MIXED         = 2
POSITIVE      = 3
EUPHORIC      = 4
```

---

# 2. SQLite Schema

### Database
`db/biotech_agent.db`

## 2.1 narratives Table
```sql
CREATE TABLE IF NOT EXISTS narratives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    catalyst_id TEXT,
    as_of TEXT NOT NULL,
    consensus_view TEXT NOT NULL,
    our_view TEXT NOT NULL,
    perception_gap REAL,
    confidence_in_gap INTEGER,
    narrative_summary TEXT,
    source_notes TEXT,
    last_updated TEXT NOT NULL,
    UNIQUE (ticker, catalyst_id, as_of)
);
```

**Notes:**
- `last_updated` is set explicitly in Python (UTC), not with a SQLite default.
- The UNIQUE constraint ensures deterministic upserts.

---

## 2.2 narrative_history Table
```sql
CREATE TABLE IF NOT EXISTS narrative_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    catalyst_id TEXT,
    as_of TEXT NOT NULL,
    consensus_view TEXT NOT NULL,
    our_view TEXT NOT NULL,
    perception_gap REAL,
    confidence_in_gap INTEGER,
    narrative_summary TEXT,
    source_notes TEXT,
    recorded_at TEXT NOT NULL
);
```

### History Behavior
A history row is added **only when**:
1. Inserting a new `narratives` row; OR
2. Updating a row where any of the following fields differ:
   - consensus_view
   - our_view
   - confidence_in_gap
   - narrative_summary
   - source_notes

**No history row is created for unchanged imports.**

---

# 3. Script: import_narratives.py

**Location:** `scripts/import_narratives.py`

### Responsibilities
- Validate `narratives.csv` header.
- Normalize ticker & catalyst_id.
- Compute `perception_gap` automatically.
- Upsert into `narratives` table.
- Insert history rows on new or meaningfully changed entries.
- Print summary of actions.

### CLI
```
python -m scripts.import_narratives --csv data/narratives.csv --db db/biotech_agent.db
```

### Output Example
```
Processed rows: 5
  New narratives:      3
  Updated narratives:  2
  History rows added:  5
```

---

# 4. Script: view_narratives.py

**Location:** `scripts/view_narratives.py`

Provides read-only inspection for narrative data.

### CLI Modes
- View by ticker:
  ```
  python -m scripts.view_narratives --ticker ABC
  ```

- View by catalyst:
  ```
  python -m scripts.view_narratives --catalyst-id CAT123
  ```

- View specific ticker+catalyst combo:
  ```
  python -m scripts.view_narratives --ticker ABC --catalyst-id CAT123
  ```

- Show history:
  ```
  python -m scripts.view_narratives --ticker ABC --show-history
  ```

### Empty Result Behavior
If filters produce no rows, script prints a friendly message:
```
No entries found for ticker 'ABC' and catalyst_id 'CAT123'.
```

---

# 5. Slice 5 Workflow Summary

1. **Edit narratives.csv manually** each week.
2. **Run import_narratives.py** to load into SQLite.
3. **Use view_narratives.py** to inspect current perception and time-series.
4. History accumulates only for meaningful changes.
5. Sets the stage for scoring logic in Slice 6.

---

# 6. Troubleshooting

### Import fails with "missing ticker"
Cause: CSV contains a blank row (including header-only files).  
Fix: Add valid data rows, or ensure no trailing blank lines.

### "Unknown consensus_view" error
Cause: Value not in allowed set.  
Fix: Ensure view ∈ {VERY_NEGATIVE, NEGATIVE, MIXED, POSITIVE, EUPHORIC}.

### No entries appear when viewing
Cause: Filter too specific or row not imported.  
Fix: Check your ticker & catalyst_id match exactly. Check import script summary.

### History showing duplicates
Cause: Summary or notes changed slightly (whitespace counts).  
Fix: Keep narrative_summary clean and consistent when editing.

---

# 7. Completed Deliverables

- `data/narratives.csv` template defined
- `narratives` SQLite table created
- `narrative_history` SQLite table created
- `import_narratives.py` implemented and tested
- `view_narratives.py` implemented and tested
- Narrative gap scoring and history rules baked in
- Slice 5 is fully complete

---

# End of Slice 5

