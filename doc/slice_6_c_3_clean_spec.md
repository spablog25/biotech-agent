# Slice 6C-3 – Narrative Metadata & Importer Spec (Clean Version)

This document provides the **clean, final version** of the Slice 6C-3 specification. It replaces the corrupted or partial canvas content previously shown. This version is *not* code — it is the structured PM-level specification for the slice.

---

# 1. Purpose of Slice 6C-3

Slice 6C-3 prepares the narrative subsystem for future AI/LLM-powered intelligence by standardizing metadata and enforcing strict boundaries. It introduces **no LLM usage**, **no scoring changes**, and **no pipeline changes**. It strictly improves backend metadata integrity.

This slice:

- Finalizes `narrative_type` taxonomy
- Defines `why_it_matters` classification and importer warnings
- Defines canonical tag storage (`narrative_tags`)
- Defines schema-only future table (`narrative_suggestions`)
- Adds a fully read-only validator (`narrative_metadata_check.py`)
- Updates importer behavior to enforce metadata contract

---

# 2. Narrative Metadata Fields

## 2.1 `narrative_type` (ENUM)

Approved values:

- `CORE_THESIS`
- `PIPELINE_UPDATE`
- `RISK_FLAG`
- `STREET_VIEW`
- `VALUATION_NOTE`
- `EXECUTION_CHECKIN`
- `STRATEGY_NOTE`
- `UNKNOWN` (legacy only — importer rejects it for new rows)

**Importer behavior:**

- Missing → ERROR → skip row
- Invalid → ERROR → skip row
- `UNKNOWN` → ERROR → skip row
- Any skipped rows → importer exits non‑zero

**Reasoning:** Provides a stable taxonomy for downstream LLM reasoning, filters, and dashboards.

---

## 2.2 `why_it_matters` (TEXT)

A short explanation of *why* the narrative is meaningful in investment terms.

### Classification (common to validator + importer):

- `MISSING` → NULL or whitespace
- `WEAK` → placeholder (e.g., "tbd", "n/a") or < 40 characters
- `OK` → meaningful text

### Importer behavior:

- `MISSING` or `WEAK` → **warning only**, row still imports
- `OK` → silent success

**Reasoning:** Encourages meaningful context while allowing rapid ingestion. Future LLM slices will improve missing/weak values.

---

## 2.3 Canonical Tag Storage – `narrative_tags`

Tags are no longer stored as raw comma‑separated strings. They are normalized to **snake\_case**, deduped, validated, and stored one-per-row.

Schema:

```sql
CREATE TABLE IF NOT EXISTS narrative_tags (
    narrative_id INTEGER NOT NULL,
    tag          TEXT NOT NULL,
    PRIMARY KEY (narrative_id, tag),
    FOREIGN KEY (narrative_id) REFERENCES narratives(id) ON DELETE CASCADE
);
```

### Importer behavior:

- Parse CSV tags → split by comma
- Normalize: lowercase, replace spaces/dashes → underscores
- Validate regex: `^[a-z0-9_]+$`
- Invalid tags → warning, skip
- Delete existing tags for narrative, then insert the new set
- Legacy column `narratives.tags` becomes **read‑only**

**Reasoning:** Creates clean, queryable, LLM-friendly tag metadata.

---

## 2.4 Future Table – `narrative_suggestions`

This table is **schema‑only**, no logic in 6C‑3.

```sql
CREATE TABLE IF NOT EXISTS narrative_suggestions (
    id              INTEGER PRIMARY KEY,
    narrative_id    INTEGER NOT NULL,
    suggestion_type TEXT NOT NULL,
    payload_json    TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'PENDING',
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    FOREIGN KEY (narrative_id) REFERENCES narratives(id) ON DELETE CASCADE
);
```

Allowed enums:

- `suggestion_type`: `IMPROVE_WHY_IT_MATTERS`, `ADD_TAGS`, `CHECK_TYPE`
- `status`: `PENDING`, `ACCEPTED`, `REJECTED`

**Reasoning:** Prepares the trust boundary for future AI-assisted improvements.

---

# 3. Validator – `narrative_metadata_check.py`

Purpose: **Read‑only health check** for metadata issues.

Checks:

- Invalid/missing `narrative_type`
- Missing/weak `why_it_matters`
- Invalid tag format or orphaned tags
- Invalid suggestion enums

Outputs:

- Console summary
- `data/narratives_metadata_issues.csv` (full issue list)

Behavior:

- Never modifies DB
- Always exit code 0

**Reasoning:** Provides transparent metadata quality reporting across the system.

---

# 4. Importer Contract – `import_narratives.py`

This slice updates the importer with three new responsibilities.

### 4.1 Plug‑in #1: Narrative Type Enforcement

- Evaluate `narrative_type`
- If missing/invalid/UNKNOWN → ERROR → skip row
- If any errors occur → importer exits non‑zero

This ensures all new metadata is clean.

---

### 4.2 Plug‑in #2: Why‑It‑Matters Quality Warning

- Classify text with `classify_why_it_matters`
- MISSING/WEAK → warning, do NOT block import
- OK → silent

This encourages quality without blocking rapid ingestion.

---

### 4.3 Plug‑in #3: Tag Normalization & Storage

Importer ensures:

- Split → normalize → validate → dedupe
- Store tags in canonical `narrative_tags`
- Leave legacy `tags` column untouched

This provides clean metadata for future narrative intelligence.

---

# 5. Definition of Done

Slice 6C‑3 is complete when:

- `narrative_tags` and `narrative_suggestions` tables exist
- Importer enforces `narrative_type` and warns on `why_it_matters`
- Tags are normalized + written to `narrative_tags`
- Validator script runs and surfaces metadata gaps
- No scoring, pipeline, or UI changes

---

# 6. Review of What Was Accomplished (Slice 6C‑3)

This section summarizes the complete work achieved in Slice 6C‑3 and provides a PM‑level review suitable for the Master Chat.

## 6.1 What Slice 6C‑3 Achieved

**1. Metadata standardization for narratives (critical for future LLM integration).**

- Introduced the first controlled vocabulary (`narrative_type`) for narrative classification.
- Implemented strict importer enforcement to prevent invalid or missing types.
- Eliminated taxonomy drift and ensured every future narrative has a clean metadata anchor.

**2. Added structured signal for decision‑making (**``**).**

- Added the classification `MISSING`, `WEAK`, `OK`.
- Importer now warns on low‑quality explanations but does not block ingestion.
- Provides future slices (6C-4/6C-5/10) with a clear surface area for AI‑assisted improvements.

**3. Introduced canonical tag normalization (**``**).**

- Created a normalized relational store for tags.
- Added tag parsing, normalization, validation, and deduplication.
- Enforced lowercase snake\_case taxonomy.
- Ensured tags can support future querying, LLM suggestions, and dashboards.

**4. Added future‑facing table (**``**).**

- Schema only — no logic, no LLM usage.
- Supports the future “Assistant Contract” that will allow AI to propose improvements.
- Establishes the trust boundary between human input and AI suggestions.

**5. Delivered a comprehensive metadata validator.**

- Scans the existing database for:
  - missing or invalid `narrative_type`
  - missing/weak `why_it_matters`
  - bad or orphaned tags
  - invalid suggestion statuses
- Generates a full diagnostic CSV report.
- Never mutates data (read‑only by design).

**6. Upgraded importer to enforce metadata contract without disrupting scoring or pipeline.**

- No scoring changes.
- No orchestration changes.
- No UI/dashboards changes.
- Existing pipeline scripts (`run_pipeline`, scoring, financials, trials) remain unaffected.

**7. The narrative subsystem is now structurally ready for:**

- LLM‑assisted metadata clean‑up.
- Narrative consistency checks.
- Automated suggestions.
- Narrative scoring enhancements.
- Company‑level intelligence summarization.

This completes all requirements of Slice 6C‑3.

---

# 7. Items Found That Were Ambiguous or Needed Clarification

During implementation, several areas were discovered where the scope or design could benefit from additional clarity. These are not blockers but recommendations for the Master Chat backlog:

### 7.1 Narrative Type Migration Strategy

- Existing DB rows contain legacy types (`TRIAL`, `PLATFORM`) or no type at all.
- 6C‑3 correctly does **not** rewrite legacy data.
- Recommendation: Add a migration plan in Slice 6C‑4 or 6C‑5 to backfill or classify old rows.

### 7.2 Ambiguity Around `narratives.tags` (legacy column)

- Currently retained as read‑only for compatibility.
- Recommendation: Define whether this column will be deprecated, auto‑synced, or removed in a later slice.

### 7.3 How Strict `why_it_matters` Should Ultimately Be

- 6C‑3 uses warning‑only behavior.
- Recommendation: Later slices should define whether future rules are stricter or if LLM‑drafted text can auto‑fill.

### 7.4 Catalyst and Trial Relationships

- Not in scope here but tightly linked to narrative classification.
- Recommendation: Consider explicitly connecting narrative\_type → catalyst metadata in future enhancements.

### 7.5 Versioning Behavior

- `narrative_history` captures snapshots per our Slice 6C‑1 contract.
- 6C‑3 introduces metadata but does not version tags separately.
- Recommendation: Consider whether `narrative_tags` should have versioning in the future.

---

# 8. Suggestions for Future Enhancements (Beyond 6C‑3)

These suggestions strengthen the entire Narrative Intelligence subsystem and connect Slice 6C‑3 to the long‑term roadmap.

## 8.1 LLM‑Driven Improvements (Slices 6C‑4 / 6C‑5 / 10)

- AI‑drafted `why_it_matters` explanations.
- AI classification of narrative\_type for new and existing rows.
- LLM‑recommended tag additions/removals.
- LLM‑based consistency checks (e.g., risk flags without explanations).

## 8.2 Narrative Quality Scoring

- A future scoring dimension for metadata completeness and quality.
- Could feed into company‑level confidence or perception models.

## 8.3 Full Narrative Dashboard

- Tag browser
- Narrative completeness heatmap
- Quality distribution charts (missing/weak/OK)
- AI suggestion queue (pending/accepted/rejected)

## 8.4 Migration of Legacy Narratives

- Classify legacy rows into the new taxonomy.
- Backfill missing `why_it_matters`.
- Normalize old free‑form tags.

## 8.5 Integration Into Catalyst / Trial Intelligence

- Link `PIPELINE_UPDATE`, `RISK_FLAG`, and `STRATEGY_NOTE` narratives to catalyst timelines.
- Auto‑coherence checks between narrative, trial status, and financial score.

## 8.6 Narrative History Analysis Tools

- Ability to diff narrative changes over time.
- Longitudinal metadata improvement tracking.
- Narrative drift detection.

---

# 9. Ready for Slice 6C‑4

With Slice 6C‑3 completed, the narrative subsystem now has:

- Clean metadata structure
- Enforced type taxonomy
- Metadata quality diagnostics
- Canonical tag storage
- Future AI suggestion scaffolding

Slice 6C‑4 will build the **trust boundary + assistant contract**, enabling:

- AI suggestions without direct DB modification
- Human approval workflows
- Narrative metadata refinement loops

