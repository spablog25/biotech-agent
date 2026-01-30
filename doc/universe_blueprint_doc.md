# Biotech Agent – Universe Blueprint (Slice 9A)

## Overview
Slice 9A establishes the **Universe Blueprint** for Biotech Agent — the structural definition of which biotech companies are included in the system's active analytical universe.

This slice does **not** import trials, add narratives, or alter scoring. Instead, it provides:
- A canonical **universe file** (`data/universe_companies.csv`)
- A read-only **summary script** (`scripts/universe_summary.py`)
- SQL-based **validation checks** (`sql/commands/universe_checks.sql`)
- Documentation for how the universe interacts with the broader Biotech Agent architecture

This provides the foundation for future slices (9B–9D and Slice 10).

---

## 1. Universe File Structure

### Location
```
data/universe_companies.csv
```

This file defines the **active biotech universe** — the set of companies that Biotech Agent will track in depth.

### Required Columns
- `ticker` – Must be uppercase and match the company's primary ticker used across the system.
- `name` – Human-readable company name.
- `universe_tier` – One of: `CORE`, `WATCH`, `LOW`.

### Optional Columns
- `therapeutic_area` – Free-form tags (e.g., `oncology`, `rare_disease;RNA`).
- `market_cap_band` – `MEGA`, `LARGE`, `MID`, `SMALL`, `MICRO`, `NANO`.
- `notes` – For metadata such as `pilot_name`, internal flags, reminders, etc.

### Editing Rules
- The universe file is **hand-editable**.
- It is the **single source of truth** for universe membership.
- All tickers must eventually be present in `companies_master.csv` once imported.

---

## 2. Universe Summary Script

### Location
```
scripts/universe_summary.py
```

### Purpose
A diagnostic, read-only command that:
- Loads the Universe CSV
- Summarizes CORE/WATCH/LOW distribution
- Checks for duplicates
- Validates tier values
- Cross-checks tickers against `companies_master.csv`

### Usage
From project root:
```
python -m scripts.universe_summary
```

### Example Output
```
Universe size: 42
CORE: 17
WATCH: 16
LOW: 9
✔ No duplicates
✔ All tiers valid
[WARN] Missing in companies_master: VRTX, REGN, AMGN, ...
```

### When to Run
- After modifying `universe_companies.csv`
- Before adding new companies to the catalog
- As part of debugging or review cycles

---

## 3. SQL Validation Checks

### Location
```
sql/commands/universe_checks.sql
```

### Purpose
Reusable SQL queries for validating the universe **once it is represented in SQLite**.

These checks mirror the Python validation but operate on the database representation (introduced in later slices).

### Queries Included
1. Universe tickers missing from `companies_master`
2. Invalid or missing `universe_tier` values
3. Counts by tier

### When to Use
- In PyCharm Pro via the SQL console
- During catalog/ingestion growth (e.g., Slice 9B and 9D)

---

## 4. Relationship to `companies_master`

### companies_master.csv
- Built by `scripts.build_company_master`
- Represents the **full company catalog** (broader than the universe)

### universe_companies.csv
- A **subset** of `companies_master`
- Controls which companies Biotech Agent deeply analyzes

### Important
If a ticker appears in the universe but not in the catalog, `universe_summary` will warn. This indicates that the base catalog needs updating before deeper analysis can proceed.

---

## 5. Future Slice Integration

### Slice 9B – Trials Expansion
- Universe tickers drive which companies require trial imports.
- Missing trials → suggestions and diagnostics.

### Slice 9C – Narrative Coverage
- Ensures every CORE/WATCH company has at least baseline narrative coverage.
- Identifies gaps for automated suggestions.

### Slice 9D – Scoring + Universe Snapshot
- Scoring applied across the Universe
- Produces your weekly/daily **Universe Snapshot** outputs

### Slice 10 – Automated Universe Expansion
Planned future capability:
- Auto-detect biotech companies from Russell 3000 or other sources
- Rule-based classification
- Tiering suggestions (CORE, WATCH, LOW)
- Scalable ingestion pipeline

---

## 6. Developer Workflow
Typical workflow for updating the Universe:

1. **Edit** `data/universe_companies.csv`
2. **Run** `python -m scripts.universe_summary`
3. Resolve warnings (e.g., missing tickers)
4. Add new companies to catalog inputs if needed
5. Re-run pipeline via `scripts.run_pipeline`

The summary script acts as a “lint” tool for Universe quality.

---

## 7. Deliverables in Slice 9A
- ✔ Universe Blueprint (CSV)
- ✔ Read-only Summary Script
- ✔ SQL Validation File
- ✔ Documentation (this file)

This completes the structural foundations of Slice 9A.

---

## End of Document

