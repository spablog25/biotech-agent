# Slice 6C-5 — Operational Wiring & Suggestion Flow

This README documents everything implemented in **Slice 6C-5** of the Biotech Agent project, including system-generated suggestions, reviewer tools, pipeline integration, and operational workflows.

This file is meant to serve as the canonical reference for how the narrative suggestion system works at the operational level.

---

## 🎯 1. Slice Mission

Enable the system to **detect metadata issues** and create **structured suggestions**—without modifying narratives—and surface those suggestions through:

- a **reviewer CLI** (`narrative_suggestions_cli summary`)
- a **pipeline warning block** inside `run_pipeline`

This slice connects the **trust boundary** (created in Slice 6C‑4) to the operational system.

**NO AI. NO auto-apply. NO narrative edits.**

---

## 🧱 2. Architectural Guarantees

This slice preserves the following hard constraints:

- **Human approval barrier is absolute**
- **Narratives are never modified automatically**
- **No schema changes**
- **No new suggestion types**
- **Deterministic + idempotent behavior**
- **Diagnostics-only creation** (Importer creation will come in a later slice)

---

## 🔍 3. What Suggestions Can Be Auto‑Created?

Diagnostics automatically create suggestions **only** for the following anomalies:

### 3.1 Missing Tags
- `suggestion_type`: `ADD_TAGS`
- `payload_json.anomaly`: `MISSING_TAGS`
- Trigger: Narrative has 0 tags.

### 3.2 Legacy Tags Present
- `suggestion_type`: `ADD_TAGS`
- `payload_json.anomaly`: `LEGACY_TAGS`
- Trigger: Narrative contains deprecated tags.

### 3.3 Invalid `narrative_type`
- `suggestion_type`: `CHECK_TYPE`
- `payload_json.anomaly`: `INVALID_TYPE`

### 3.4 Missing `why_it_matters`
- `suggestion_type`: `IMPROVE_WHY_IT_MATTERS`
- `payload_json.anomaly`: `MISSING_WHY_IT_MATTERS`

### 3.5 WEAK `why_it_matters`
- `suggestion_type`: `IMPROVE_WHY_IT_MATTERS`
- `payload_json.anomaly`: `WEAK_WHY_IT_MATTERS`

### 3.6 Legacy Row / Schema Drift
- `suggestion_type`: `CHECK_TYPE`
- `payload_json.anomaly`: `LEGACY_ROW` or `SCHEMA_DRIFT`

### 🔐 Allowed Suggestion Types (Hard Lock)
- `ADD_TAGS`
- `IMPROVE_WHY_IT_MATTERS`
- `CHECK_TYPE`

No other suggestion types may be created in this or prior slices.

---

## 🔁 4. Idempotency Rule

A new PENDING suggestion is created **only if**:

- no existing PENDING suggestion matches `(narrative_id, suggestion_type, anomaly)`.

If a suggestion was previously **ACCEPTED** or **REJECTED** and the anomaly remains, a new PENDING suggestion **is allowed**.

This ensures natural review cycles without spam.

---

## 📦 5. Suggestion Payload Structure

Diagnostics use **minimal payload JSON**:

```json
{
  "narrative_id": 10,
  "anomaly": "MISSING_TAGS",
  "reason": "Narrative has no tags; add at least one from the canonical tag list."
}
```

Payloads **do not** include auto-generated tags, examples, or rewrites (future intelligence slice).

---

## 🖥 6. Reviewer CLI — `narrative_suggestions_cli summary`

Command:
```bash
python -m scripts.narrative_suggestions_cli summary
```

### What it shows:
1. Total suggestion count
2. Status breakdown (`PENDING`, `ACCEPTED`, `REJECTED`)
3. Pending suggestions by type:
   - `ADD_TAGS`
   - `IMPROVE_WHY_IT_MATTERS`
   - `CHECK_TYPE`
4. Top tickers/narratives with the most PENDING
5. Pending anomalies (derived from `payload_json.anomaly`)

**Behavior:** strictly read‑only. No status transitions, no narrative changes.

---

## 🚦 7. Pipeline Integration — Warning‑Only Visibility

At the end of:
```bash
python -m scripts.run_pipeline
```

A new block appears:

### Case A — No PENDING suggestions
```
=== Narrative Suggestions (warnings only) ===
Narrative suggestions: none pending.
```

### Case B — With PENDING suggestions
```
=== Narrative Suggestions (warnings only) ===
Pending total      : 7
  ADD_TAGS                 : 3
  IMPROVE_WHY_IT_MATTERS   : 2
  CHECK_TYPE               : 2
(Review details with: python -m scripts.narrative_suggestions_cli summary)
```

### Rules for this block:
- No changes to exit codes
- No changes to step ordering
- No DB writes
- Zero trust-boundary interaction

This is strictly an operational visibility layer.

---

## 🧭 8. Operator Workflow

### Step 1 — Run the pipeline
```bash
python -m scripts.run_pipeline --skip-narratives-import
```
(Temporary during 6C‑5; importer wiring will be fixed later.)

### Step 2 — Inspect warning block
- If none pending → no action
- If pending → proceed to CLI

### Step 3 — Use reviewer CLI
```bash
python -m scripts.narrative_suggestions_cli summary
```
- Identify problem narratives
- Decide what to fix first

### Step 4 — Manually update narratives (outside this slice)
- Add tags
- Fix type
- Improve why_it_matters
- Mark suggestions ACCEPTED / REJECTED

### Step 5 — Re-run pipeline
- Ensure warnings cleared
- Confirm diagnostics no longer raise anomalies

This establishes a **repeatable narrative hygiene loop** with zero automation risk.

---

## 🪜 9. Suggestion Flow Diagram

```
            ┌─────────────────────────┐
            │ narrative_diagnostics   │
            │  (metadata checks)      │
            └───────────┬─────────────┘
                        │
                        │ detects anomaly in narratives
                        │  • missing/legacy tags
                        │  • invalid narrative_type
                        │  • MISSING/WEAK why_it_matters
                        │  • legacy narrative row
                        │  • schema drift in metadata
                        ▼
             ┌────────────────────────────┐
             │ narrative_suggestions      │
             │  (SQLite table)           │
             └───────────┬───────────────┘
                         │ human review only
                         ▼
      ┌──────────────────┴───────────────────┐
      │                                      │
      ▼                                      ▼
┌───────────────────────┐        ┌─────────────────────────┐
│ CLI – suggestions     │        │ run_pipeline warnings   │
│ python -m             │        │ python -m               │
│   scripts.narrative_  │        │   scripts.run_pipeline  │
│   suggestions_cli     │        │                         │
│   summary             │        │                         │
└───────────────────────┘        └─────────────────────────┘
         │  (detailed view)                │  (badges only)
         ▼                                  ▼
   Reviewer decides:                  Operator sees:
   - leave PENDING                    - total PENDING suggestions
   - ACCEPTED / REJECTED              - breakdown by type
   (future slice handles UI)          - reminder to run summary
```

---

## 🧪 10. Integration Testing Approach

### Phase 1 — Manual seeding (temporary)
Insert artificial PENDING suggestions to test:
- CLI
- pipeline warning block

### Phase 2 — Diagnostics wiring
Diagnostics now automatically create suggestions for:
- Missing/legacy tags
- Missing/weak why_it_matters
- Invalid type

Importer suggestion creation is deferred to a future slice.

---

## 📌 11. Known Follow‑Up Slices (Out of Scope)

### A. Fix `import_narratives` wiring
`run_pipeline` does not pass `--csv` / `--db`.  
Temporary workaround: `--skip-narratives-import`

### B. Richer suggestion payloads
Will be implemented in the intelligence slices.

---

## 🧩 12. Summary

Slice 6C‑5 successfully delivered:

- Deterministic suggestion generation from diagnostics
- A full reviewer-facing summary tool
- Pipeline-level visibility (warnings-only)
- Clear operator workflow
- Strict enforcement of the trust boundary
- Zero schema or behavioral changes to narratives themselves

This slice completes the operational wiring of the narrative suggestion system.

---

