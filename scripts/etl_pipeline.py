"""
Bluestock Fintech - Mutual Fund Analytics Platform
Master ETL Pipeline Script (Deliverable D1 & D2)

Extracts raw CSVs from data/raw/, cleans and validates all 10 datasets,
handles missing holiday NAVs via business-day reindexing + forward-fill,
writes cleaned CSVs to data/processed/, and loads the SQLite star schema
at data/db/bluestock_mf.db.
"""

from __future__ import annotations

import logging
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("bluestock_etl")

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_PATH = BASE_DIR / "data" / "db" / "bluestock_mf.db"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


def load_raw_csv(filename: str) -> pd.DataFrame:
    """Load a raw CSV file with existence check."""
    path = RAW_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Required raw dataset not found: {path}")
    df = pd.read_csv(path)
    logger.info("Loaded %-32s | shape=%s", filename, df.shape)
    return df


def clean_fund_master(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and standardise 01_fund_master.csv."""
    out = df.copy()
    out["amfi_code"] = out["amfi_code"].astype(str).str.strip()
    out["launch_date"] = pd.to_datetime(out["launch_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    for col in ["fund_house", "scheme_name", "category", "sub_category", "plan", "benchmark", "fund_manager", "risk_category"]:
        out[col] = out[col].astype(str).str.strip()
    out = out.drop_duplicates(subset=["amfi_code"]).reset_index(drop=True)
    return out


def clean_nav_history(df: pd.DataFrame, valid_codes: set[str]) -> pd.DataFrame:
    """Clean 02_nav_history.csv: reindex to business days, forward-fill holidays, compute returns."""
    out = df.copy()
    out["amfi_code"] = out["amfi_code"].astype(str).str.strip()
    out = out[out["amfi_code"].isin(valid_codes)].copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out["nav"] = pd.to_numeric(out["nav"], errors="coerce")
    out = out.dropna(subset=["amfi_code", "date", "nav"])
    out = out[out["nav"] > 0]
    out = out.drop_duplicates(subset=["amfi_code", "date"]).sort_values(["amfi_code", "date"])

    # Reindex each scheme to full business-day range and forward-fill missing holiday NAVs
    filled_frames = []
    for code, grp in out.groupby("amfi_code", sort=False):
        b_range = pd.date_range(grp["date"].min(), grp["date"].max(), freq="B")
        reindexed = grp.set_index("date").reindex(b_range)
        reindexed["amfi_code"] = code
        reindexed["nav"] = reindexed["nav"].ffill()
        reindexed = reindexed.dropna(subset=["nav"]).reset_index().rename(columns={"index": "date"})
        reindexed["daily_return_pct"] = reindexed["nav"].pct_change() * 100.0
        filled_frames.append(reindexed)

    result = pd.concat(filled_frames, ignore_index=True)
    result["nav_date"] = result["date"].dt.strftime("%Y-%m-%d")
    result = result[["amfi_code", "nav_date", "nav", "daily_return_pct"]]
    logger.info("Cleaned NAV history | rows=%d (after business-day ffill)", len(result))
    return result


def clean_transactions(df: pd.DataFrame, valid_codes: set[str]) -> pd.DataFrame:
    """Clean 08_investor_transactions.csv: standardise types, validate amount > 0 & KYC."""
    out = df.copy()
    out["amfi_code"] = out["amfi_code"].astype(str).str.strip()
    out = out[out["amfi_code"].isin(valid_codes)].copy()
    out["transaction_date"] = pd.to_datetime(out["transaction_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    out["amount_inr"] = pd.to_numeric(out["amount_inr"], errors="coerce")
    out = out.dropna(subset=["investor_id", "transaction_date", "amfi_code", "amount_inr"])
    out = out[out["amount_inr"] > 0]

    type_map = {"sip": "SIP", "lumpsum": "Lumpsum", "redemption": "Redemption"}
    out["transaction_type"] = (
        out["transaction_type"].astype(str).str.strip().str.lower().map(type_map).fillna("SIP")
    )
    out["kyc_status"] = out["kyc_status"].astype(str).str.strip().str.title()
    return out.reset_index(drop=True)


def clean_performance(df: pd.DataFrame, valid_codes: set[str], as_of_date: str) -> pd.DataFrame:
    """Clean 07_scheme_performance.csv: validate numeric fields, flag negative Sharpe."""
    out = df.copy()
    out["amfi_code"] = out["amfi_code"].astype(str).str.strip()
    out = out[out["amfi_code"].isin(valid_codes)].copy()
    numeric_cols = [
        "return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct",
        "alpha", "beta", "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
        "max_drawdown_pct", "aum_crore", "expense_ratio_pct", "morningstar_rating",
    ]
    for col in numeric_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out["is_negative_sharpe"] = (out["sharpe_ratio"] < 0).astype(int)
    invalid_exp = out[(out["expense_ratio_pct"] < 0.05) | (out["expense_ratio_pct"] > 3.0)]
    if not invalid_exp.empty:
        logger.warning("Found %d schemes with unusual expense_ratio_pct", len(invalid_exp))
    out["as_of_date"] = as_of_date
    return out.reset_index(drop=True)


def clean_benchmarks(df: pd.DataFrame) -> pd.DataFrame:
    """Clean 10_benchmark_indices.csv: business-day ffill and daily_return_pct."""
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out["close_value"] = pd.to_numeric(out["close_value"], errors="coerce")
    out = out.dropna(subset=["date", "index_name", "close_value"])
    out = out.drop_duplicates(subset=["date", "index_name"]).sort_values(["index_name", "date"])

    frames = []
    for idx_name, grp in out.groupby("index_name", sort=False):
        b_range = pd.date_range(grp["date"].min(), grp["date"].max(), freq="B")
        reindexed = grp.set_index("date").reindex(b_range)
        reindexed["index_name"] = idx_name
        reindexed["close_value"] = reindexed["close_value"].ffill()
        reindexed = reindexed.dropna(subset=["close_value"]).reset_index().rename(columns={"index": "date"})
        reindexed["daily_return_pct"] = reindexed["close_value"].pct_change() * 100.0
        frames.append(reindexed)

    result = pd.concat(frames, ignore_index=True)
    result["date"] = result["date"].dt.strftime("%Y-%m-%d")
    return result[["date", "index_name", "close_value", "daily_return_pct"]]


def build_dim_date(dates: pd.Series) -> pd.DataFrame:
    """Construct dim_date dimension table from sorted unique dates."""
    dt = pd.to_datetime(dates.dropna().unique()).sort_values()
    dim = pd.DataFrame({"dt": dt})
    dim["date_id"] = dim["dt"].dt.strftime("%Y%m%d").astype(int)
    dim["date"] = dim["dt"].dt.strftime("%Y-%m-%d")
    dim["year"] = dim["dt"].dt.year
    dim["month"] = dim["dt"].dt.month
    dim["quarter"] = dim["dt"].dt.quarter
    dim["day_of_week"] = dim["dt"].dt.dayofweek
    dim["is_weekday"] = (dim["day_of_week"] < 5).astype(int)
    return dim[["date_id", "date", "year", "month", "quarter", "day_of_week", "is_weekday"]]


def run_etl() -> None:
    """Execute full Extract -> Transform -> Load pipeline."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 1. Extract
    raw_fund = load_raw_csv("01_fund_master.csv")
    raw_nav = load_raw_csv("02_nav_history.csv")
    raw_aum = load_raw_csv("03_aum_by_fund_house.csv")
    raw_sip = load_raw_csv("04_monthly_sip_inflows.csv")
    raw_cat = load_raw_csv("05_category_inflows.csv")
    raw_folio = load_raw_csv("06_industry_folio_count.csv")
    raw_perf = load_raw_csv("07_scheme_performance.csv")
    raw_tx = load_raw_csv("08_investor_transactions.csv")
    raw_port = load_raw_csv("09_portfolio_holdings.csv")
    raw_bench = load_raw_csv("10_benchmark_indices.csv")

    # 2. Transform
    dim_fund = clean_fund_master(raw_fund)
    valid_codes = set(dim_fund["amfi_code"])

    fact_nav = clean_nav_history(raw_nav, valid_codes)
    as_of_date = fact_nav["nav_date"].max()

    fact_tx = clean_transactions(raw_tx, valid_codes)
    fact_perf = clean_performance(raw_perf, valid_codes, as_of_date)

    fact_port = raw_port.copy()
    fact_port["amfi_code"] = fact_port["amfi_code"].astype(str).str.strip()
    fact_port = fact_port[fact_port["amfi_code"].isin(valid_codes)].copy()
    fact_port["portfolio_date"] = pd.to_datetime(fact_port["portfolio_date"]).dt.strftime("%Y-%m-%d")

    fact_aum = raw_aum.copy()
    fact_aum["date"] = pd.to_datetime(fact_aum["date"]).dt.strftime("%Y-%m-%d")

    fact_sip = raw_sip.sort_values("month").reset_index(drop=True)
    if fact_sip["yoy_growth_pct"].isna().any():
        computed_yoy = fact_sip["sip_inflow_crore"].pct_change(12) * 100.0
        fact_sip["yoy_growth_pct"] = fact_sip["yoy_growth_pct"].fillna(computed_yoy.round(2))

    fact_cat = raw_cat.copy()
    fact_folio = raw_folio.copy()
    fact_bench = clean_benchmarks(raw_bench)

    all_dates = pd.concat([fact_nav["nav_date"], fact_tx["transaction_date"], fact_bench["date"]], ignore_index=True)
    dim_date = build_dim_date(all_dates)

    # Save cleaned CSVs to data/processed/
    processed_outputs = {
        "clean_fund_master.csv": dim_fund,
        "clean_nav.csv": fact_nav,
        "clean_aum_by_fund_house.csv": fact_aum,
        "clean_monthly_sip_inflows.csv": fact_sip,
        "clean_category_inflows.csv": fact_cat,
        "clean_industry_folio_count.csv": fact_folio,
        "clean_performance.csv": fact_perf,
        "clean_transactions.csv": fact_tx,
        "clean_portfolio_holdings.csv": fact_port,
        "clean_benchmark_indices.csv": fact_bench,
    }
    for fname, df_out in processed_outputs.items():
        df_out.to_csv(PROCESSED_DIR / fname, index=False)
    logger.info("Saved %d cleaned CSVs to %s", len(processed_outputs), PROCESSED_DIR)

    # 3. Load into SQLite Star Schema
    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema DDL not found: {SCHEMA_PATH}")
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(schema_sql)
        dim_fund.to_sql("dim_fund", conn, if_exists="append", index=False)
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        fact_nav.to_sql("fact_nav", conn, if_exists="append", index=False, chunksize=5000)
        fact_tx.to_sql("fact_transactions", conn, if_exists="append", index=False, chunksize=5000)
        fact_perf.to_sql("fact_performance", conn, if_exists="append", index=False)
        fact_port.to_sql("fact_portfolio", conn, if_exists="append", index=False)
        fact_aum.to_sql("fact_aum", conn, if_exists="append", index=False)
        fact_sip.to_sql("fact_sip_industry", conn, if_exists="append", index=False)
        fact_cat.to_sql("fact_category_inflows", conn, if_exists="append", index=False)
        fact_folio.to_sql("fact_industry_folios", conn, if_exists="append", index=False)
        fact_bench.to_sql("fact_benchmarks", conn, if_exists="append", index=False, chunksize=5000)
        conn.commit()

        # Verify loaded counts
        tables = [
            "dim_fund", "dim_date", "fact_nav", "fact_transactions",
            "fact_performance", "fact_portfolio", "fact_aum",
            "fact_sip_industry", "fact_category_inflows",
            "fact_industry_folios", "fact_benchmarks",
        ]
        for tbl in tables:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            logger.info("SQLite table %-24s | rows=%d", tbl, cnt)

    logger.info("ETL Pipeline completed successfully. Database: %s", DB_PATH)


if __name__ == "__main__":
    try:
        run_etl()
    except Exception as exc:
        logger.exception("ETL Pipeline failed: %s", exc)
        sys.exit(1)
