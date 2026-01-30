# Biotech Agent – Slice 4 Wrap-Up Documentation

## 🎯 Goal of Slice 4

Add a trial-level data layer to Biotech Agent so we can track clinical programs, store them in SQLite, and prepare clean linkage between **catalysts → trials** in future slices.

This slice focused strictly on **schema + pipeline**, not automation or scraping.

---

# ✅ Final Deliverables

## 1. `data/trials.csv`

Created with the following exact header:

```csv
trial_id,ticker,phase,title,condition,intervention,status,last_update,source,notes
```

- Initially empty beyond the header.
- User can add rows manually at any time.

---

## 2. SQLite Tables Created / Managed

Database: `db/biotech_agent.db`

### ``** table**

Schema:

```
trial_id TEXT PRIMARY KEY,
ticker TEXT NOT NULL,
phase TEXT,
title TEXT,
condition TEXT,
intervention TEXT,
status TEXT,
last_update TEXT,
source TEXT,
notes TEXT
```

### Notes

- `trial_id` and `ticker` are NOT NULL for data integrity.
- This table stores the **current state** of each trial.

---

### ``** table**

Tracks changes to trial `status` or `last_update` over time.

Schema:

```
id INTEGER PRIMARY KEY AUTOINCREMENT,
trial_id TEXT NOT NULL,
status TEXT,
last_update TEXT,
recorded_at TEXT
```

- `recorded_at` timestamp is generated in Python for cross-platform consistency.
- A history row is written **only if status or last\_update changed**.

---

## 3. `scripts/import_trials.py`

A self-contained importer which:

### ✔ Reads `data/trials.csv`

### ✔ Creates tables automatically if they don’t exist

### ✔ Normalizes tickers (uppercase, strip)

### ✔ Upserts each trial row

### ✔ Updates **only changed fields** (protects manual notes)

### ✔ Logs history only if `status` or `last_update` changed

### ✔ Provides clean run summary

Usage:

```
python -m scripts.import_trials
```

---

## 4. `scripts/view_trials.py`

A lightweight viewer to inspect trials and recent history.

Usage:

### View all trials for a ticker:

```
python -m scripts.view_trials --ticker VRTX
```

### View one trial:

```
python -m scripts.view_trials --trial-id NCT01234567
```

Outputs:

- trial\_id, ticker, phase, title, status, last\_update
- Last 5 history entries for each trial

---

# 🔄 Data Flow Summary (Slice 4)

```
data/trials.csv
       ↓ (import_trials)
db/biotech_agent.db
   • trials
   • trial_status_history
       ↑ (view_trials)
```

This flow allows you to:

- Manually edit/add trials
- Import them cleanly
- Track changes over time
- Inspect them via CLI
- Link catalysts → trials in a future slice

---

# 🧪 Testing Checklist

1. Add 1–3 sample rows to `data/trials.csv`.
2. Run:
   ```bash
   python -m scripts.import_trials
   ```
3. Confirm:
   - New trials created
   - History logged
4. Run viewer:
   ```bash
   python -m scripts.view_trials --ticker ABCD
   ```
5. Confirm output matches DB contents.

Everything is now ready for Slice 5.

---

# 🛠 Troubleshooting

### **Importer says header mismatch**

Ensure the header is *exactly*:

```
trial_id,ticker,phase,title,condition,intervention,status,last_update,source,notes
```

### **Rows skipped**

Trial rows must have **both** trial\_id and ticker.

### **History not logging**

History only logs if status or last\_update changed.

### **Viewer returns no rows**

- Confirm your ticker is uppercase.
- Check import summary to ensure row was inserted.

### **Database locked error**

Close any open DB viewers (e.g., DB Browser for SQLite) before importing.

---

# 📦 Slice 4 Status: COMPLETE

All requirements delivered:

- Trials CSV schema
- Trials + trial\_history tables
- Full importer with selective-updates & Python timestamps
- Viewer for inspection
- Data flow fully established

Next slices will extend functionality but will not modify this core.

End of Slice 4.

