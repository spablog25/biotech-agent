# Relational Map Diagram + SQL Challenge Queue (with Answers)

This document contains two components:

1. **A clear relational map diagram** for how Biotech Agent tables connect
2. **A SQL Challenge Queue** — questions at the top, answers at the bottom (folded logically)

---

# 📌 PART 1 — Relational Map Diagram

Below is a human-readable, ASCII-style diagram showing how the core tables relate.

```
+-------------------+              +-------------------------+
|      trials       |              |       narratives        |
+-------------------+              +-------------------------+
| trial_id (PK)     |<---------+   | id (PK)                 |
| ticker            |          |   | ticker                  |
| phase             |          +---| catalyst_id   (FK → trial_id)
| title             |              | narrative_type          |
| status            |              | as_of                   |
| ...               |              | why_it_matters          |
+-------------------+              +-------------------------+
                                           |
                                           | (One narrative → many suggestions)
                                           v
                               +---------------------------+
                               |   narrative_suggestions   |
                               +---------------------------+
                               | id (PK)                   |
                               | narrative_id  (FK → narratives.id)
                               | suggestion_type           |
                               | payload_json              |
                               | status                    |
                               +---------------------------+
```

### 🔑 KEY POINTS

- **trials.trial\_id** connects to **narratives.catalyst\_id**
- **narratives.id** connects to **narrative\_suggestions.narrative\_id**
- `ticker` is NOT a relational key — it's an attribute
- Joins should follow ID-like fields (trial\_id, catalyst\_id, narrative\_id)

This map will guide all SQL exercises in Modules 2–4.

---

# 📌 PART 2 — SQL Challenge Queue (Questions Only)

Add new challenges below as you learn. These are training prompts modeled after Slice 9/10 needs.

---

## ⭐ Challenge 1 — Find trials with *no* matching narratives

Return `trial_id`, `ticker`.

---

## ⭐ Challenge 2 — Count how many narratives per ticker have missing `why_it_matters`

Sort by the highest count.

---

## ⭐ Challenge 3 — Identify narratives that have **narratives but no suggestions**

Return: `narrative_id`, `ticker`, `as_of`.

---

## ⭐ Challenge 4 — For each ticker, find the date of its *latest* narrative

Return: `ticker`, `latest_as_of`.

---

## ⭐ Challenge 5 — Suggestion lifecycle summary

For each `suggestion_type`, count how many suggestions are:

- `PENDING`
- `ACCEPTED`
- `REJECTED`

---

## ⭐ Challenge 6 — Multi-table completeness heatmap

For each ticker, compute:

-
  # of trials
-
  # of narratives
-
  # of suggestions

Sort by ascending total coverage (least covered tickers first).

---

## ⭐ Challenge 7 — Trial → Narrative staleness detection

Find trial-linked narratives where:

- `as_of` is older than 30 days from the newest narrative for that ticker

---

## ⭐ Challenge 8 — Missing catalyst assignment

Find narratives where:

- `catalyst_id` is NULL
- ticker HAS trials in the trials table (This indicates incomplete wiring.)

---

# ---------------------------------------

# ANSWERS (Do Not Look Until You Try!)

# ---------------------------------------

# 📌 Challenge 1 — Answer

```sql
SELECT t.trial_id, t.ticker
FROM trials t
LEFT JOIN narratives n
    ON n.catalyst_id = t.trial_id
WHERE n.id IS NULL;
```

**Explanation:** If LEFT JOIN produces NULL on the narrative side, the trial has no narrative.

---

# 📌 Challenge 2 — Answer

```sql
SELECT ticker, COUNT(*) AS missing_fields
FROM narratives
WHERE why_it_matters IS NULL OR TRIM(why_it_matters) = ''
GROUP BY ticker
ORDER BY missing_fields DESC;
```

**Explanation:** Direct completeness check per ticker.

---

# 📌 Challenge 3 — Answer

```sql
SELECT n.id AS narrative_id, n.ticker, n.as_of
FROM narratives n
LEFT JOIN narrative_suggestions s
    ON n.id = s.narrative_id
WHERE s.id IS NULL;
```

**Explanation:** NULL join = missing suggestions.

---

# 📌 Challenge 4 — Answer

```sql
SELECT ticker, MAX(as_of) AS latest_as_of
FROM narratives
GROUP BY ticker;
```

**Explanation:** MAX identifies most recent narrative.

---

# 📌 Challenge 5 — Answer

```sql
SELECT suggestion_type, status, COUNT(*) AS cnt
FROM narrative_suggestions
GROUP BY suggestion_type, status
ORDER BY suggestion_type, status;
```

**Explanation:** Two-dimensional grouping across lifecycle state.

---

# 📌 Challenge 6 — Answer

```sql
SELECT t.ticker,
       COUNT(DISTINCT t.trial_id) AS trial_count,
       COUNT(DISTINCT n.id)        AS narrative_count,
       COUNT(DISTINCT s.id)        AS suggestion_count
FROM trials t
LEFT JOIN narratives n
    ON n.ticker = t.ticker
LEFT JOIN narrative_suggestions s
    ON s.narrative_id = n.id
GROUP BY t.ticker
ORDER BY (trial_count + narrative_count + suggestion_count) ASC;
```

**Explanation:** Consolidates trial, narrative, suggestion coverage.

---

# 📌 Challenge 7 — Answer

```sql
WITH latest AS (
    SELECT ticker, MAX(as_of) AS latest_as_of
    FROM narratives
    GROUP BY ticker
)
SELECT n.id, n.ticker, n.as_of, l.latest_as_of
FROM narratives n
JOIN latest l
    ON n.ticker = l.ticker
WHERE n.as_of < DATE(l.latest_as_of, '-30 days');
```

**Explanation:** Compares narrative freshness relative to latest.

---

# 📌 Challenge 8 — Answer

```sql
SELECT n.id, n.ticker, n.catalyst_id
FROM narratives n
JOIN trials t
    ON t.ticker = n.ticker
WHERE n.catalyst_id IS NULL;
```

**Explanation:** Ticker has trials → narrative missing catalyst assignment.

---

# END OF DOCUMENT

