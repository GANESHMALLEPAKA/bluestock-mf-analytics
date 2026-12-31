"""
Bluestock Fintech - Mutual Fund Analytics Platform
Master Pipeline Runner (runs ETL -> Metrics -> Quant -> Weekly HTML Report)

Usage:
  python scripts/run_pipeline.py
"""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
logger = logging.getLogger("run_pipeline")

SCRIPTS_DIR = Path(__file__).resolve().parent


def run_step(script_name: str) -> None:
    path = SCRIPTS_DIR / script_name
    logger.info("Running %s ...", script_name)
    res = subprocess.run([sys.executable, str(path)], check=True)
    logger.info("Completed %s (exit=%d)", script_name, res.returncode)


def main() -> None:
    for script in [
        "etl_pipeline.py",
        "compute_metrics.py",
        "recommender.py",
        "portfolio_optimization.py",
        "weekly_email_report.py",
    ]:
        run_step(script)
    logger.info("All pipeline stages completed successfully.")


if __name__ == "__main__":
    main()
