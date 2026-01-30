# Biotech Agent – Slice 8 Documentation

## 1. Slice 8 Purpose and Scope

**Slice 8 Name:** Real Data Seeding (5–10 Ticker Pilot)

**Goal:** Bring the scoring engine to life by populating real biotech data for a small set of high-signal companies, and verify that trials, catalysts, and narratives all flow correctly through the existing pipeline without changing any code or schemas.

**Critical constraint:** Slice 8 is **data-only**.

- No schema changes
- No scoring logic changes
- No changes to importer scripts
- All work is done via CSV edits and running existing scripts

---

## 2. Pilot Universe (Tickers)

Slice 8 used the following 8 tickers as a real-data pilot:

- IONS
- MRUS
- AXSM
- NTLA
- BEAM
- KURA
- IMVT
- KYMR

These were chosen because they:

- Have active pipelines
- Are meaningful names for the user’s investing universe
- Provide a good mix of perceptions (street skepticism vs. our constructive view)

Other tickers exist in the system, but only these 8 were explicitly seeded with Slice 8 trials + catalysts + narratives.

---

## 3. Files Touched in Slice 8

### 3.1 Input CSVs

**1) **``

- Purpose: Store trial-level information per ticker.
- Columns (core for Slice 8):
  - `trial_id` (e.g., NCT number)
  - `ticker`
  - `phase`
  - `status`
  - `last_update`
  - `condition`
  - `intervention`
- Slice 8 action:
  - Added / confirmed high-quality trial rows for the 8 pilot tickers.
  - Ensured the file already aligned with the existing `import_trials` expectations.

**2) **``

- Purpose: Store discrete upcoming/ongoing catalysts per ticker.
- Columns (for Slice 8):
  - `ticker`
  - `catalyst_id`
  - `trial_id`
  - `catalyst_type`
  - `phase`
  - `description`
  - `expected_date`
  - `confidence`
  - `source`
  - `status`
  - `notes`
  - `last_reviewed`
- Slice 8 action:
  - Populated realistic catalyst rows for the 8 pilot tickers.
  - Made sure the header matched the existing schema (no extra or missing columns).

**3) **``

- Purpose: Store perception-related information per ticker (and optional catalyst\_id), including both street view and our view.
- Canonical header:
  ```
  ticker,catalyst_id,as_of,consensus_view,our_view,perception_gap,confidence_in_gap,narrative_summary,source_notes
  ```
- Slice 8 action:
  - Created 8 narrative rows (one per pilot ticker) with:
    - Structured categorical fields (`consensus_view`, `our_view`, `perception_gap`, `confidence_in_gap`)
    - A rich narrative text in `narrative_summary`
    - A tag `Slice8_manual` in `source_notes` so we can always identify these rows.

---

## 4. Scripts Used (No Code Changes)

Slice 8 used only existing scripts. There were **no modifications** to Python code.

### 4.1 Trials Import

```bash
python -m scripts.import_trials
```

- Reads `data/trials.csv`.
- Creates/updates the `trials` and `trial_status_history` tables in `data/sqlite/biotech_agent.db`.
- Slice 8 outcome:
  - Command ran cleanly.
  - Confirmed that the DB structure was intact and compatible with the CSV.

### 4.2 Company Master Build (Catalysts Integrated)

```bash
python -m scripts.build_company_master
```

- Reads company, trial, and catalyst sources.
- Produces/updates `data/companies_master.csv`.
- Slice 8 outcome:
  - Successfully integrated Slice 8 catalysts into the master view.
  - No schema or config changes required.

### 4.3 Narratives Import

```bash
python -m scripts.import_narratives
```

- Reads `data/narratives.csv`.
- Populates/updates two tables in SQLite:
  - `narratives`
  - `narrative_history`
- Has strict validation rules for:
  - `consensus_view`
  - `our_view`
  - `confidence_in_gap`
- Slice 8 outcome:
  - We iteratively aligned our CSV to the importer’s expectations (details in Section 5).
  - Final run produced:
    - `Processed rows: 8`
    - `New narratives: 8`
    - `Updated narratives: 0`
    - `History rows added: 8`

### 4.4 Full Pipeline Orchestration

```bash
python -m scripts.run_pipeline
```

- Orchestrates the full pipeline:
  - `fetch_financials`
  - `build_company_master`
  - `import_trials`
  - `import_narratives`
  - `run_scoring`
  - `scoring_diagnostics`
- Slice 8 outcome:
  - All steps completed with `Status: OK`.
  - `scoring_diagnostics` showed non-trivial variation in scores once Slice 8 data was seeded.

---

## 5. Narrative Normalization Rules (Key Slice 8 Learnings)

Narratives were the most constrained part of Slice 8. This is where we discovered (and documented) the actual expectations of the system.

### 5.1 Enum Rules for `consensus_view` and `our_view`

The importer uses a shared enum for both `consensus_view` and `our_view`. The **only allowed values** (case-insensitive) are:

- `VERY_NEGATIVE`
- `NEGATIVE`
- `MIXED`
- `POSITIVE`
- `EUPHORIC`

Any other text (e.g., `NEUTRAL`, `CAUTIOUS`, `BULLISH`) will cause the import to fail.

**Design meaning:**

- `consensus_view` encodes how the street sees the ticker.
- `our_view` encodes how we see it.
- Both must be in a compact, comparable set to feed the perception scoring.

**Slice 8 change (data-only):**

- We adjusted all narrative rows so that:
  - `consensus_view` ∈ {VERY\_NEGATIVE, NEGATIVE, MIXED, POSITIVE, EUPHORIC}
  - `our_view` ∈ {VERY\_NEGATIVE, NEGATIVE, MIXED, POSITIVE, EUPHORIC}
- For the 8 pilot tickers, we used:
  - `consensus_view` mostly `MIXED` or `NEGATIVE`, reflecting street skepticism.
  - `our_view` mostly `POSITIVE` (or `MIXED` where we are more balanced), reflecting our constructive stance.

**Plain English:**

- These flags are not prose; they are **scoring switches**.
- The prose lives in `narrative_summary`.

### 5.2 `perception_gap` Direction

`perception_gap` is a categorical that encodes **direction** of the gap between consensus and our view.

- For Slice 8 pilot rows, we used:
  - `perception_gap = positive_gap`
- This means:
  - We think the stock is **better** than the street gives it credit for.
- This was consistent across the 8 pilot names (all were cases where we see upside vs consensus).

In future slices, we can introduce:

- `negative_gap` for overhyped names where we are more cautious than the street.
- `neutral_gap` for names where we roughly agree with consensus.

### 5.3 `confidence_in_gap` Scale (Critical Clarification)

`confidence_in_gap` is an **integer field**, not text.

- Intended design (from Slice 5):
  - Scale: **1–5 inclusive**
  - Meaning:
    - `1` = very low confidence
    - `3` = medium/default confidence
    - `5` = very high confidence
- Scoring config uses this range as part of the perception score.

**Master-approved mapping for Slice 8:**

- `low` → `1`
- `medium` → `3`
- `high` → `5`

**Slice 8 actions:**

- Replaced any textual confidence labels (`low`, `medium`, `high`) in `confidence_in_gap` with integers.
- For the 8 pilot rows:
  - Assigned `1`, `3`, or `5` based on our conviction level.
  - Ensured no blanks remained; if uncertain, we used `3`.

---

## 6. What the Scores Mean (Plain English)

Once Slice 8 data was seeded and the pipeline ran, `data/company_scores.csv` showed scores like (excerpt):

```text
ticker  financial_score  trial_score  catalyst_score  perception_score  total_score
IONS    72.39            80           100             62.5              77.84
AXSM    69.12            80           100             62.5              76.69
MRUS    69.28            60           100             62.5              71.75
KURA    57.88            80           100             62.5              72.76
IMVT    57.47            80           100             62.5              72.61
KYMR    66.60            40           100             62.5              65.81
NTLA    25.12            55           100             62.5              55.04
BEAM    49.85            40           100             62.5              59.95
```

### 6.1 Financial Score

- Reflects the financial health/quality of the company.
- Higher = stronger financials (cash, runway, etc.).
- Example:
  - IONS has a strong financial\_score (\~72).
  - NTLA is much lower (\~25), reflecting greater financial risk.

### 6.2 Trial Score

- Measures the strength and depth of the clinical pipeline (from `trials.csv`).
- Higher = more robust/advanced pipeline.
- Variation across the 8 names (40 to 80) shows that trial data is being meaningfully incorporated.

### 6.3 Catalyst Score

- For this slice, catalyst\_score was effectively 100 for the pilot names, as they had meaningful catalysts populated.
- Future slices can add more nuance (penalties for stale catalysts, etc.).

### 6.4 Perception Score

- Encodes the **disagreement** between consensus and our view, scaled by `confidence_in_gap`.
- Baseline (no special narratives) appeared near 50.
- Slice 8 names with `positive_gap` and high confidence reached \~62.5.
- This is the system saying:
  > "We see a meaningful upside perception gap here."

### 6.5 Total Score

- Weighted combination of financial, trial, catalyst, and perception scores.
- Higher total\_score = better combined profile.
- In the pilot, IONS and AXSM surfaced near the top, matching intuitive expectation.

---

## 7. Summary of Changes Made to the Wider Model (Data Only)

Slice 8 **did not**:

- Change any code.
- Change any schemas.
- Change any scoring weights.

Slice 8 **did**:

- Populate real trial data for 8 key tickers in `trials.csv`.
- Populate real catalyst data for those tickers in `catalysts.csv`.
- Populate narrative data for those tickers in `narratives.csv`, aligned with strict enum and numeric rules.
- Confirm that the existing scoring engine responds with sensible variation when given real inputs.

In terms of long-term goals:

- This slice proves that the Biotech Agent can ingest **real-world biotech information** and produce a ranked view of companies.
- It transforms the system from "theoretical" to "practically usable" on a small set of meaningful names.

---

## 8. How to Re-Run Slice 8 Behavior

If you want to re-run the Slice 8 workflow from scratch (after editing CSVs):

1. **Update CSVs as needed**

   - `data/trials.csv`
   - `data/catalysts.csv`
   - `data/narratives.csv`

2. **Run trials import**

   ```bash
   python -m scripts.import_trials
   ```

3. **Rebuild company master**

   ```bash
   python -m scripts.build_company_master
   ```

4. **Import narratives**

   ```bash
   python -m scripts.import_narratives
   ```

5. **Run full pipeline**

   ```bash
   python -m scripts.run_pipeline
   ```

6. **Inspect results**

   - `data/companies_master.csv`
   - `data/company_scores.csv`

---

## 9. Questions and Prompts for Future Chats

When coming back to this later (or moving to the next slices), useful questions/prompts include:

### 9.1 Narrative System Refinement

- "Review how `consensus_view` and `our_view` should evolve beyond the 5-enum set."
- "Propose a richer sentiment taxonomy and alias mapping for NEUTRAL/CAUTIOUS/BULLISH, etc."
- "Design Slice 6C to refactor narrative handling, including free-text sentiment fields."

### 9.2 Data Expansion

- "Help me expand the pilot from 8 to 20+ tickers following the Slice 8 patterns."
- "Suggest which next 10 tickers to onboard and how to prioritize them."

### 9.3 Scoring Interpretation and Tuning

- "Explain, for ticker X, how financial, trial, catalyst, and perception scores combined to the total\_score."
- "Propose a v2 weighting scheme once trial and narrative data are richer."

### 9.4 Diagnostics and UX

- "Design a diagnostics view that summarizes narratives, trials, and catalysts for each ticker."
- "Propose a simple HTML/CSV dashboard for analysts to review the 8 pilot names."

---

## 10. Suggested Next-Step Enhancements (for Master Chat)

Based on Slice 8 experience and the user’s style and goals, here are specific enhancements that fit the long-term trajectory of Biotech Agent.

### 10.1 Slice 6C – Narrative Enum & Import Refinement

**Why:**

- Real biotech sentiment is richer than 5 buckets.
- We repeatedly ran into friction with values like `NEUTRAL`, `CAUTIOUS`, `BULLISH`.

**What it should do:**

- Expand the enum to a richer set (e.g., VERY\_BEARISH, BEARISH, CAUTIOUS, NEUTRAL, CONSTRUCTIVE, BULLISH, VERY\_BULLISH).
- Add alias mapping so free-form labels map into canonical buckets.
- Introduce a dedicated `sentiment_raw_text` field for free-text consensus descriptions.
- Keep scoring stable by mapping new categories into existing perception logic.

**Why the user will like it:**

- Aligns better with how they naturally think and talk about names.
- Reduces friction when manually seeding narratives in future slices.

### 10.2 Narrative Diagnostics Slice

**Why:**

- As narratives grow, the user will want a quick way to see where they have coverage and gaps.

**What it should do:**

- Add a diagnostics report that shows:
  - Number of narratives per ticker
  - Sentiment distribution (consensus\_view vs our\_view)
  - Average confidence\_in\_gap
  - Highlight tickers with missing or stale narratives

**Why the user will like it:**

- They are highly detail-oriented and want top-down visibility on where the model has strong vs weak perception inputs.

### 10.3 Data Expansion Slice (Pilot → Portfolio)

**Why:**

- The user is more interested in practical portfolio-level insight than perfect scoring purity.

**What it should do:**

- Systematically expand from 8 tickers to a larger universe (e.g., 20–40 tickers).
- Use the Slice 8 patterns as a template for trials, catalysts, and narratives.

**Why the user will like it:**

- Moves the system closer to a real research tool across their actual investable universe.

### 10.4 Perception v2 (LLM-Assisted Narrative Scoring)

**Why:**

- Eventually, the system should be able to read narrative\_summary text and propose or refine `consensus_view`, `our_view`, and `confidence_in_gap`.

**What it should do:**

- Use an LLM to:
  - Infer sentiment direction and strength from `narrative_summary`.
  - Suggest enum values and confidence scores.
  - Flag inconsistencies between text and categoricals.

**Why the user will like it:**

- They want the model to be a true “biotech research engine” that assists, not just stores fixed tags.

---

## 11. Closing Summary

Slice 8 successfully:

- Seeded real trials, catalysts, and narratives for 8 key biotech names.
- Respected all existing schema and scoring constraints.
- Aligned narrative fields (`consensus_view`, `our_view`, `perception_gap`, `confidence_in_gap`) with the current design.
- Demonstrated that the scoring engine produces sensible, varied scores when fed real domain data.

From here, the model is ready for:

- Narrative system refinement (Slice 6C),
- Data expansion to more tickers,
- And UX/diagnostics improvements.

This slice marks the transition from a theoretical scaffold to a living, breathing biotech research engine, even if scoring will continue to be fine-tuned over time.

