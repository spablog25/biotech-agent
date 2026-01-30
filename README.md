# Biotech Analytics Agent

This project is the starting skeleton for your **Biotech Analytics Agent**, focused on:
- Small- and mid-cap biotechnology companies (primarily US-listed)
- Platform innovators (RNA, gene editing, ADCs, etc.)
- Underfollowed names with major clinical catalysts (Phase 2 / Phase 3 / FDA events)

## Folder structure

- `data/`
  - `companies.csv` — master list of companies you are tracking.
- `scripts/`
  - `fetch_financials.py` — (starter stub) will pull market data and basic financials.
- `utils/`
  - `config.py` — (starter stub) for environment / API key handling.
- `platform_definitions.md` — canonical definitions for each therapeutic platform.

## Next steps (high level)

1. Open this folder as a project in PyCharm.
2. Create and activate a Python virtual environment.
3. Install dependencies from `requirements.txt`.
4. Start by opening `data/companies.csv` and adding or editing companies.
5. Implement logic in `scripts/fetch_financials.py` to pull market caps, prices, and other metrics.

All heavy logic will be added incrementally as you and ChatGPT expand the system.
