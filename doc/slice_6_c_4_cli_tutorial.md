# Slice 6C‑4 — Narrative Suggestions CLI Tutorial

Biotech Agent · Narrative Trust Boundary · Reviewer Walkthrough

---

This tutorial explains **how to use every CLI command** in `narrative_suggestions_cli` in a **practical, step‑by‑step way**.

It assumes:

- You are in the project root: `C:\dev\biotech-agent`
- Your virtual environment is active: `(.venv)`
- Your main DB is: `db/biotech_agent.db`

All examples use **realistic commands and explain what to expect**.

---

## 0. CLI Overview

The CLI module:

```bash
python -m scripts.narrative_suggestions_cli --help
```

shows the available subcommands:

- `list`       – list suggestions
- `show`       – inspect a single suggestion in detail
- `accept`     – mark a suggestion as human‑approved
- `reject`     – mark a suggestion as rejected
- `apply`      – apply an ACCEPTED suggestion to the DB
- `validate`   – run the validator on all suggestions
- `load-mock`  – load suggestions from a JSON file (for testing)

Global options (apply to all subcommands via shared parent parser):

- `--db`       – override DB path (defaults to `db/biotech_agent.db`)
- `--dry-run`  – show what would happen, but don’t write changes

---

## 1. `list` — See What Is in the Inbox

**Goal:** See which suggestions exist, and what state they’re in.

### Command

```bash
python -m scripts.narrative_suggestions_cli list --status PENDING
```

### What it does

- Connects to your SQLite DB.
- Joins `narrative_suggestions` to `narratives`.
- Filters by `status = 'PENDING'`.
- Prints a table with:
  - `id` (suggestion id)
  - `status` (PENDING / ACCEPTED / REJECTED)
  - `suggestion_type` (IMPROVE\_WHY\_IT\_MATTERS / ADD\_TAGS / CHECK\_TYPE)
  - `narrative_id`
  - `ticker`, `catalyst_id`, `narrative_type`
  - `created_at`, `updated_at`

### Example output

```text
id | status  | suggestion_type        | narrative_id | ticker | catalyst_id | narrative_type | created_at          | updated_at
---+---------+------------------------+--------------+--------+-------------+----------------+---------------------+--------------------
1  | PENDING | IMPROVE_WHY_IT_MATTERS | 10           | IONS   | PH3_LUPUS   | TRIAL          | 2025-12-03T21:40:27 | 2025-12-03T21:40:27
2  | PENDING | ADD_TAGS               | 10           | IONS   | PH3_LUPUS   | TRIAL          | 2025-12-03T21:40:27 | 2025-12-03T21:40:27
3  | PENDING | CHECK_TYPE             | 10           | IONS   | PH3_LUPUS   | TRIAL          | 2025-12-03T21:40:27 | 2025-12-03T21:40:27
```

### How to use it

- Run it before every review session to see your **inbox** of suggestions.
- You can omit `--status` to see all suggestions regardless of status:
  ```bash
  python -m scripts.narrative_suggestions_cli list
  ```

---

## 2. `show` — Inspect a Single Suggestion

**Goal:** Inspect the full payload for a specific suggestion, including the proposed change and context.

### Command

```bash
python -m scripts.narrative_suggestions_cli show --id 1
```

### What it does

- Looks up suggestion with `id = 1`.
- Joins to `narratives` to show:
  - `narrative_id`
  - `ticker`, `catalyst_id`, `narrative_type`
  - `status`, timestamps
- Parses and pretty‑prints the `payload_json`.

### Example output (IMPROVE\_WHY\_IT\_MATTERS)

```text
Suggestion id=1
  narrative_id     : 10
  ticker           : IONS
  catalyst_id      : PH3_LUPUS
  narrative_type   : TRIAL
  suggestion_type  : IMPROVE_WHY_IT_MATTERS
  status           : PENDING
  created_at       : 2025-12-03T21:40:27
  updated_at       : 2025-12-03T21:40:27
  payload_json     :
{
  "reason": "Clarify why the PH3 lupus trial is decisive for IONS.",
  "model_metadata": {
    "model": "HUMAN_SG",
    "confidence": 1.0
  },
  "original_text": "If positive, this becomes standard of care.",
  "proposed_text": "If the PH3 lupus trial reads out positive, this likely becomes standard of care and could structurally re-rate IONS.",
  "diff_summary": "Made the standard-of-care implication more explicit and tied it directly to IONS re-rating.",
  "flags": {
    "length_changed": true,
    "tone_changed": false,
    "added_risks": false,
    "added_opportunities": true
  }
}
```

### How to use it

- Use `show` whenever you want to review **one suggestion in detail**.
- It is your equivalent of a **pull request diff view** for a narrative.
- No changes are made — it’s read‑only, safe to use anytime.

---

## 3. `validate` — Check All Suggestions for Problems

**Goal:** Run the full validator to see if any suggestions are malformed, orphaned, or inconsistent.

### Basic command

```bash
python -m scripts.narrative_suggestions_cli validate
```

### With CSV export

```bash
python -m scripts.narrative_suggestions_cli validate --output data/narrative_suggestions_validation.csv
```

### What it does

For each suggestion row, the validator:

1. Parses `payload_json` (checks valid JSON).
2. Validates base fields:
   - `suggestion_type` is one of the allowed enums.
   - `status` is PENDING/ACCEPTED/REJECTED.
   - `reason` is a non‑empty string.
   - `model_metadata.model` exists.
3. Runs type‑specific checks:
   - IMPROVE\_WHY\_IT\_MATTERS:
     - `original_text` present
     - `proposed_text` present
   - ADD\_TAGS:
     - `proposed_tags` list not empty
   - CHECK\_TYPE:
     - `current_type` & `proposed_type` in allowed `narrative_type` set
4. Checks the narrative link:
   - `narrative_id` must exist in `narratives` (otherwise `INVALID_ORPHANED`).

### Example output

```text
=== Suggestion Validation Summary ===
Total suggestions : 3
Valid             : 3
Invalid           : 0
[OK] Validation report written to data/narrative_suggestions_validation.csv
```

### How to use it

- Run this:
  - After loading mock suggestions.
  - Before starting a review session.
  - Before (eventually) wiring this into the pipeline.
- If `Invalid` > 0, open the CSV file to see which suggestions failed and why.

---

## 4. `accept` — Approve a Suggestion (No DB Content Change Yet)

**Goal:** Mark a suggestion as approved by a human reviewer. This **does not** change narratives or tags yet.

### Commands

Dry‑run (recommended first):

```bash
python -m scripts.narrative_suggestions_cli accept --id 2 --user HUMAN_SG --dry-run
```

Real change:

```bash
python -m scripts.narrative_suggestions_cli accept --id 2 --user HUMAN_SG
```

### What it does

- Looks up suggestion by `id`.
- Confirms `status` is currently `PENDING`.
- In dry‑run mode:
  - Prints the planned change: `PENDING -> ACCEPTED` and `decided_by`.
  - Makes **no** DB change.
- In real mode:
  - Updates `status` to `ACCEPTED`.
  - Updates `updated_at` with current timestamp.

### Example output (dry‑run)

```text
Will set suggestion id=2 status PENDING -> ACCEPTED, decided_by=HUMAN_SG
[DRY-RUN] No changes written.
```

### Example output (real)

```text
Will set suggestion id=2 status PENDING -> ACCEPTED, decided_by=HUMAN_SG
[OK] Status updated.
```

### How to use it

- Use `accept` when you have read the suggestion (via `show`) and agree with it **in principle**.
- This flags it as eligible for `apply`, but does **not** apply the change.
- If a suggestion is not good, use `reject` instead (see next section).

---

## 5. `reject` — Explicitly Decline a Suggestion

**Goal:** Mark a suggestion as rejected. This marks the suggestion as “closed” and it cannot be applied.

### Command

```bash
python -m scripts.narrative_suggestions_cli reject --id 3 --user HUMAN_SG
```

### What it does

- Confirms `status` is PENDING.
- Updates `status` to `REJECTED`.
- Updates `updated_at` timestamp.

### How to use it

- Use this when:
  - The suggestion is incorrect.
  - The suggestion is obsolete.
  - The suggestion is superseded by a new one.
- Once rejected, the suggestion cannot go back to PENDING or ACCEPTED in 6C‑4.

---

## 6. `apply` — Make the Approved Change to the Database

**Goal:** Take an **ACCEPTED** suggestion and apply its change to the database.

`apply` has three modes, controlled by `--what`:

- `--what tags`           → apply ADD\_TAGS
- `--what why_it_matters` → apply IMPROVE\_WHY\_IT\_MATTERS
- `--what type`           → apply CHECK\_TYPE

### 6.1 General Rules

- The suggestion **must** have `status = ACCEPTED`.
- `--what` must match the `suggestion_type`:
  - `ADD_TAGS` ↔ `--what tags`
  - `IMPROVE_WHY_IT_MATTERS` ↔ `--what why_it_matters`
  - `CHECK_TYPE` ↔ `--what type`
- The suggestion is validated again before applying.

---

### 6.2 Applying Tag Suggestions (`--what tags`)

**Dry‑run:**

```bash
python -m scripts.narrative_suggestions_cli apply --id 2 --what tags --dry-run
```

**Real apply:**

```bash
python -m scripts.narrative_suggestions_cli apply --id 2 --what tags
```

**What happens:**

- Reads `payload.proposed_tags`.
- Looks up current tags in `narrative_tags` for that `narrative_id`.
- Computes which tags are new.
- Prints:
  - Existing tags
  - Proposed tags
  - Tags that will actually be added
- In dry‑run, no changes are written.
- In real mode, it inserts the new tags with `INSERT OR IGNORE`.

**Example dry‑run output:**

```text
Existing tags for narrative_id=10: []
Proposed tags: ['lupus', 'phase_3', 'standard_of_care', 'ions_pipeline']
Will add tags: ['lupus', 'phase_3', 'standard_of_care', 'ions_pipeline']
[DRY-RUN] No changes written.
```

**After real apply, you can check:**

```bash
python -c "import sqlite3; con=sqlite3.connect('db/biotech_agent.db'); print(con.execute('SELECT narrative_id, tag FROM narrative_tags WHERE narrative_id = 10').fetchall()); con.close()"
```

---

### 6.3 Applying WHY\_IT\_MATTERS Suggestions (`--what why_it_matters`)

**Dry‑run:**

```bash
python -m scripts.narrative_suggestions_cli apply --id 1 --what why_it_matters --dry-run
```

**Real apply:**

```bash
python -m scripts.narrative_suggestions_cli apply --id 1 --what why_it_matters
```

**What happens:**

- Fetches the current `why_it_matters` from `narratives`.
- Compares current DB value vs `payload.original_text`.
- Prints all three:
  - Current DB value
  - original\_text (from payload)
  - proposed\_text (from payload)
- If DB ≠ original\_text (after stripping whitespace):
  - Refuses to apply **unless** `--force` is used.

**Applying with drift (override):**

```bash
python -m scripts.narrative_suggestions_cli apply --id 1 --what why_it_matters --force
```

This will print a warning and proceed.

**After real apply, you can check:**

```bash
python -c "import sqlite3; con=sqlite3.connect('db/biotech_agent.db'); print(con.execute('SELECT id, ticker, catalyst_id, narrative_type, why_it_matters FROM narratives WHERE id = 10').fetchall()); con.close()"
```

You should see the new `why_it_matters` text.

---

### 6.4 Applying CHECK\_TYPE Suggestions (`--what type`)

**Dry‑run:**

```bash
python -m scripts.narrative_suggestions_cli apply --id 3 --what type --dry-run
```

**Real apply:**

```bash
python -m scripts.narrative_suggestions_cli apply --id 3 --what type
```

**What happens:**

- Fetches the DB `narrative_type` for that narrative.
- Compares DB value vs `payload.current_type`.
- If they differ, apply refuses.
- If they match, DB `narrative_type` is changed to `payload.proposed_type`.

This ensures you **don’t accidentally apply a suggestion onto the wrong state**.

---

## 7. `load-mock` — Seed the System with Test Suggestions

**Goal:** Insert a set of suggestions from a JSON file for testing or demos.

### Command (dry‑run)

```bash
python -m scripts.narrative_suggestions_cli load-mock --path data/mock_suggestions.json --dry-run
```

### Command (real, production DB)

```bash
python -m scripts.narrative_suggestions_cli load-mock --path data/mock_suggestions.json --allow-prod
```

### What the JSON must look like

```json
[
  {
    "narrative_id": 10,
    "suggestion_type": "IMPROVE_WHY_IT_MATTERS",
    "payload": {
      "reason": "Clarify why the PH3 lupus trial is decisive for IONS.",
      "model_metadata": {
        "model": "HUMAN_SG",
        "confidence": 1.0
      },
      "original_text": "If positive, this becomes standard of care.",
      "proposed_text": "If the PH3 lupus trial reads out positive, this likely becomes standard of care and could structurally re-rate IONS.",
      "diff_summary": "Made the standard-of-care implication more explicit and tied it directly to IONS re-rating.",
      "flags": {
        "length_changed": true,
        "tone_changed": false,
        "added_risks": false,
        "added_opportunities": true
      }
    }
  }
]
```

### Safety rule

When using the default DB (`db/biotech_agent.db`), `load-mock` **refuses** to run unless you pass `--allow-prod`.

This prevents accidentally polluting the production DB with test data.

---

## 8. Recommended Reviewer Workflow (Step‑by‑Step)

This is how a typical review session might look for you as HUMAN\_SG.

### Step 1 — See what’s in the inbox

```bash
python -m scripts.narrative_suggestions_cli list --status PENDING
```

### Step 2 — Inspect the most interesting suggestion

```bash
python -m scripts.narrative_suggestions_cli show --id 1
```

Read the payload:

- What is the proposal?
- Does the reasoning make sense?
- Is the change consistent with your view?

### Step 3 — Run a quick validation sweep

```bash
python -m scripts.narrative_suggestions_cli validate
```

If everything is valid, proceed. If some suggestions are invalid, review them in the CSV and fix or reject.

### Step 4 — Accept the suggestion(s) you agree with

```bash
python -m scripts.narrative_suggestions_cli accept --id 1 --user HUMAN_SG
```

If you don

---

## 9. **Reviewer Quick Cheat Sheet** (Fast Recall)
This is the **one‑screen reference** for daily use.

### **📥 Inbox**
```bash
python -m scripts.narrative_suggestions_cli list --status PENDING
```
See all suggestions waiting for review.

### **🔍 Inspect a suggestion**
```bash
python -m scripts.narrative_suggestions_cli show --id <ID>
```
Read payload, proposed text, tags, type change.

### **🧪 Validate everything**
```bash
python -m scripts.narrative_suggestions_cli validate
```
Ensure all suggestions are structurally correct.

### **👍 Accept**
```bash
python -m scripts.narrative_suggestions_cli accept --id <ID> --user HUMAN_SG
```
Marks suggestion ready to apply.

### **❌ Reject**
```bash
python -m scripts.narrative_suggestions_cli reject --id <ID> --user HUMAN_SG
```
Closes suggestion permanently.

### **📝 Apply — Why It Matters**
```bash
python -m scripts.narrative_suggestions_cli apply --id <ID> --what why_it_matters
```
Updates narrative text (with drift protection).

### **🏷️ Apply — Tags**
```bash
python -m scripts.narrative_suggestions_cli apply --id <ID> --what tags
```
Adds new canonical tags.

### **🔧 Apply — Type**
```bash
python -m scripts.narrative_suggestions_cli apply --id <ID> --what type
```
Updates narrative category.

### **🧪 Load mock suggestions (testing only)**
```bash
python -m scripts.narrative_suggestions_cli load-mock --path <FILE> --allow-prod
```
Seeds system with sample suggestions.

---
### **Mental Model Summary:**
- **list** → What changed?
- **show** → Do I agree?
- **validate** → Is it safe?
- **accept** → Yes, proceed.
- **apply** → Make it real.
- **reject** → No thanks.

---
This cheat sheet now gives you a *fast operational vocabulary* for the entire trust‑boundary workflow.

