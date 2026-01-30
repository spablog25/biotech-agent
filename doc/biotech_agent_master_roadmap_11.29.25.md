# 🌱 Biotech Agent – Master Roadmap & Architecture (v1.0)

A comprehensive overview of the Biotech Agent project: where we’ve been, where we are, and where we’re going.

This document integrates:

- The **full roadmap** (past, present, future)
- Your personal goals and project philosophy
- Technical architecture summaries
- Visual diagrams for SQLite + data flow
- Long-term sustainability and learning goals

It is meant to serve as the **central reference** that you can review anytime to understand the big picture of your agent.

---

# 🧭 1. Vision for Biotech Agent

> **A biotech-focused Bloomberg Terminal + AI research copilot**, built step-by-step through structured slices.

At maturity, your agent will:

- Track **40+ biotech companies** with trials, catalysts, financials, and narratives.
- Serve as a **personal research journal**, capturing your thoughts, confidence, mistakes, and evolution.
- Provide **real-time dashboards** with catalysts, timelines, scores, sentiment, and trial maps.
- Help discover **10–100x long-term biotech opportunities**.
- Eventually expand into **Russell 3000 cross-sector intelligence**.
- Become a **resume-ready product** showing: Python, data engineering, agent design, LLM integration, and UI generation.
- Let YOU think better, learn faster, and research deeper.

This system is designed to give you:

- Structure (avoids going in circles)
- Momentum (slices produce visible results)
- Personal mastery (you understand every piece)
- Expandability (future-proof architecture)

---

# 🧱 2. Phase Overview (What We’ve Built & What’s Next)

## **Phase 1 — Core Data Backbone (Completed)**

### **Slice 1–2: Company Universe & Financials**

Created: `companies.csv` and `companies_enriched.csv`. Defined early universe, financials, and platform categories.

### **Slice 3: Company Master Table**

Merged company + catalyst data → `companies_master.csv`. Added primary catalyst fields and normalized tickers.

---

## **Phase 2 — Clinical & Narrative Layers (Completed)**

### **Slice 4: Trials System (SQLite)**

Added:

- `trials`
- `trial_status_history` Importer handles upsert + history logging. Viewer script added.

### **Slice 5: Narratives v1**

Structured perception:

- consensus view
- our view
- perception gap
- confidence
- summary
- narrative history (append-only)

This is your first version of a **research journal layer**.

---

## **Phase 3 — Scoring & Orchestration (Completed)**

### **Slice 6: Scoring Engine v1**

Creates `company_scores.csv` with 4 subscores:

- Financial
- Trial
- Catalyst
- Perception

### **Slice 6B: Scoring Calibration v1.1**

Stabilized formulas + added diagnostics. Created `scoring_diagnostics.py`.

### **Slice 7: Orchestration Layer**

Added one-command pipeline:

```
python -m scripts.run_pipeline
```

Produces:

- companies\_master
- company\_scores
- diagnostics

---

## **Phase 4 — Real Data Ingestion (Completed)**

### **Slice 8: Real Data Seeding (8 Pilot Tickers)**

Added true trial, catalyst, and narrative rows for: IONS, MRUS, AXSM, NTLA, BEAM, KURA, IMVT, KYMR.

This is where the agent **came alive**.

---

## **Phase 5 — Narrative System v2 (In Progress)**

### **Slice 6C-1: Narrative Schema + Importer Upgrade**

(You are HERE)

Will introduce:

- richer schema
- raw sentiment text
- narrative types
- tags
- why-it-matters
- links
- date normalization
- importer refactor

### **Slice 6C-2: Narrative Diagnostics**

Later slice will provide:

- coverage maps
- staleness analysis
- narrative quality checks
- perception gap alerts

### **Slice 6C-3: Narrative Intelligence (LLM Prep)**

Adds structure for:

- AI-suggested viewpoints
- semantic tags
- concept recognition
- future thesis generation

---

## **Phase 6 — Scaling to 40-Company Biotech Universe**

### **Slice 9: Universe Expansion**

Add \~40 biotech names. Seed each with:

- real trials
- real catalysts
- one narrative

Run diagnostics + scoring at scale.

---

## **Phase 7 — Intelligence Layer v2**

### **Slice 10: Perception v2 (LLM-Based Narrative Parsing)**

Agent helps:

- validate your narratives
- parse sentiment
- classify narrative types
- detect inconsistencies

This is where your agent becomes a real **biotech research copilot**.

---

## **Phase 8 — Trials & Catalysts v2**

### **Slice 11: Catalyst Expiry, Timing, Impact**

Refine catalyst logic:

- near-term vs far-term
- expiry
- severity
- impact scoring

### **Slice 11B: Trials v2**

Add:

- milestone types (interim, topline)
- safety vs efficacy profiles
- phase-appropriate risk adjustments

---

## **Phase 9 — Dashboard / UI Layer**

### **Slice 12: HTML Dashboards**

Build your first user-facing interface:

- company snapshot
- trial map
- catalyst timeline
- narrative chips
- perception gap indicators
- scoring summary

This creates a **resume-ready portfolio artifact**.

---

## **Phase 10 — Long-Term Expansion**

### **Slice 13+: Cross-Sector Russell 3000 Expansion**

Generalize to:

- tech
- healthcare
- energy
- consumer
- AI companies

Biotech Agent evolves into:

> A general-purpose research copilot across industries.

---

# 🧬 3. Your Personal Goals (Integrated Summary)

## 🌱 **Learning**

You want to:

- Become an expert in biotech + next-gen drug development.
- Understand which companies can 10–100x.
- Learn Python through real, structured projects.
- Build agents that you can eventually build businesses around.

## 🧠 **Research Habit Formation**

You want:

- A structured journal.
- A system that lets you review your past thinking.
- Ability to see when/why you were wrong.
- A place to store your reasoning & confidence.

## ⚙️ **Agent Capabilities**

You want:

- Financials
- Trials
- Catalysts
- Narratives
- Scoring
- Visual dashboards
- Long-term evolution

All slices align to these.

---

# 🧩 4. Technical Architecture Summary

Below is your reusable technical cheat sheet.

## 📂 Directory Structure

```
biotech-agent/
├─ data/                 ← all CSV inputs/outputs
├─ db/                   ← SQLite DB
├─ scripts/              ← pipeline, importers, scoring
├─ utils/                ← engine internals, helpers
└─ config/               ← scoring config
```

## 🧠 SQLite Architecture

### Current (before 6C-1)

```
trials
trial_status_history
narratives
narrative_history
```

### After Slice 6C-1 (target)

```
narratives (expanded)
narrative_history (expanded)
+ narrative_type / tags / raw sentiment / why-it-matters
+ confidence_reason / source_links
```

## 🗺 Data Flow Diagram

```
[CSV Input]
   ↓
Importer Scripts → SQLite (memory)
   ↓                      ↓
Companies Master      Trials + Narratives
   ↓
Scoring Engine
   ↓
company_scores.csv → diagnostics → dashboards (future)
```

## 🔑 Join Keys

- ticker
- trial\_id
- catalyst\_id

---

# 🎨 5. Visual Diagram: Full System Flow

```
  data/companies.csv
          ↓
  companies_enriched.csv
          ↓
  build_company_master
          ↓
  companies_master.csv
          ↓         ↘
  scoring ←——— SQLite(trials/narratives)
          ↘
      company_scores.csv
```

---

# 🚀 6. Long-Term Sustainability Plan

To make this project sustainable for years, we:

## **1. Build modular slices**

Each slice completes a clear function so development never feels circular.

## **2. Maintain backward compatibility**

Avoid breaking scoring or pipeline when adding new data.

## **3. Keep SQLite as the memory layer**

Trials, narratives, tags, and history all live in SQLite.

## **4. Use CSV as your entry point**

Easy editing, clear UX.

## **5. Build structured journals**

So you can review your past thinking and improve.

## **6. Expand universe slowly**

First 8 → then 40 → then full sectors.

## **7. Move toward UI dashboards**

Everything you build will feed into future HTML/interactive experiences.

---

# 🎓 7. Learning Goals (You Asked for This Explicitly)

As you progress, you will naturally learn:

### **Python (project-level)**

- Modules
- Import paths
- SQL integration
- Pipelines
- YAML config
- Error handling

### **Data Engineering**

- ETL (extract-transform-load)
- Schema evolution
- Versioning
- Diagnostics
- Normalization logic

### **Biotech Fundamentals**

- Trial phases & risk
- Platform differences (RNAi, gene editing, ADCs…)
- Regulatory events
- Catalyst types
- Sentiment drivers

### **Agent Design + LLM Prep**

- Structured vs unstructured data
- History tracking
- AI reasoning layers
- Semantic tagging
- Future embedding/LLM workflows

This will differentiate your resume.

---

# 🧠 8. Closing Note: Why This Project Will Succeed

Biotech Agent isn’t a toy. It’s a **scalable, modular, professional-grade research system** that:

- evolves slice-by-slice
- teaches you biotech and Python
- builds your portfolio
- and becomes a foundation for your future entrepreneurial work.

This roadmap will guide development for the next few months and keep everything on track.

Ready for Slice 6C-1.

