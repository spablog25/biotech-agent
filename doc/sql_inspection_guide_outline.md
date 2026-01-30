# SQL Inspection Guide (Biotech Agent) – Outline

## 1. Introduction
1.1 Purpose of this guide  
- Make the user operationally fluent in SQL **for Biotech Agent**  
- Emphasize “SQLite as the single source of truth”

1.2 What this guide is *not*  
- No schema changes, no pipeline changes, no SQL theory deep-dive

1.3 Prerequisites  
- PyCharm Pro installed  
- `db/biotech_agent.db` present and pipeline run at least once

---

## 2. Mental Model: SQLite in Biotech Agent
2.1 Where the database lives  
- Path and how it’s created/updated by the pipeline

2.2 Key tables at a glance  
- `companies`, `financial_snapshots`  
- `trials`, `trial_status_history`  
- `narratives`, `narrative_history`, `narrative_tags`, `narrative_suggestions`

2.3 Trust boundary & “source of truth”  
- What lives in SQLite vs CSV vs Python code  
- Read-only inspection vs write/change (forbidden in this slice)

---

## 3. Tooling Setup
3.1 PyCharm Database Console (primary cockpit)  
- Open Database tool window  
- Add / recreate the `biotech_agent.db` data source  
- Fixing driver issues (summary of reset steps)

3.2 DB Browser for SQLite (optional / backup cockpit)  
- When and why you might use it

3.3 Python REPL + `sqlite3` (power-user lane)  
- Minimal pattern for quick one-off checks  
- How this differs from using the console

---

## 4. Core Inspection Patterns (Layer 1: “I can see everything”)
4.1 Listing tables and basic metadata  
- `sqlite_master` queries  
- PyCharm UI table list

4.2 Inspecting a single table  
- `SELECT * FROM table LIMIT 10;`  
- When to use `ORDER BY`

4.3 Inspecting table structure  
- `PRAGMA table_info(table_name);`  
- Reading column names, types, NOT NULL, defaults

4.4 Basic filtering (WHERE)  
- Single-condition filters  
- Multiple conditions with `AND` / `OR`

4.5 Sorting and limiting results  
- `ORDER BY` ASC/DESC  
- `LIMIT` for “peek” queries

---

## 5. Operational SQL for Biotech Agent
5.1 COUNTs & sanity checks  
- `SELECT COUNT(*) FROM ...` patterns  
- Comparing row counts between tables

5.2 GROUP BY for quick summaries  
- Suggestions by status/type  
- Narratives by ticker / narrative_type

5.3 Simple JOINs for debugging  
- JOIN `narratives` ↔ `narrative_suggestions` on `narrative_id`  
- JOIN `trials` ↔ `trial_status_history` on `trial_id`

5.4 Using WHERE + JOIN to confirm pipeline behavior  
- Finding missing suggestions  
- Verifying new trial status rows  
- Surfacing anomalies flagged by diagnostics

---

## 6. Slice-focused Debug Recipes
6.1 Validating Slice 3 (companies + catalysts + master view)  
- Key queries to confirm company coverage

6.2 Validating Slice 4 (trials + status history)  
- Queries to check active trials, recent updates

6.3 Validating Slice 5–6C (narratives + metadata + suggestions)  
- Queries to check `narrative_type`, tags, suggestion status

6.4 Validating Slice 7 (run_pipeline)  
- Before/after checks around pipeline runs

---

## 7. Bonus Mastery: Performance & Safety
7.1 EXPLAIN QUERY PLAN (quick intro)  
- How to run it in PyCharm console  
- When it’s worth using (and when not)

7.2 Index basics in SQLite (read-only mindset)  
- Recognize that indexes exist; don’t change them in this slice

7.3 “Dangerous” operations you should **never** run here  
- `UPDATE` / `DELETE` / `DROP` / `VACUUM` in the project DB  
- Safe read-only patterns

7.4 Backups & safety habits  
- Copying `db/biotech_agent.db` before experiments  
- Using snapshot scripts / git to protect state

---

## 8. Quick Reference Snippets
8.1 Table exploration cheatsheet

8.2 Common WHERE/ORDER/LIMIT templates

8.3 Common JOIN templates for Biotech Agent tables

8.4 “If diagnostics say X, run query Y” lookup table

8.5 Common PyCharm console shortcuts  
- Run query, run selection, rerun last, toggle results panel

---

## 9. Troubleshooting
9.1 PyCharm connection/driver issues  
- Short recipe of the reset we used to fix `org.sqlite.JDBC` errors

9.2 Common SQL errors & what they usually mean  
- `no such table`  
- `no such column`  
- Syntax errors around quotes / semicolons

9.3 When to fall back to Python REPL or DB Browser

9.4 What to capture when asking for help (exact query, exact error, screenshot)

---

## 10. Validation Checklist (End of Guide)
10.1 Environment & tooling  
- PyCharm console connected and working  
- Can re-create the data source if needed

10.2 Core skills  
- Can list tables, inspect schemas, run PRAGMA  
- Can filter & sort data

10.3 Debugging skills  
- Can JOIN narratives ↔ suggestions  
- Can verify trial status history for a ticker  
- Can confirm a pipeline run wrote new rows where expected

10.4 Self-check: "I am ready for Slice 9 and Slice 10"  
- Confidence questions  
- Suggestions for what to practice next if any box feels weak

