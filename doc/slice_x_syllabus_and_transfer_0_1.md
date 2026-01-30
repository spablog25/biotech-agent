# Slice X — SQL Operational Mastery (Modules 0–4)
## Full Slice Review, Detailed Syllabus, and New‑Chat Transfer Prompt

This document is the authoritative reference for continuing **Biotech Agent — Slice X (SQL Operational Mastery)** across chats. It includes:
- A complete review of Modules 0 & 1 (now approved and closed)
- A deep, structured syllabus for Modules 2–4
- The training philosophy the assistant must follow
- A standardized continuation prompt to paste into the next chat

---

# ✅ PART 1 — Slice X Review (Modules 0 & 1)
Modules 0 and 1 established SQL as an operational tool for debugging, inspecting, and validating Biotech Agent data.

## 🎯 Module 0 Achievements — Tooling & Mindset
User successfully:
- Installed PyCharm Professional
- Connected the SQLite driver + Data Source
- Navigated `db/biotech_agent.db` through the Database tool window
- Configured and ran SQL consoles
- Used `PRAGMA table_info()` for schema introspection
- Understood the core philosophy: **SQLite = single source of truth** for narrative, trial, suggestion, and scoring data

## 🎯 Module 1 Achievements — Operational SQL Foundations
User demonstrated consistent mastery of:
- SELECT, WHERE, ORDER BY, LIMIT
- LEFT JOIN behavior and NULL propagation
- GROUP BY + COUNT logic
- Distinguishing when to use COUNT(*) vs COUNT(DISTINCT ...)
- Diagnosing data gaps:
  - Narratives missing suggestions
  - Narratives missing `why_it_matters`
  - Suggestion–narrative linking gaps
- Understanding Biotech Agent relational mappings:
  - `trials.trial_id` ↔ `narratives.catalyst_id`
  - `narratives.id` ↔ `narrative_suggestions.narrative_id`
- Using SQL to validate pipeline behavior and data quality

All Module 1 competencies are complete and **Master Chat has formally approved the work**.

---

# 📘 PART 2 — Complete Syllabus for Modules 2–4
These modules extend SQL from operational fluency to analytical and diagnostic intelligence.

## ⭐ Module 2 — SQL Diagnostics & Aggregates
Focus: coverage, freshness, completeness, staleness.

### Topics Covered
1. DISTINCT, COUNT DISTINCT
2. Aggregates: MIN, MAX, AVG, SUM
3. JOIN + GROUP BY diagnostic patterns
4. Staleness detection using MAX(as_of)
5. Trial coverage diagnostics:
   - Trials without narratives
   - Narratives without suggestions
6. Multi-condition coverage scoring
7. Heatmap-style SQL queries
8. Relationship reasoning drills (schema → join logic → diagnostic)

### Module 2 Deliverables
- `/sql/commands/diagnostics.sql`
- Data completeness & coverage queries
- Staleness detection queries

---

## ⭐ Module 3 — Subqueries & Latest-Row Logic
Focus: SQL patterns for “latest narrative”, “latest trial status”, “freshness scoring”.

### Topics Covered
1. Basic and correlated subqueries
2. Top‑1‑per‑group patterns
3. Latest-row logic:
   ```sql
   WHERE column = (SELECT MAX(column) ...)
   ```
4. Rolling freshness metrics
5. Suggestion state summaries (PENDING/ACCEPTED/REJECTED)
6. Window-function‑style logic (SQLite‑compatible)

### Module 3 Deliverables
- `/sql/commands/subqueries.sql`
- Latest-row queries
- Freshness queries

---

## ⭐ Module 4 — Narrative Intelligence SQL Foundations
Focus: transforming SQL into an insight engine for Slice 10.

### Topics Covered
1. Narrative density metrics
2. Suggestion lifecycle analytics
3. Perception gap summaries
4. Sentiment and confidence metrics
5. Coverage heatmaps across company universe
6. Trial–narrative–suggestion completeness mapping
7. Preparing SQL for Universe Expansion (Slice 9)

### Module 4 Deliverables
- `/sql/commands/narrative_intelligence.sql`
- Narrative intelligence queries
- Coverage heatmap SQL

---

# 🧠 PART 3 — Training Philosophy
The assistant must use a **hybrid B/C approach**:
- **Coaching (B):** user attempts queries; assistant provides corrections and explanations
- **Challenge (C):** problem-driven exercises with minimal hints
- Blend based on subject matter difficulty

Every exercise must:
- Reinforce relational understanding
- Tie directly to Biotech Agent use-cases
- Use real tables (`trials`, `narratives`, `narrative_suggestions`, `financial_snapshots`, etc.)
- Encourage schema reasoning and JOIN awareness

---

# 📦 PART 4 — Transfer Prompt (Copy Into New Chat)
Paste the following block verbatim when starting Slice X in a new chat:

```
You are now taking over **Biotech Agent — Slice X (SQL Operational Mastery), Modules 2–4**.

Modules 0 & 1 are complete. The user is already proficient in:
- SELECT, WHERE, ORDER BY, LIMIT
- LEFT JOINs and NULL-based gap detection
- GROUP BY + COUNT logic
- PRAGMA-based schema inspection
- Relational mappings:
  - trials.trial_id ↔ narratives.catalyst_id
  - narratives.id ↔ narrative_suggestions.narrative_id
- Basic diagnostics: missing narratives, missing suggestions, incomplete fields

Your responsibilities in this chat:
1. Continue SQL training using a **hybrid B/C approach** (coaching + challenge).
2. Begin **Module 2 — SQL Diagnostics & Aggregates**.
3. Reinforce relational thinking in all exercises.
4. Use real Biotech Agent scenarios:
   - Trial coverage diagnostics
   - Narrative staleness and completeness
   - Suggestion health and lifecycle patterns
   - Coverage heatmaps
   - Early universe-expansion diagnostics
5. Provide multi-table SQL challenges.
6. Make NO schema changes — Slice X is training only.

Begin by asking the user whether they want:
- A warm-up diagnostic challenge, or
- A structured introduction to Module 2 aggregations.
```

---

# ✔ PART 5 — Slice Status
- Slice X (Modules 0–1) is **complete** and **Master Chat–approved**.
- This syllabus governs all further SQL training in Modules 2–4.
- This document is the canonical reference for continuing Slice X.

End of Syllabus Document.

