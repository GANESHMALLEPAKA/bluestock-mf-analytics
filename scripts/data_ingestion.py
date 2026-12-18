"""
Bluestock Fintech - Mutual Fund Analytics Platform
Day 1 Data Ingestion & AMFI Code Validation Script

Loads all 10 raw CSV datasets from data/raw/, prints shapes, dtypes,
and validates AMFI scheme code referential integrity.
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"


def inspect_and_validate() -> None:
    csv_files = sorted(RAW_DIR.glob("0[1-9]_*.csv")) + sorted(RAW_DIR.glob("10_*.csv"))
    datasets = {}
    for path in csv_files:
        df = pd.read_csv(path)
        datasets[path.name] = df
        print(f"=== {path.name} === shape={df.shape}")
        print(df.dtypes.to_string())
        print(df.head(2).to_string())
        print()

    master = datasets["01_fund_master.csv"]
    master_codes = set(master["amfi_code"].astype(str))
    print("Unique Fund Houses:", master["fund_house"].nunique())
    print("Categories:", master["category"].value_counts().to_dict())
    print("Sub-categories:", master["sub_category"].value_counts().to_dict())

    for fname in ["02_nav_history.csv", "07_scheme_performance.csv", "08_investor_transactions.csv", "09_portfolio_holdings.csv"]:
        codes = set(datasets[fname]["amfi_code"].astype(str))
        orphans = codes - master_codes
        print(f"AMFI Validation | {fname:30s} | unique={len(codes):2d} | orphans={len(orphans)}")


if __name__ == "__main__":
    inspect_and_validate()
