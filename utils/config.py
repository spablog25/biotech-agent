"""config.py

Configuration helpers for the Biotech Analytics Agent.

Over time this is where you'll:
- Load environment variables (e.g., API keys) via `python-dotenv`.
- Centralize paths, constants, and any secret tokens (never commit those to public repos).
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"


def get_project_root() -> Path:
    return PROJECT_ROOT


def get_data_dir() -> Path:
    return DATA_DIR
