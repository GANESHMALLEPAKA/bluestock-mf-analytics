"""
Bluestock Fintech - Mutual Fund Analytics Platform
Live NAV Fetcher from mfapi.in (Day 1 + Bonus B1: Weekday 8 PM Scheduled ETL)

Usage:
  python scripts/live_nav_fetch.py
  python scripts/live_nav_fetch.py --show-schedule
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Dict, List

import pandas as pd
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("live_nav_fetch")

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

DEFAULT_SCHEMES: Dict[str, str] = {
    "125497": "HDFC Top 100 Fund - Direct",
    "119551": "SBI Bluechip Fund - Regular",
    "120503": "ICICI Prudential Bluechip Fund - Direct",
    "118632": "Nippon India Large Cap Fund - Direct",
    "119092": "Axis Bluechip Fund - Direct",
    "120841": "Kotak Bluechip Fund - Direct",
}


def fetch_scheme_nav(amfi_code: str, timeout: int = 15) -> pd.DataFrame:
    """Fetch historical and latest NAV from api.mfapi.in for a given AMFI code."""
    url = f"https://api.mfapi.in/mf/{amfi_code}"
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    meta = payload.get("meta", {})
    data = payload.get("data", [])
    if not data:
        raise ValueError(f"No NAV data returned for AMFI code {amfi_code}")

    df = pd.DataFrame(data)
    df["amfi_code"] = str(amfi_code)
    df["scheme_name"] = meta.get("scheme_name", "")
    df["fund_house"] = meta.get("fund_house", "")
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce").dt.strftime("%Y-%m-%d")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["date", "nav"]).sort_values("date").reset_index(drop=True)
    return df[["amfi_code", "scheme_name", "fund_house", "date", "nav"]]


def fetch_all(codes: List[str] | None = None) -> pd.DataFrame:
    """Fetch NAVs for all target schemes and save individual + combined raw CSVs."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target_codes = codes or list(DEFAULT_SCHEMES.keys())
    combined = []

    for code in target_codes:
        try:
            df = fetch_scheme_nav(code)
            out_file = RAW_DIR / f"live_nav_{code}.csv"
            df.to_csv(out_file, index=False)
            latest = df.iloc[-1]
            logger.info(
                "Fetched %-6s | rows=%4d | latest=%s | NAV=Rs. %.4f",
                code, len(df), latest["date"], latest["nav"],
            )
            combined.append(df)
        except Exception as exc:
            logger.error("Failed to fetch AMFI code %s: %s", code, exc)

    if combined:
        all_df = pd.concat(combined, ignore_index=True)
        all_df.to_csv(RAW_DIR / "live_nav_combined.csv", index=False)
        logger.info("Saved combined live NAV snapshot (%d rows) to %s", len(all_df), RAW_DIR / "live_nav_combined.csv")
        return all_df
    return pd.DataFrame()


def print_schedule_instructions() -> None:
    """Print cron (Linux/macOS) and Task Scheduler (Windows) commands for Weekday 8 PM."""
    script_path = Path(__file__).resolve()
    print("\n=== Bonus B1: Scheduled Weekday 8:00 PM NAV Fetch ===")
    print("Linux / macOS (crontab -e):")
    print(f"  0 20 * * 1-5 python3 \"{script_path}\" >> \"{BASE_DIR / 'live_nav_cron.log'}\" 2>&1\n")
    print("Windows Task Scheduler (PowerShell / cmd):")
    print(
        f'  schtasks /Create /TN "Bluestock_Live_NAV_Fetch" /TR "python \\"{script_path}\\"" '
        "/SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 20:00 /F\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch live NAVs from mfapi.in")
    parser.add_argument("--codes", nargs="*", help="Optional AMFI scheme codes")
    parser.add_argument("--show-schedule", action="store_true", help="Print cron & Task Scheduler commands")
    args = parser.parse_args()

    if args.show_schedule:
        print_schedule_instructions()
    else:
        fetch_all(args.codes)
