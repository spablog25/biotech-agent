# Biotech Agent — PM Master Transition Document

> **Purpose of this document**
>
>This document is the authoritative transition brief for a **new PM Master Chat**. It consolidates recent discussions, decisions, scope locks, user intent, and next steps across:
>
>- Slice 6C (Narratives)
>- Slice X (SQL Training & Workflow)
>- Slice 9A / 9B1 (Universe & Trial Coverage)
>- Upcoming Slice 9B2 (Trial Ingestion & Backfill)
>
>The goal is to ensure **zero context loss**, prevent drift, and enable the next PM chat to ask the *right* clarifying questions before execution.

---

## 1. What the Biotech Agent *Is* (User Intent — Canonical)

### 1.1 One‑sentence definition

**Biotech Agent is a personal, auditable research operating system for understanding the global biotech landscape through structured trial data, narratives, and scoring — with human judgment always in control.**

### 1.2 YC‑style pitch (short)

> *“We’re building a Bloomberg‑style research agent for biotech.
>
>Instead of spreadsheets and PDFs, it gives you a living map of every biotech company: what drugs they’re developing, what trials they’re running, what matters next, and why.
>
>It doesn’t trade for you, it doesn’t guess — it structures reality so you can think better.
>
>Everything is auditable, human‑approved, and designed to scale from 40 companies to the entire public biotech universe.”*

### 1.3 How the user intends to use it

- Daily / weekly **15‑minute reviews** with coffee
- Command‑line driven for now, UI later
- Wants to trust the system *without* GPT assistance long‑term
- Wants to understand biotech **through structure**, not dashboards alone
- Accepts delayed gratification in exchange for correctness and durability

### 1.4 Long‑term extensibility (important but not driving near‑term slices)

- Could expand beyond biotech to other R&D‑heavy industries
- Could eventually power newsletters, reports, or an interactive app
- **Not** optimizing for virality or distribution yet

---

## 2. Architectural North Star (Locked)

### 2.1 Core principles

1. **Read‑only diagnostics before write actions**
2. **Human approval required for all narrative changes**
3. **CSV + SQLite as canonical stores** (simple, portable, auditable)
4. **Python = execution engine**
5. **SQL = inspection & validation**
6. **No magic automation** — every step must be explainable

### 2.2 What the system is *not*

- Not a trading bot
- Not an LLM‑first product
- Not a dashboard‑only toy
- Not dependent on proprietary data sources

---

## 3. Where the Project Stands Right Now

### 3.1 Slice 6C — Narratives (COMPLETE)

**Outcome:**

- Narrative schema v2 locked
- Narrative suggestions system implemented
- Trust boundary enforced:
  - AI can *suggest*, never apply
  - Human reviewer required
- CLI tooling exists for review and approval

**Key insight:** Narrative intelligence is *ready* — but intentionally paused until trial data is robust.

---

### 3.2 Slice X — SQL Training & Workflow (IN PROGRESS)

**Purpose:** Make the user genuinely fluent in SQL *as used in this system*, not academically.

**Decisions locked:**

- **Canonical SQL tool:** DB Browser for SQLite
- PyCharm Community remains code editor only
- SQL is for:
  - inspection
  - validation
  - diagnostics

**Completed:**

- Module 0–1 (environment, DB Browser, mental models)

**Remaining:**

- Module 2+: joins, GROUP BY, diagnostics patterns, slice‑specific SQL

---

### 3.3 Slice 9A — Universe Blueprint (COMPLETE)

**Purpose:** Define *who* we care about.

**Deliverables:**

- `data/universe_companies.csv`
  - 42 biotech companies
  - tiers: CORE / WATCH / LOW
- `scripts/universe_summary.py`
- SQL checks for universe validation
- `/docs/universe_blueprint.md`

**Key point:** Universe is now a **first‑class concept**.

---

### 3.4 Slice 9B1 — Trial Coverage Framework (COMPLETE · GREEN)

**Purpose:** Define what “trial coverage” actually means, and expose gaps.

#### Locked definitions

- **Trial:** structured clinical study record tied to a company
- **MVTR (Minimal Viable Trial Record):**
  - `trial_id`, `ticker`, `source`
  - AND (`phase` OR `status`)
- **Coverage:** ≥1 MVTR
- **Coverage gap:** zero MVTRs

#### Canonical sources

- Universe: `data/universe_companies.csv`
- Trials input: `data/trials.csv`
- DB: `db/biotech_agent.db`
- Table: `trials`
- Writer: `scripts.import_trials`

#### Diagnostics

- `scripts.trial_coverage_diagnostics`
- SQL under `sql/commands/`
- CSV output: `data/trial_coverage_report.csv`

#### Observed reality (important)

- CORE: 8 / 17 covered
- WATCH: 1 / 16 covered
- LOW: 0 / 9 covered

**Interpretation:** gaps are real, not schema errors.

---

## 4. Why Slice 9B2 Exists (Context for New PM Chat)

Slice 9B1 answered:

> “Where do we have trials data today?”

Slice 9B2 must answer:

> **“How do we systematically ingest and backfill trials so that coverage improves in a controlled, auditable way?”**

9B2 is the **first write‑heavy slice in the Slice 9 series**.

---

## 5. Slice 9B2 — Trial Ingestion & Backfill (PRE‑APPROVAL CONTEXT)

### 5.1 What 9B2 *is*

- Controlled ingestion of additional trials into `trials`
- Focused on closing **CORE tier gaps first**
- Uses deterministic sources (CSV / API exports)
- Validated via 9B1 diagnostics

### 5.2 What 9B2 is *not*

- Not trial intelligence
- Not normalization of phase vocabularies
- Not narrative generation
- Not scoring

### 5.3 Success definition

- CORE coverage materially improves
- Diagnostics show fewer CORE gaps
- Every new trial is auditable back to source

---

## 6. Training Expectations (Critical for Next Chat)

The user:

- Has **4 weeks** for deep SQL + system training
- Wants training **parallel to real slices**
- Prefers repetition through use, not lectures

**The PM chat must:**

- Integrate SQL learning *inside* slice work
- Explain *why* each query matters
- Reinforce mental models repeatedly

---

## 7. Environment & Workflow (LOCKED)

### 7.1 Canonical tools

- **Python:** execution, ingestion, diagnostics
- **DB Browser for SQLite:** SQL inspection
- **PyCharm Community:** code editor only

### 7.2 Canonical loop

1. Run ingestion script
2. Run diagnostics (`trial_coverage_diagnostics`)
3. Inspect DB via DB Browser if needed

No TEMP table juggling required for daily work.

---

## 8. Expectations for the New PM Master Chat

### 8.1 Mandatory behavior

The new PM chat **must**:

- Ask clarifying questions before writing code
- Restate slice goals in plain English
- Propose step‑by‑step execution plans
- Respect slice boundaries strictly
- Avoid “jumping to the end”

### 8.2 Questions the PM chat should ask immediately

- Which trial sources are acceptable for 9B2?
- CORE‑only first, or include WATCH?
- How to log provenance for each trial?
- Batch size limits per ingestion run?
- Rollback expectations if data is bad?

---

## 9. Immediate Next Steps (Explicit)

1. Approve Slice 9B2 scope
2. Kick off Slice 9B2 with a **very detailed Step 0 prompt**
3. Continue Slice X Module 2 training in parallel

---

## 10. Final Note to the Next PM Chat

> This user values **structure over speed**, **clarity over cleverness**, and **trust over automation**.
>
> If something feels ambiguous, stop and ask.
>
> If something feels magical, it’s probably wrong.

---

END OF TRANSITION DOCUMENT

