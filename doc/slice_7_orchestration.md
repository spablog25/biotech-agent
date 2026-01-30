# Biotech Agent — Slice 7: Orchestration Layer (`run_pipeline.py`)

## 1. Purpose of Slice 7

Slice 7 introduces a **single orchestration entry point** for the Biotech Agent:

```bash
python -m scripts.run_pipeline
```

This command runs the full data flow in the correct order and refreshes:

- `data/companies_master.csv`
- `data/company_scores.csv`

Slice 7 **does not** change schemas, add data sources, or alter scoring logic.  
It only **stitches together** the existing components from Slices 1–6B into a coherent, repeatable pipeline.

---

## 2. Project Layout (Relevant Files)

From project root:

```text
C:\dev\biotech-agent
```

Key directories and files used by the pipeline:

```text
biotech-agent/
  config/
    scoring_config.yaml        # v1.1 (Slice 6B)

  data/
    companies_enriched.csv     # input to build_company_master (via fetch_financials)
    companies_master.csv       # built by build_company_master
    trials.csv                 # imported into SQLite
    narratives.csv             # imported into SQLite
    company_scores.csv         # output of run_scoring

  db/
    biotech_agent.db           # SQLite DB (trials, narratives, histories)

  scripts/
    __init__.py                # enables `python -m scripts.<name>`
    fetch_financials.py
    build_company_master.py
    import_trials.py
    import_narratives.py
    run_scoring.py
    scoring_diagnostics.py
    run_pipeline.py            # Slice 7 orchestration script
```

---

## 3. What `run_pipeline.py` Does

### 3.1 Default Step Order

When you run:

```bash
python -m scripts.run_pipeline
```

the pipeline performs these steps in order:

1. **Fetch financials**  
   - Runs: `python -m scripts.fetch_financials`  
   - Purpose: Enrich company data (e.g., update `companies_enriched.csv`).

2. **Build company master**  
   - Runs: `python -m scripts.build_company_master`  
   - Purpose: Generate `data/companies_master.csv` from underlying inputs.

3. **Import trials**  
   - Runs: `python -m scripts.import_trials`  
   - Only if `data/trials.csv` exists (otherwise: warn + skip).

4. **Import narratives**  
   - Runs: `python -m scripts.import_narratives`  
   - Only if `data/narratives.csv` exists (otherwise: warn + skip).

5. **Run scoring**  
   - Runs: `python -m scripts.run_scoring`  
   - Requires:
     - `data/companies_master.csv`
     - `config/scoring_config.yaml`  
   - On success, expects `data/company_scores.csv` to be created/updated.

6. **Scoring diagnostics (optional)**  
   - Runs: `python -m scripts.scoring_diagnostics`  
   - Only if `data/company_scores.csv` exists (otherwise: warn + skip).

At the end, the script prints a **pipeline summary** table showing:

- Step name
- Status (`OK`, `SKIPPED`, or `FAILED`)
- Notes (e.g., which script ran or why it was skipped)

Example:

```text
==== Biotech Agent – Slice 7 Pipeline Summary ====

Step                  Status  Notes
--------------------------------------------------
Fetch financials      OK      scripts.fetch_financials
Build company master  OK      scripts.build_company_master
Import trials         OK      scripts.import_trials
Import narratives     OK      scripts.import_narratives
Run scoring           OK      scripts.run_scoring
Scoring diagnostics   OK      scripts.scoring_diagnostics

Outputs (if run_scoring succeeded):
  - data\companies_master.csv
  - data\company_scores.csv
===================================================
```

---

### 3.2 CLI Flags

`run_pipeline.py` exposes several optional flags:

```bash
python -m scripts.run_pipeline [flags...]
```

Available flags:

- `--skip-financials`  
  Skip `fetch_financials.py`.

- `--skip-trials-import`  
  Skip `import_trials.py` even if `trials.csv` exists.

- `--skip-narratives-import`  
  Skip `import_narratives.py` even if `narratives.csv` exists.

- `--skip-diagnostics`  
  Skip `scoring_diagnostics.py`.

- `--continue-on-error`  
  Default behavior: **stop** at the first failed step.  
  With this flag, the pipeline **logs the failure but continues** to the next step.

- `--dry-run`  
  Show which steps **would** run, but don’t actually execute any scripts.

- `--verbose`  
  Turn on debug-level logging (shows full commands, more detail).

#### Common usage patterns

Full run (standard):

```bash
python -m scripts.run_pipeline
```

Skip diagnostics:

```bash
python -m scripts.run_pipeline --skip-diagnostics
```

Quick scoring rerun (e.g., after a small config change, no fresh imports):

```bash
python -m scripts.run_pipeline \
  --skip-financials \
  --skip-trials-import \
  --skip-narratives-import \
  --skip-diagnostics
```

Dry run preview:

```bash
python -m scripts.run_pipeline --dry-run
```

---

## 4. Guardrails and Checks

Slice 7 intentionally keeps validation simple:

### 4.1 Input Existence Checks

- `import_trials` step:
  - If `data/trials.csv` is missing:
    - Step is marked **SKIPPED**, a warning is logged, pipeline continues.

- `import_narratives` step:
  - If `data/narratives.csv` is missing:
    - Step is marked **SKIPPED**, a warning is logged, pipeline continues.

- `run_scoring` step:
  - Requires:
    - `data/companies_master.csv`
    - `config/scoring_config.yaml`
  - If either is missing:
    - Step is **FAILED**, and (by default) pipeline stops unless `--continue-on-error` is set.

- `scoring_diagnostics` step:
  - Requires `data/company_scores.csv`.
  - If missing:
    - Step is **SKIPPED** with a warning.

### 4.2 Post-condition Check

After `run_scoring` succeeds, the pipeline verifies that:

- `data/company_scores.csv` **exists**

If it does not, the step is marked **FAILED**, and a warning is recorded.

### 4.3 Error Handling Strategy

- By default, any step that returns a **FAILED** status stops the pipeline.
- If `--continue-on-error` is set:
  - The failure is logged and shown in the summary.
  - The pipeline proceeds to the next step.

---

## 5. Expected Outputs After a Successful Run

After a clean, default run, you should expect:

- **Updated master company file**  
  - `data/companies_master.csv`

- **Updated scoring output**  
  - `data/company_scores.csv` (using `config/scoring_config.yaml` v1.1)

Other side effects are handled by the underlying scripts:

- `fetch_financials.py` updates financial data / enrichments.
- `import_trials.py` and `import_narratives.py` update the SQLite DB (`db/biotech_agent.db`).
- `scoring_diagnostics.py` may produce logs / reports (implementation-dependent from Slice 6).

---

## 6. Troubleshooting Guide

### 6.1 `run_pipeline` Fails Immediately

**Symptom:**
- Error about imports or modules like `No module named scripts.run_pipeline`.

**Check:**
- Ensure `scripts/__init__.py` exists.
- Run from **project root**:

  ```bash
  cd C:\dev\biotech-agent
  python -m scripts.run_pipeline
  ```

---

### 6.2 Step Marked as `FAILED: missing required inputs`

Example for scoring:

```text
Run scoring           FAILED  missing required inputs: data/companies_master.csv
```

**Likely causes:**

- `build_company_master.py` failed or didn’t run.
- Data directory path is incorrect or missing.

**Fix:**

1. Re-run with verbose logging:

   ```bash
   python -m scripts.run_pipeline --verbose
   ```

2. Confirm that `data/companies_master.csv` exists after `build_company_master` step:
   - If not, run:

     ```bash
     python -m scripts.build_company_master
     ```

     and inspect errors.

---

### 6.3 Trials or Narratives Always Show as `SKIPPED`

Example:

```text
Import trials         SKIPPED  data/trials.csv not found
```

**Cause:**

- `data/trials.csv` or `data/narratives.csv` is not present (or is misnamed).

**Fix:**

- Confirm file location and name:
  - `data/trials.csv`
  - `data/narratives.csv`
- Once present, re-run:

  ```bash
  python -m scripts.run_pipeline
  ```

---

### 6.4 Scoring Diagnostics Skipped

Example:

```text
Scoring diagnostics   SKIPPED  data/company_scores.csv not found
```

**Causes:**

- `run_scoring` didn’t complete successfully.
- You ran with `--skip-diagnostics`.

**Fix:**

- Ensure scoring step shows `OK` and `company_scores.csv` exists.
- If you want diagnostics, do **not** pass `--skip-diagnostics`.

---

### 6.5 Continuing Despite Failures

If you want to see how far the pipeline gets even when something fails:

```bash
python -m scripts.run_pipeline --continue-on-error
```

The summary will clearly show **FAILED** steps but won’t stop on the first one.

---

## 7. Scope Boundaries (Slice 7)

Within this slice, we **did not**:

- Change any CSV schemas.
- Modify SQLite schemas or create new tables.
- Introduce new data sources, APIs, or scraping logic.
- Alter scoring formulas or configuration behavior.
- Add any UI/dashboard layers.

Slice 7 is strictly an **orchestration layer** over Slices 1–6B.

---

## 8. How to Use This Going Forward

Day-to-day workflow:

1. Update underlying CSVs as needed:
   - `data/companies_enriched.csv` and friends.
   - `data/trials.csv`
   - `data/narratives.csv`

2. Run:

   ```bash
   python -m scripts.run_pipeline
   ```

3. Review the final summary:
   - Confirm all critical steps are `OK`.
   - Check for warnings about skipped imports or missing files.

4. Consume:
   - `data/company_scores.csv` in downstream tools / analysis.

