# Biotech Agent – Slice 6C-4
**Trust Boundary & Assistant Contract (v1.1)**

> This slice defines how “intelligence” enters the narrative system: through structured suggestions, with human review only, and no auto-apply.

---

## 1. Purpose & Scope

Slice 6C-4 turns the narrative subsystem into a **controlled AI research engine**:

- All AI or human proposals enter as **structured suggestions** stored in `narrative_suggestions`.
- Suggestions are **reviewed and approved/rejected by humans only**, via a CLI.
- Even when a suggestion is accepted, it is only applied to `narratives` / `narrative_tags` via an explicit `apply` command.
- No automatic scoring, pipeline, or cross-table changes occur in this slice.

**Tables involved (read/write):**

- `narratives`
- `narrative_tags` (or equivalent narrative–tag mapping)
- `narrative_suggestions`

**Out-of-scope:**

- Any AI/LLM calls
- Any scoring or pipeline changes
- Any modifications to `trials`, `catalysts`, or `financials`
- Automatic metadata backfill or migration
- New log tables (e.g., `suggestion_apply_log`)

---

## 2. Core Enums & Identity

### 2.1 `suggestion_type` (v1 – hard-locked)

Only three suggestion types are allowed in this slice:

- `IMPROVE_WHY_IT_MATTERS`
- `ADD_TAGS`
- `CHECK_TYPE`

Any other value is **invalid** and must be flagged by the validator.

### 2.2 `status` (v1 – hard-locked)

- `PENDING`
- `ACCEPTED`
- `REJECTED`

**Allowed transitions:**

- `PENDING → ACCEPTED`
- `PENDING → REJECTED`

No other transitions are allowed in 6C-4. Future statuses such as `APPLIED` or `SUPERSEDED` may be introduced in later slices but are **not implemented here**.

### 2.3 Reviewer identity (`decided_by`)

- `decided_by` is a **free-text string** set by the CLI.
- Recommended conventions:
  - `"HUMAN_SG"` – manual suggestions or decisions by you.
  - `"HUMAN_<INITIALS>"` – other human reviewers.
  - `"SYSTEM_MIGRATION"` – internal or automated proposals.

There is no strict validation beyond "non-empty string" for 6C-4.

---

## 3. Canonical Types & Tags

### 3.1 Allowed `narrative_type`

For 6C-4, the canonical set of allowed narrative types is **hard-coded** in the CLI/validator as a Python constant, e.g.:

```python
ALLOWED_NARRATIVE_TYPES = {
    "CORE_THESIS",
    "RISK",
    "UPSIDE",
    "BACKGROUND",
    "OTHER",
    # (exact list aligned with Slice 6C-3 taxonomy)
}
```

- The validator and CLI **only trust this constant** for enforcement.
- Contract.md and the implementation must remain in sync with the taxonomy defined in Slice 6C-3.

### 3.2 Tag identifiers in `ADD_TAGS`

- `ADD_TAGS` suggestions reference tags by **string key**, not numeric IDs.
- Tags are **canonical snake_case** identifiers, for example:

  ```json
  "proposed_tags": [
    "gene_editing",
    "platform",
    "autoimmune"
  ]
  ```

- If a canonical tag registry table exists, validation may cross-check against it. If not, validation enforces shape (string, non-empty, snake_case) and treats mismatches as warnings.

### 3.3 Legacy / non-canonical tags

- Legacy tags that do not match the canonical set are treated as **WARN**, not **ERROR**.
- The validator may label them as `LEGACY_TAG`, but does not block the pipeline.
- Migration and cleanup of legacy tags are deferred to a later slice.

---

## 4. `narrative_suggestions` Logical Model

We do **not** modify the schema in 6C-4; we only read and write rows. Logically, each row represents:

> For this narrative, here is a suggestion of type X, with status Y, and payload Z.

Key columns (names taken from Slice 6C-3):

- `id` – INTEGER PRIMARY KEY
- `ticker` – TEXT (links to `narratives`)
- `catalyst_id` – TEXT/NULL (links to `narratives` where applicable)
- `narrative_type` – TEXT (matches `narratives.narrative_type`)
- `suggestion_type` – TEXT (`IMPROVE_WHY_IT_MATTERS` / `ADD_TAGS` / `CHECK_TYPE`)
- `status` – TEXT (`PENDING` / `ACCEPTED` / `REJECTED`)
- `payload_json` – TEXT (JSON-encoded payload)
- `created_at` – TEXT (ISO timestamp)
- `decided_at` – TEXT/NULL (set when accepted/rejected)
- `decided_by` – TEXT/NULL (reviewer identity)

No additional tables (such as apply logs) are introduced in this slice.

---

## 5. Shared JSON Payload Structure

Every suggestion payload stored in `payload_json` must be valid JSON and follow a type-specific schema. All payloads share a common base structure:

```jsonc
{
  "reason": "Short explanation of why this suggestion exists.",
  "model_metadata": {
    "model": "HUMAN_SG",
    "version": "v1",
    "run_id": "optional-run-id",
    "confidence": 0.9,
    "created_at": "2025-12-03T19:00:00"
  }
}
```

### 5.1 Base field rules

- `reason` (string, required)
  - Human- or model-written explanation.
  - Any non-empty string.

- `model_metadata` (object, required)
  - `model` (string, required)
    - Naming standard:
      - `"HUMAN_SG"` – your manual work.
      - `"HUMAN_<INITIALS>"` – other reviewers.
      - `"gpt-4.x"`, `"gpt-5.x"` – future AI versions.
      - `"SYSTEM_MIGRATION"` – internal/system-generated entries.
  - `version` (string or null, optional)
  - `run_id` (string, optional)
  - `confidence` (float 0.0–1.0, optional; may be null for human work)
  - `created_at` (ISO timestamp string, optional but recommended)

The validator must enforce at least:

- `reason` present and non-empty.
- `model_metadata.model` present and non-empty.

---

## 6. Type-Specific JSON Schemas

### 6.1 `IMPROVE_WHY_IT_MATTERS`

**Purpose:** Propose a new `why_it_matters` text for a narrative.

**Payload schema:**

```jsonc
{
  "reason": "...",
  "model_metadata": { ... },
  "original_text": "Current why_it_matters text at suggestion time.",
  "proposed_text": "New suggested why_it_matters text.",
  "diff_summary": "Optional human-readable summary of changes.",
  "flags": {
    "length_changed": true,
    "tone_changed": false,
    "added_risks": true,
    "added_opportunities": false
  }
}
```

**Field rules:**

- `original_text` (string, required)
- `proposed_text` (string, required, non-empty, trimmed)
- `proposed_text` must differ from `original_text` after trimming.
- `diff_summary` (string, optional)
- `flags` (object, optional, with boolean values if present)

**Drift rule (critical trust boundary):**

At apply time, the CLI compares:

- `payload.original_text` vs the current `narratives.why_it_matters`.

Behavior:

- If texts are identical → normal apply allowed.
- If texts differ:
  - Without `--force` → refuse to apply and instruct user: _"Narrative changed since suggestion was created. Use --force to override."_
  - With `--force` → allow apply, but prominently log that `--force` was used against a changed narrative.

This protects against merging outdated suggestions on top of newer human edits.

**Apply behavior:**

When a `IMPROVE_WHY_IT_MATTERS` suggestion is `ACCEPTED` and an explicit `apply` command is issued:

- Update `narratives.why_it_matters` to `proposed_text` for the target narrative row.
- Respect existing narrative versioning rules (e.g., `narrative_history` handling) defined in prior slices.
- Do not change `status` (remains `ACCEPTED`).

---

### 6.2 `ADD_TAGS`

**Purpose:** Propose additional canonical tags for a narrative.

**Payload schema:**

```jsonc
{
  "reason": "...",
  "model_metadata": { ... },
  "proposed_tags": [
    "gene_editing",
    "platform"
  ],
  "existing_tags_snapshot": [
    "platform"
  ],
  "notes": "Optional human notes about why these tags."
}
```

**Field rules:**

- `proposed_tags` (array of string, required, non-empty)
  - Each string is a canonical tag key (snake_case).
- `existing_tags_snapshot` (array of string, optional)
- `notes` (string, optional)

**Validation strictness:**

- `proposed_tags` must be non-empty and strings.
- If all `proposed_tags` are already present on the narrative:
  - Mark as **VALID + WARN**, not an error.
  - Reason: redundancy may still convey intent; we avoid blocking the workflow.

**Apply behavior:**

- For each tag in `proposed_tags`:
  - If the narrative does not yet have that tag → insert mapping.
  - If the tag is already present → skip (idempotent).
- No tags are removed by `ADD_TAGS` in 6C-4.

---

### 6.3 `CHECK_TYPE`

**Purpose:** Suggest a change to the `narrative_type` (e.g., `CORE_THESIS` → `RISK`).

**Payload schema:**

```jsonc
{
  "reason": "...",
  "model_metadata": { ... },
  "current_type": "CORE_THESIS",
  "proposed_type": "RISK",
  "rationale": "Slightly longer explanation of why this should be RISK.",
  "confidence_bucket": "MEDIUM"
}
```

**Field rules:**

- `current_type` (string, required)
  - Must be in `ALLOWED_NARRATIVE_TYPES`.
- `proposed_type` (string, required)
  - Must be in `ALLOWED_NARRATIVE_TYPES`.
- `current_type` and `proposed_type` must differ.
- `rationale` (string, required)
- `confidence_bucket` (string, optional)
  - If present, must be one of: `LOW`, `MEDIUM`, `HIGH`.

**Apply behavior:**

- Update `narratives.narrative_type` to `proposed_type` for the targeted narrative.
- Rely on existing narrative history/versioning rules from prior slices.
- No scoring or downstream changes are triggered by this slice.

---

## 7. Lifecycle & Orphan Handling

### 7.1 Suggestion lifecycle

**Creation:**

- Insert into `narrative_suggestions` with:
  - `status = 'PENDING'`
  - `created_at = now()`
  - `decided_at = NULL`
  - `decided_by = NULL`

**Review (CLI only):**

- `accept`:
  - Allowed only if current status is `PENDING`.
  - Sets:
    - `status = 'ACCEPTED'`
    - `decided_at = now()`
    - `decided_by = <user string>` (e.g. `"HUMAN_SG"`).

- `reject`:
  - Allowed only if current status is `PENDING`.
  - Sets:
    - `status = 'REJECTED'`
    - `decided_at = now()`
    - `decided_by = <user string>`.

**Apply:**

- Allowed only if:
  - `status = 'ACCEPTED'`
  - `suggestion_type` matches the `--what` target
  - Suggestion is **not orphaned** (see below)
  - Payload passes type-specific validation
- `apply` does **not** change `status`; the suggestion remains `ACCEPTED`.

There is no auto-transition or background process that accepts or applies suggestions.

### 7.2 Orphaned suggestions

A suggestion is considered **orphaned** if it no longer maps to a valid narrative row, e.g. because the narrative was deleted or remapped.

- The validator should flag such suggestions as `INVALID_ORPHANED`.
- In 6C-4, orphaned suggestions are **not deleted**; they remain as audit artifacts.
- `apply` must **refuse** to run on an orphaned suggestion.

---

## 8. CLI – Human Review Console

Entry point:

```bash
python -m scripts.narrative_suggestions_cli <subcommand> [options]
```

### 8.1 Global options

- `--db PATH` (optional, default: `db/biotech_agent.db`)
- `--dry-run` – perform all checks and print intended changes without writing to the DB.
- `--user NAME` – reviewer identity string (e.g. `"HUMAN_SG"`), used by `accept`, `reject`, and optionally logged by `apply`.

### 8.2 Single-ID rule (6C-4)

To keep the trust boundary strict in this slice:

- `accept`, `reject`, and `apply` each operate on **exactly one suggestion id** at a time.
- No batch operations, no `--all`, no ID ranges.

Batch capabilities may be introduced in a later slice once the workflow is fully battle-tested.

---

### 8.3 `list`

**Command:**

```bash
python -m scripts.narrative_suggestions_cli list --status PENDING
```

**Behavior:**

- Optional `--status` filter: one of `{PENDING, ACCEPTED, REJECTED}`.
- Default sort: `created_at DESC`.
- Output: simple, readable table, e.g.:

| id | status   | suggestion_type         | ticker | catalyst_id | narrative_type | created_at          | decided_by |
|----|----------|-------------------------|--------|-------------|----------------|---------------------|------------|
| 42 | PENDING  | IMPROVE_WHY_IT_MATTERS | IONS   | CAT001      | CORE_THESIS    | 2025-12-03T19:01:00 |            |

No pagination or advanced formatting in 6C-4.

---

### 8.4 `show`

**Command:**

```bash
python -m scripts.narrative_suggestions_cli show --id 42
```

**Behavior:**

- Fetches a single suggestion by ID.
- Prints a header (id, ticker, catalyst_id, suggestion_type, status, timestamps).
- Pretty-prints the JSON payload.
- Exits non-zero if the ID is not found.

---

### 8.5 `accept` & `reject`

**Commands:**

```bash
python -m scripts.narrative_suggestions_cli accept --id 42 --user "HUMAN_SG"
python -m scripts.narrative_suggestions_cli reject --id 43 --user "HUMAN_SG"
```

**Behavior:**

- Only valid when current `status = 'PENDING'`.
- Sets:
  - `status = 'ACCEPTED'` or `status = 'REJECTED'`
  - `decided_at = now()`
  - `decided_by = <user>`
- If `--dry-run` is provided, prints the intended change without writing.

---

### 8.6 `apply`

**Commands:**

```bash
# Apply tags from an ADD_TAGS suggestion
python -m scripts.narrative_suggestions_cli apply --id 41 --what tags

# Apply why_it_matters text
python -m scripts.narrative_suggestions_cli apply --id 42 --what why_it_matters

# Apply type change
python -m scripts.narrative_suggestions_cli apply --id 43 --what type

# Force apply if why_it_matters changed since suggestion creation
python -m scripts.narrative_suggestions_cli apply --id 42 --what why_it_matters --force
```

**Rules:**

- Only valid when:
  - `status = 'ACCEPTED'`
  - `suggestion_type` matches the `--what` operation
  - Suggestion is not orphaned
- The CLI re-validates `payload_json` before applying changes.
- For `IMPROVE_WHY_IT_MATTERS`, it enforces the drift rule with optional `--force`.
- Honors `--dry-run` by printing intended changes without writing.

`apply` does not change the `status`; the suggestion remains `ACCEPTED` after application.

---

### 8.7 `validate`

**Commands:**

```bash
python -m scripts.narrative_suggestions_cli validate
python -m scripts.narrative_suggestions_cli validate --output data/narrative_suggestions_validation.csv
```

**Behavior:**

- Inspects all rows in `narrative_suggestions` and checks:
  1. `suggestion_type` is one of the allowed values.
  2. `status` is one of the allowed values.
  3. `payload_json` parses as valid JSON.
  4. Base fields (`reason`, `model_metadata.model`) are present and non-empty.
  5. Type-specific payload rules are satisfied.
  6. Tag keys follow canonical rules; legacy tags raise warnings, not errors.
  7. Suggestions whose narratives no longer exist are flagged as `INVALID_ORPHANED`.

- Outputs a console summary:
  - Total suggestions
  - Count valid / invalid
  - Common error and warning categories

- If `--output` is provided, writes a CSV with one row per suggestion, including:
  - `id`, `ticker`, `suggestion_type`, `status`, `is_valid`, `errors`, `warnings`

The validator is strictly **read-only**; it never modifies `narratives`, `narrative_tags`, or `narrative_suggestions`.

---

### 8.8 `load-mock`

**Command:**

```bash
python -m scripts.narrative_suggestions_cli load-mock --path data/mock_suggestions.json
```

**Purpose:** Load mock suggestions for testing Slice 6C-4 logic.

**Production safeguard:**

- If `--db` (or default) points to `db/biotech_agent.db` (production DB):
  - Command must fail unless `--allow-prod` is explicitly passed.

Example:

```bash
# Fails on production DB
python -m scripts.narrative_suggestions_cli load-mock --path data/mock_suggestions.json

# Explicit override on production DB
python -m scripts.narrative_suggestions_cli load-mock --path data/mock_suggestions.json --allow-prod
```

**Input JSON format:**

```jsonc
[
  {
    "ticker": "IONS",
    "catalyst_id": "CAT001",
    "narrative_type": "CORE_THESIS",
    "suggestion_type": "IMPROVE_WHY_IT_MATTERS",
    "payload": {
      "reason": "Clarify thesis and risks.",
      "model_metadata": {
        "model": "HUMAN_SG",
        "confidence": 1.0
      },
      "original_text": "Old text...",
      "proposed_text": "New sharper text..."
    }
  }
]
```

**Behavior:**

- For each entry:
  - Validate `suggestion_type` and `payload` against the schemas.
  - On success, insert into `narrative_suggestions` with:
    - `status = 'PENDING'`
    - `created_at = now()`
    - `decided_at = NULL`
    - `decided_by = NULL`
- With `--dry-run`, print what would be inserted without writing.

---

## 9. Out-of-Scope Guarantees (6C-4)

This slice is **pure guardrails**. It explicitly does **not**:

- Call any AI models.
- Rewrite narrative text automatically.
- Change any scoring or ranking logic.
- Touch `trials`, `catalysts`, or `financials` tables.
- Perform automatic metadata backfill.
- Integrate `validate` into `run_pipeline`.
- Introduce any new tables beyond `narrative_suggestions` (already created in 6C-3).

All modifications to `narratives` and `narrative_tags` occur only when:

1. A human runs the CLI, and
2. Targets a single suggestion id, and
3. The command passes validation (with optional explicit `--force` where allowed).

This is the v1.1 **assistant contract** that all future AI reasoning must obey when interacting with the narrative system.

