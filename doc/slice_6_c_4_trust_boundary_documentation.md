# **Slice 6C‑4 — Trust Boundary Documentation**

### Biotech Agent Project

---

This document contains the **full specification**, **troubleshooting guide**, and the **Master Chat summary** for Slice 6C‑4.\
It represents the **formal trust boundary** governing how AI-generated narrative suggestions enter the system.

It is the authoritative reference for:

- the CLI
- the schema-level guardrails
- the lifecycle and approval rules
- allowed suggestion types
- payload JSON formats
- human‑in‑the‑loop constraints
- future LLM integration (Slices 10+)

---

# **SECTION 1 — Contract.md (The Constitution)**

## **1.1 Purpose**

Slice 6C‑4 defines the **Trust Boundary** of the Biotech Agent narrative system.\
This boundary ensures that:

- No AI suggestions modify database content without explicit human approval.
- All proposals follow a strict, validated structure.
- All writes reflect intentional human decisions.
- The system is deterministic, auditable, and safe.

It is the architectural foundation for future intelligent narrative systems.

---

# **1.2 Allowed Suggestion Types (Hard‑Coded Enum)**

Only the following suggestion types are allowed in Slice 6C‑4:

### ``

Proposes a refined `why_it_matters` text.

### ``

Proposes new canonical narrative tags for a narrative.

### ``

Proposes a reclassification of the narrative’s `narrative_type`.

**No other suggestion types are permitted.**\
All new types must be approved and added in a future slice.

---

# **1.3 Suggestion Status Lifecycle**

Allowed statuses:

- **PENDING** – default on creation
- **ACCEPTED** – manually approved by human reviewer
- **REJECTED** – manually rejected

No other statuses exist in this slice.

### **Rules**

- Only PENDING → ACCEPTED is allowed.
- Only PENDING → REJECTED is allowed.
- ACCEPTED → APPLIED is **not** stored as a DB status (no `APPLIED` status in 6C‑4).
- ACCEPTED suggestions may be applied exactly once.
- REJECTED cannot be reversed.

---

# **1.4 Required JSON Payload Structure**

Each suggestion includes:

```
payload_json: {
  "reason": "...",
  "model_metadata": {
    "model": "gpt-5.x / HUMAN_SG / SYSTEM_MIGRATION",
    "confidence": 0.0–1.0
  },
  ... type-specific fields ...
}
```

### **1.4.1 Fields required for all suggestion types**

- `reason`: string
- `model_metadata.model`: string (naming convention below)
- `model_metadata.confidence`: float (optional)

### **1.4.2 IMPROVE\_WHY\_IT\_MATTERS payload requirements**

```
{
  "original_text": "...",   # exact DB value at creation time
  "proposed_text": "...",   # refined version
  "diff_summary": "...",     # human-readable summary
  "flags": { ... }            # optional
}
```

Additional rule:\
If `original_text` does **not** match current DB text at apply time → **hard block** unless `--force` is used.

---

### **1.4.3 ADD\_TAGS payload requirements**

```
{
  "proposed_tags": ["tag1", "tag2", ...],
  "existing_tags_snapshot": [...],  # optional
  "notes": "..."                  # optional
}
```

Rules:

- Tags must be snake\_case strings.
- Proposed tags may include duplicates → validated as WARN, not ERROR.
- If all tags already exist → valid + WARN.

---

### **1.4.4 CHECK\_TYPE payload requirements**

```
{
  "current_type": "TRIAL / PLATFORM / CORE_THESIS / ...",
  "proposed_type": "same set",
  "rationale": "why",
  "confidence_bucket": "LOW / MEDIUM / HIGH"  # optional
}
```

Rules:

- Both `current_type` and `proposed_type` must be from hard-coded enum.
- If current\_type ≠ DB value at apply time → reject apply.
- If identical → valid + WARN.

---

# **1.5 Allowed narrative\_type values**

Hard-coded in this slice:

```
CORE_THESIS
RISK
UPSIDE
BACKGROUND
OTHER
TRIAL
PLATFORM
```

These are the only allowed values for `CHECK_TYPE`.

---

# **1.6 Reviewer Identity Rules**

`decided_by` is a **free‑form string** (human readable).\
Recommended values:

- `HUMAN_SG` — real human
- `gpt-5.x` — future AI suggestions
- `SYSTEM_MIGRATION` — internal migrations

*No formal validation required in 6C‑4.*

---

# **1.7 Trust Boundary Rules**

The assistant and CLI **MUST NOT**:

- auto‑apply any suggestion
- mutate narratives without explicit `apply` command
- modify suggestion payloads
- generate new suggestion types
- skip validation
- override status transitions
- rewrite narrative content on import

The assistant and CLI **MUST**:

- respect lifecycle rules
- run full validation before any apply
- enforce drift protection for text updates
- guarantee idempotent tag insertion

---

# **1.8 CLI Commands (Authoritative Behavior)**

### **List suggestions**

```
python -m scripts.narrative_suggestions_cli list --status PENDING
```

### **Show suggestion**

```
python -m scripts.narrative_suggestions_cli show --id 42
```

### **Accept**

```
python -m scripts.narrative_suggestions_cli accept --id 42 --user HUMAN_SG
```

### **Reject**

```
python -m scripts.narrative_suggestions_cli reject --id 42 --user HUMAN_SG
```

### **Apply** (three types)

```
python -m scripts.narrative_suggestions_cli apply --id 42 --what tags
python -m scripts.narrative_suggestions_cli apply --id 42 --what why_it_matters
python -m scripts.narrative_suggestions_cli apply --id 42 --what type
```

### **Validate all**

```
python -m scripts.narrative_suggestions_cli validate
```

### **Load mock**

```
python -m scripts.narrative_suggestions_cli load-mock --path data/mock.json --allow-prod
```

---

# **SECTION 2 — Troubleshooting Guide**

This section helps diagnose and correct issues encountered during Slice 6C‑4.

---

# **2.1 Schema Mismatch Errors**

### Error:

```
sqlite3.OperationalError: no such column: tag_key
```

### Cause:

Local DB uses column `tag` instead of `tag_key`.

### Fix:

Update CLI helper functions to use the actual column (`tag`). (No schema change, no Master Chat approval required.)

---

# **2.2 Drift Errors**

### Error:

```
Narrative changed since suggestion was created. Use --force to override.
```

### Meaning:

`why_it_matters` no longer matches payload.original\_text.

### Fix:

Use:

```
--force
```

when applying.

Or reject & regenerate a new suggestion.

---

# **2.3 Invalid suggestion\_type**

Occurs when payload uses an unsupported enum.

### Fix:

Correct payload → must be one of:

- IMPROVE\_WHY\_IT\_MATTERS
- ADD\_TAGS
- CHECK\_TYPE

---

# **2.4 Invalid narrative\_type**

Payload contains a value not in allowed enum. Fix by aligning to:

- CORE\_THESIS / RISK / UPSIDE / BACKGROUND / OTHER / TRIAL / PLATFORM

---

# **2.5 Malformed JSON Payload**

### Error:

```
INVALID_JSON
```

### Fix:

Ensure JSON is valid and encoded UTF‑8.

---

# **2.6 Orphaned Suggestions**

### Error:

```
INVALID_ORPHANED
```

### Cause:

`narrative_id` points to a deleted narrative.

### Fix:

Reject suggestion.\
Future slices may auto-archive.

---

# **2.7 Status Transition Errors**

### Error:

```
Cannot change status from ACCEPTED to ACCEPTED
```

### Fix:

Only PENDING → ACCEPTED/REJECTED allowed.

---

# **2.8 Mock Loader Production Safety**

### Error:

```
Refusing to load mock data into production DB.
```

### Fix:

Use:

```
--allow-prod
```

---

# **SECTION 3 — Master Chat Summary**

## **3.1 Summary of What Was Built**

Slice 6C‑4 introduces the full **Trust Boundary and AI Assistant Contract** for the Biotech Agent narrative system.

This slice **does not** change scoring, pipeline behavior, or narrative content except when explicitly commanded.\
Its purpose is to define the **rules, schema, validation, and lifecycle** governing all future AI‑generated narrative suggestions.

## **3.2 Achievements**

- Complete narrative\_suggestions CLI
- Strict lifecycle enforcement (PENDING → ACCEPTED → APPLY)
- Zero auto‑apply behavior
- Full payload schema validation
- Type‑specific validation logic
- Drift protection for text applications
- Tag management with idempotent insertion
- Schema‑aligned implementation (tag column adjusted to `tag`)
- Mock loader with production safeguards
- Validator with CSV export
- Human‑controlled approval workflow

## **3.3 Actual End‑to‑End Test Completed**

For `narrative_id=10` (IONS / PH3\_LUPUS / TRIAL):

- Three mock suggestions were inserted
- All validated cleanly
- ADD\_TAGS suggestion was accepted and applied
- WHY\_IT\_MATTERS suggestion was accepted and applied
- Final DB state confirmed updated

This proves the trust boundary is fully operational.

---

# **3.4 How This Fits Architecturally**

- Slice 6C‑3 defined the data model & metadata validator
- Slice 6C‑4 wraps that model in a hardened trust boundary
- Slice 10+ will introduce AI‑powered suggestion generation **inside this boundary**
- All future narrative editing flows through this slice’s rules
- This guarantees correctness, auditability, and human control

---

# **3.5 What’s Next**

Recommended next slices:

- **6C‑5:** Operational wiring between importer → suggestions → reviewer → apply
- **Slice 10:** First AI proposal generator
- **Slice 11+:** Model evaluation, ranking, and batching
- **Slice 12:** Narrative auto‑summaries and synthesis

---

# **3.6 Final Statement**

Slice 6C‑4 is **green**, stable, and fully aligned with the long‑term architecture.\
The narrative system is now safe for AI‑driven upgrades and research flow in later slices.

---

# **END OF DOCUMENT**

