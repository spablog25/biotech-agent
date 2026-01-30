"""
Biotech Agent – Slice 7: Orchestration Layer (run_pipeline)

Entry point:
    python -m scripts.run_pipeline

Purpose:
    Run the full Biotech Agent pipeline in the correct order using existing
    scripts from Slices 1–6B, with basic guardrails and a clean summary.

Scope:
    - NO schema changes
    - NO new data sources or scraping
    - NO change to scoring behavior

This script only orchestrates:
    fetch_financials -> build_company_master -> import_trials
    -> import_narratives -> run_scoring -> scoring_diagnostics
"""

import argparse
import logging
import os
import sys
import subprocess
import sqlite3  # <-- NEW
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

def get_pending_suggestion_counts(db_path: str) -> dict:
    """
    Return a dictionary summarizing pending narrative suggestions.
    Read-only. Never fails the pipeline.
    """
    if not os.path.exists(db_path):
        return {"total": 0}

    try:
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
    except Exception:
        return {"total": 0}

    try:
        cur = con.execute(
            """
            SELECT suggestion_type, COUNT(*) AS cnt
            FROM narrative_suggestions
            WHERE status = 'PENDING'
            GROUP BY suggestion_type
            """
        )
        rows = cur.fetchall()
    except Exception:
        con.close()
        return {"total": 0}

    con.close()

    summary = {"total": 0}
    for row in rows:
        stype = row["suggestion_type"] or "UNKNOWN"
        count = int(row["cnt"])
        summary["total"] += count
        summary[stype] = count
    return summary

# ----- Logging setup ---------------------------------------------------------

LOGGER = logging.getLogger("biotech_agent.pipeline")


def configure_logging(verbose: bool = False) -> None:
    """Configure basic logging for the pipeline."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


# ----- Utilities -------------------------------------------------------------

def project_root() -> str:
    """
    Resolve the project root as the parent directory of the scripts package.

    Assumes this file lives in: <root>/scripts/run_pipeline.py
    """
    this_file = os.path.abspath(__file__)
    scripts_dir = os.path.dirname(this_file)
    root = os.path.dirname(scripts_dir)
    return root


def run_module(
    module_name: str,
    args: Optional[List[str]] = None,
    env: Optional[Dict[str, str]] = None,
    verbose: bool = False,
) -> None:
    """
    Run a Python module as a subprocess: `python -m module_name [args...]`.

    Raises subprocess.CalledProcessError on non-zero exit.
    """
    if args is None:
        args = []

    cmd = [sys.executable, "-m", module_name] + args
    if verbose:
        LOGGER.debug("Running command: %s", " ".join(cmd))

    # Ensure working directory is the project root
    cwd = project_root()
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def file_exists(path: str) -> bool:
    """Return True if the given path exists (file)."""
    return os.path.isfile(path)

# ----- Suggestion Summary Helper (Slice 6C-5) -------------------------------
def get_pending_suggestion_counts(db_path: str) -> dict:
    """
    Return a dictionary summarizing PENDING narrative suggestions.

    This is strictly read-only and is used only for the pipeline warnings block.
    It never raises if the DB/table is missing; it just returns {"total": 0}.
    """
    if not os.path.exists(db_path):
        return {"total": 0}

    try:
        con = sqlite3.connect(db_path)
    except Exception:
        return {"total": 0}

    try:
        cur = con.execute(
            """
            SELECT suggestion_type, COUNT(*) AS cnt
            FROM narrative_suggestions
            WHERE status = 'PENDING'
            GROUP BY suggestion_type
            """
        )
        rows = cur.fetchall()
    except Exception:
        con.close()
        return {"total": 0}

    con.close()

    summary = {"total": 0}
    for suggestion_type, cnt in rows:
        stype = suggestion_type or "UNKNOWN"
        count = int(cnt)
        summary["total"] += count
        summary[stype] = count

    return summary

import sqlite3

def get_pending_suggestion_counts(db_path: str) -> dict:
    """
    Return a dictionary summarizing pending narrative suggestions.
    Read-only. Never fails the pipeline.
    """
    if not os.path.exists(db_path):
        return {"total": 0}

    try:
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
    except Exception:
        return {"total": 0}

    try:
        cur = con.execute(
            """
            SELECT suggestion_type, COUNT(*) AS cnt
            FROM narrative_suggestions
            WHERE status = 'PENDING'
            GROUP BY suggestion_type
            """
        )
        rows = cur.fetchall()
    except Exception:
        con.close()
        return {"total": 0}

    con.close()

    summary = {"total": 0}
    for row in rows:
        stype = row["suggestion_type"] or "UNKNOWN"
        count = int(row["cnt"])
        summary["total"] += count
        summary[stype] = count
    return summary

# ----- Data structures -------------------------------------------------------

@dataclass
class StepResult:
    name: str
    status: str  # "OK", "SKIPPED", "FAILED"
    notes: str = ""


@dataclass
class PipelineContext:
    root: str
    data_dir: str
    db_dir: str
    config_dir: str
    results: List[StepResult] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


# ----- Pipeline steps --------------------------------------------------------

def step_fetch_financials(
    ctx: PipelineContext,
    args: argparse.Namespace,
) -> StepResult:
    name = "Fetch financials"

    if args.skip_financials:
        notes = "--skip-financials"
        LOGGER.info("Skipping %s (%s)", name, notes)
        return StepResult(name=name, status="SKIPPED", notes=notes)

    try:
        LOGGER.info("Running %s...", name)
        run_module("scripts.fetch_financials", verbose=args.verbose)
        LOGGER.info("%s completed.", name)
        return StepResult(name=name, status="OK", notes="scripts.fetch_financials")
    except subprocess.CalledProcessError as exc:
        LOGGER.error("%s failed with exit code %s", name, exc.returncode)
        return StepResult(name=name, status="FAILED", notes=f"exit code {exc.returncode}")


def step_build_company_master(
    ctx: PipelineContext,
    args: argparse.Namespace,
) -> StepResult:
    name = "Build company master"

    try:
        LOGGER.info("Running %s...", name)
        run_module("scripts.build_company_master", verbose=args.verbose)
        LOGGER.info("%s completed.", name)
        return StepResult(name=name, status="OK", notes="scripts.build_company_master")
    except subprocess.CalledProcessError as exc:
        LOGGER.error("%s failed with exit code %s", name, exc.returncode)
        return StepResult(name=name, status="FAILED", notes=f"exit code {exc.returncode}")


def step_import_trials(
    ctx: PipelineContext,
    args: argparse.Namespace,
) -> StepResult:
    name = "Import trials"

    if args.skip_trials_import:
        notes = "--skip-trials-import"
        LOGGER.info("Skipping %s (%s)", name, notes)
        return StepResult(name=name, status="SKIPPED", notes=notes)

    trials_csv = os.path.join(ctx.data_dir, "trials.csv")
    if not file_exists(trials_csv):
        notes = f"{os.path.relpath(trials_csv, ctx.root)} not found"
        LOGGER.warning("Skipping %s: %s", name, notes)
        ctx.warnings.append(f"{name}: {notes}")
        return StepResult(name=name, status="SKIPPED", notes=notes)

    try:
        LOGGER.info("Running %s...", name)
        run_module("scripts.import_trials", verbose=args.verbose)
        LOGGER.info("%s completed.", name)
        return StepResult(name=name, status="OK", notes="scripts.import_trials")
    except subprocess.CalledProcessError as exc:
        LOGGER.error("%s failed with exit code %s", name, exc.returncode)
        return StepResult(name=name, status="FAILED", notes=f"exit code {exc.returncode}")


def step_import_narratives(
    ctx: PipelineContext,
    args: argparse.Namespace,
) -> StepResult:
    name = "Import narratives"

    if args.skip_narratives_import:
        notes = "--skip-narratives-import"
        LOGGER.info("Skipping %s (%s)", name, notes)
        return StepResult(name=name, status="SKIPPED", notes=notes)

    narratives_csv = os.path.join(ctx.data_dir, "narratives.csv")
    if not file_exists(narratives_csv):
        notes = f"{os.path.relpath(narratives_csv, ctx.root)} not found"
        LOGGER.warning("Skipping %s: %s", name, notes)
        ctx.warnings.append(f"{name}: {notes}")
        return StepResult(name=name, status="SKIPPED", notes=notes)

    db_path = os.path.join(ctx.db_dir, "biotech_agent.db")

    try:
        LOGGER.info("Running %s...", name)
        run_module(
            "scripts.import_narratives",
            args=[
                "--csv", os.path.relpath(narratives_csv, ctx.root),
                "--db", os.path.relpath(db_path, ctx.root),
            ],
            verbose=args.verbose,
        )
        LOGGER.info("%s completed.", name)
        return StepResult(name=name, status="OK", notes="scripts.import_narratives")
    except subprocess.CalledProcessError as exc:
        LOGGER.error("%s failed with exit code %s", name, exc.returncode)
        return StepResult(name=name, status="FAILED", notes=f"exit code {exc.returncode}")

def step_run_scoring(
    ctx: PipelineContext,
    args: argparse.Namespace,
) -> StepResult:
    name = "Run scoring"

    companies_master = os.path.join(ctx.data_dir, "companies_master.csv")
    scoring_config = os.path.join(ctx.config_dir, "scoring_config.yaml")

    missing: List[str] = []
    if not file_exists(companies_master):
        missing.append(os.path.relpath(companies_master, ctx.root))
    if not file_exists(scoring_config):
        missing.append(os.path.relpath(scoring_config, ctx.root))

    if missing:
        notes = "missing required inputs: " + ", ".join(missing)
        LOGGER.error("%s cannot run: %s", name, notes)
        ctx.warnings.append(f"{name}: {notes}")
        return StepResult(name=name, status="FAILED", notes=notes)

    try:
        LOGGER.info("Running %s...", name)
        run_module("scripts.run_scoring", verbose=args.verbose)
        LOGGER.info("%s completed.", name)
    except subprocess.CalledProcessError as exc:
        LOGGER.error("%s failed with exit code %s", name, exc.returncode)
        return StepResult(name=name, status="FAILED", notes=f"exit code {exc.returncode}")

    # Post-condition: check company_scores.csv
    company_scores = os.path.join(ctx.data_dir, "company_scores.csv")
    if not file_exists(company_scores):
        notes = f"{os.path.relpath(company_scores, ctx.root)} not created"
        LOGGER.error("%s: %s", name, notes)
        ctx.warnings.append(f"{name}: {notes}")
        return StepResult(name=name, status="FAILED", notes=notes)

    return StepResult(name=name, status="OK", notes="scripts.run_scoring")


def step_scoring_diagnostics(
    ctx: PipelineContext,
    args: argparse.Namespace,
) -> StepResult:
    name = "Scoring diagnostics"

    if args.skip_diagnostics:
        notes = "--skip-diagnostics"
        LOGGER.info("Skipping %s (%s)", name, notes)
        return StepResult(name=name, status="SKIPPED", notes=notes)

    company_scores = os.path.join(ctx.data_dir, "company_scores.csv")
    if not file_exists(company_scores):
        notes = f"{os.path.relpath(company_scores, ctx.root)} not found"
        LOGGER.warning("Skipping %s: %s", name, notes)
        ctx.warnings.append(f"{name}: {notes}")
        return StepResult(name=name, status="SKIPPED", notes=notes)

    try:
        LOGGER.info("Running %s...", name)
        run_module("scripts.scoring_diagnostics", verbose=args.verbose)
        LOGGER.info("%s completed.", name)
        return StepResult(name=name, status="OK", notes="scripts.scoring_diagnostics")
    except subprocess.CalledProcessError as exc:
        LOGGER.error("%s failed with exit code %s", name, exc.returncode)
        return StepResult(name=name, status="FAILED", notes=f"exit code {exc.returncode}")


# ----- CLI & main orchestration ---------------------------------------------

def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Biotech Agent – Slice 7 Orchestration Pipeline",
    )

    parser.add_argument(
        "--skip-financials",
        action="store_true",
        help="Skip fetch_financials step.",
    )
    parser.add_argument(
        "--skip-trials-import",
        action="store_true",
        help="Skip import_trials step.",
    )
    parser.add_argument(
        "--skip-narratives-import",
        action="store_true",
        help="Skip import_narratives step.",
    )
    parser.add_argument(
        "--skip-diagnostics",
        action="store_true",
        help="Skip scoring_diagnostics step.",
    )
    parser.add_argument(
        "--continue-on-error",
        action="store_true",
        help="Continue pipeline even if a step fails.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not execute steps; only show what would run.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging.",
    )

    return parser.parse_args(argv)


def print_summary(ctx: PipelineContext) -> None:
    print("\n==== Biotech Agent – Slice 7 Pipeline Summary ====\n")

    # Determine column widths
    name_col_width = max(len("Step"), max(len(r.name) for r in ctx.results)) + 2
    status_col_width = max(len("Status"), 8)
    notes_col_width = max(len("Notes"), 20)

    header = (
        f"{'Step'.ljust(name_col_width)}"
        f"{'Status'.ljust(status_col_width)}"
        f"{'Notes'.ljust(notes_col_width)}"
    )
    print(header)
    print("-" * len(header))

    for result in ctx.results:
        print(
            f"{result.name.ljust(name_col_width)}"
            f"{result.status.ljust(status_col_width)}"
            f"{(result.notes or '').ljust(notes_col_width)}"
        )

    print("\nOutputs (if run_scoring succeeded):")
    print(f"  - {os.path.relpath(os.path.join(ctx.data_dir, 'companies_master.csv'), ctx.root)}")
    print(f"  - {os.path.relpath(os.path.join(ctx.data_dir, 'company_scores.csv'), ctx.root)}")

    if ctx.warnings:
        print("\nWarnings:")
        for w in ctx.warnings:
            print(f"  - {w}")

    print("===================================================\n")


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    configure_logging(verbose=args.verbose)

    root = project_root()
    data_dir = os.path.join(root, "data")
    db_dir = os.path.join(root, "db")
    config_dir = os.path.join(root, "config")

    ctx = PipelineContext(
        root=root,
        data_dir=data_dir,
        db_dir=db_dir,
        config_dir=config_dir,
    )

    LOGGER.info("Project root: %s", root)
    LOGGER.info("Data dir:     %s", data_dir)
    LOGGER.info("DB dir:       %s", db_dir)
    LOGGER.info("Config dir:   %s", config_dir)

    # Define step functions in order
    steps = [
        step_fetch_financials,
        step_build_company_master,
        step_import_trials,
        step_import_narratives,
        step_run_scoring,
        step_scoring_diagnostics,
    ]

    if args.dry_run:
        LOGGER.info("DRY RUN: no steps will actually be executed.")
        for step_func in steps:
            name = step_func.__name__.replace("step_", "").replace("_", " ").title()
            ctx.results.append(
                StepResult(
                    name=name,
                    status="SKIPPED",
                    notes="dry-run (would run)",
                )
            )
        print_summary(ctx)
        # === Slice 6C-5: Narrative Suggestions Warning Block ===
        db_path = os.path.join(ctx.db_dir, "biotech_agent.db")
        counts = get_pending_suggestion_counts(db_path)

        print("\n=== Narrative Suggestions (warnings only) ===")
        if counts.get("total", 0) == 0:
            print("Narrative suggestions: none pending.")
        else:
            print(f"Pending total      : {counts['total']}")
            for stype in ["ADD_TAGS", "IMPROVE_WHY_IT_MATTERS", "CHECK_TYPE"]:
                if stype in counts:
                    print(f"  {stype:<24}: {counts[stype]}")

            for stype, val in counts.items():
                if stype in {"total", "ADD_TAGS", "IMPROVE_WHY_IT_MATTERS", "CHECK_TYPE"}:
                    continue
                print(f"  {stype:<24}: {val}")

            print("(Review details with: python -m scripts.narrative_suggestions_cli summary)")
        return 0

    for step_func in steps:
        result = step_func(ctx, args)
        ctx.results.append(result)

        if result.status == "FAILED" and not args.continue_on_error:
            LOGGER.error(
                "Stopping pipeline due to failure in step: %s (use --continue-on-error to proceed)",
                result.name,
            )
            print_summary(ctx)
            return 1

    print_summary(ctx)

    # === Narrative Suggestions (warnings only) – Slice 6C-5 ===
    db_path = os.path.join(ctx.db_dir, "biotech_agent.db")
    counts = get_pending_suggestion_counts(db_path)

    print("\n=== Narrative Suggestions (warnings only) ===")
    if counts.get("total", 0) == 0:
        print("Narrative suggestions: none pending.")
    else:
        print(f"Pending total      : {counts['total']}")
        # Show the three canonical suggestion types if present
        for stype in ["ADD_TAGS", "IMPROVE_WHY_IT_MATTERS", "CHECK_TYPE"]:
            if stype in counts:
                print(f"  {stype:<24}: {counts[stype]}")
        # If any other types somehow exist, show them defensively
        for stype, val in counts.items():
            if stype in {"total", "ADD_TAGS", "IMPROVE_WHY_IT_MATTERS", "CHECK_TYPE"}:
                continue
            print(f"  {stype:<24}: {val}")
        print("(Review details with: python -m scripts.narrative_suggestions_cli summary)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
