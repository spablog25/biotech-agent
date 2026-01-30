# Biotech Agent – Slice 6 Wrap-Up Documentation
### Scoring Engine (v1) — Final Implementation Notes
**Project Root:** `C:\dev\biotech-agent`  
**Slice Status:** ✅ Completed

---

## 1. Purpose of Slice 6
Slice 6 delivers the first working scoring engine for Biotech Agent. This version focuses on architecture and correctness — not tuning.

The engine produces a ranked list of biotech companies, scored across four pillars:

1. Financial health
2. Trial maturity
3. Catalyst profile
4. Perception gap (narratives)

The result is exported as:

```
data/company_scores.csv
```

Future refinement happens in **Slice 6B**.

---

## 2. Deliverables Completed in This Slice

### 2.1 `scoring_config.yaml`
**Location:** `config/scoring_config.yaml`

Purpose:
- Holds all scoring weights.
- Defines normalization ranges.
- Configurable phase mappings and penalties.
- Catalyst timing rule.
- Perception gap normalization and aggregation method.

Structure includes:

```yaml
scoring:
  scale: "0-100"
  weights:
    financial: 0.30
    trial: 0.30
    catalyst: 0.20
    perception: 0.20
  financial:
  trial:
  catalyst:
  perception:
```

Fully editable without code changes.

---

### 2.2 `utils/scoring_engine.py`
**Location:** `utils/scoring_engine.py`

Capabilities:
- Loads config
- Loads companies_master.csv
- Joins SQLite tables: `trials`, `narratives`
- Computes four subscores as raw 0–1 floats
- Combines using weighted composite
- Outputs 0–100 scaled results
- Returns clean DataFrame for export

Key scoring components implemented:

#### Financial Score
- `market_cap` normalized (using max from dataset)
- `price / fifty_two_week_high` ratio
- Average → [0–1]

#### Trial Score
- Best phase score per ticker
- Penalties for worst trial status
- Clipped [0–1]

#### Catalyst Score
- Based on companies_master only
- Has primary catalyst → 1.0, no primary → 0.3
- If expected date within 365 days → +0.1
- Clipped [0–1]

#### Perception Score
Uses narratives table:

```
normalized(perception_gap) * (confidence_in_gap / 5)
```

Aggregated by mean per ticker. Missing = 0.

---

### 2.3 `scripts/run_scoring.py`
**Location:** `scripts/run_scoring.py`

Provides command-line execution:

```powershell
python -m scripts.run_scoring
```

Outputs:
- `data/company_scores.csv`
- Console display of top-ranked companies

---

### 2.4 Output File Created
**Location:** `data/company_scores.csv`

Columns:

```
ticker
name
platform
category
total_score
financial_score
trial_score
catalyst_score
perception_score
notes
```

---

## 3. Runtime Behavior (Verified)

After implementing **Option C (config-defined defaults)**, missing-data behavior is now controlled by `scoring.defaults` in `scoring_config.yaml`.

### ✔ Trial Score Behavior
- If a ticker has **no trial rows**, it now receives:
  - `defaults.trial = 0.30` → **30.0 after scaling**

### ✔ Perception Score Behavior
- If **narratives table is empty** (as in current Slice 6 data):
  - All tickers receive `defaults.perception = 0.50` → **50.0 after scaling**

### ✔ Catalyst Score Behavior
- If no primary catalyst is defined:
  - Uses `catalyst.no_primary = 0.3` → **30.0 after scaling**

### ✔ Financial Score Behavior
- Only financial_score varies per dataset values.

### Final Output Pattern (Expected)
- financial_score → varies
- trial_score → 30.0 (default)
- catalyst_score → 30.0 (no_primary)
- perception_score → 50.0 (default)
- total_score → correct weighted combination of the above

Everything is functioning exactly as intended for Slice 6.

---

## 4. Validation & Troubleshooting

### Check trials:
```powershell
python - << "EOF"
import sqlite3, pandas as pd
con = sqlite3.connect("db/biotech_agent.db")
trials = pd.read_sql("SELECT * FROM trials", con)
con.close()
print(trials["ticker"].unique())
EOF
```

### Check narratives:
```powershell
python - << "EOF"
import sqlite3, pandas as pd
con = sqlite3.connect("db/biotech_agent.db")
narr = pd.read_sql("SELECT * FROM narratives", con)
con.close()
print(narr.head())
EOF
```

---

## 5. What Comes Next (Slice 6B)
- Weight tuning
- Advanced financial signals
- Probabilistic catalyst timing
- Multi-trial maturity curves
- Improved perception gap analysis
- Backtesting hooks
- Dashboard outputs

(Not done now.)

---

## 6. Final Notes
Slice 6 provides:
- Stable scoring API
- Config-driven scoring
- Deterministic outputs
- Full integration with Slice 3–5 layers
- Clean upgrade path to Slice 6B

Everything compiles, runs, and exports correctly.

