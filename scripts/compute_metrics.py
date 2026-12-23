"""
Bluestock Fintech - Mutual Fund Analytics Platform
Performance & Risk Metrics Engine (Deliverable D4)

Computes daily returns, 1Y/3Y/5Y CAGR (annualised with 252 trading days),
Sharpe Ratio (Rf = 6.5%), Sortino Ratio, OLS Alpha & Beta vs NIFTY100,
Tracking Error, Maximum Drawdown, and Composite Fund Scorecard (0-100).
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("compute_metrics")

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
TRADING_DAYS_PER_YEAR = 252
RISK_FREE_RATE_ANN = 0.065  # 6.5% RBI repo rate proxy


def compute_cagr(nav_series: pd.Series, years: int) -> float:
    """Compute CAGR over `years` * 252 trading days."""
    n_days = years * TRADING_DAYS_PER_YEAR
    if len(nav_series) < n_days + 1:
        if len(nav_series) < 2:
            return np.nan
        actual_n = len(nav_series) - 1
        return float((nav_series.iloc[-1] / nav_series.iloc[0]) ** (TRADING_DAYS_PER_YEAR / actual_n) - 1.0)
    return float((nav_series.iloc[-1] / nav_series.iloc[-n_days - 1]) ** (1.0 / years) - 1.0)


def compute_all_metrics() -> pd.DataFrame:
    """Compute all risk-return metrics and export D4 CSV deliverables."""
    fund_df = pd.read_csv(PROCESSED_DIR / "clean_fund_master.csv", dtype={"amfi_code": str})
    nav_df = pd.read_csv(PROCESSED_DIR / "clean_nav.csv", dtype={"amfi_code": str})
    bench_df = pd.read_csv(PROCESSED_DIR / "clean_benchmark_indices.csv")
    perf_raw = pd.read_csv(PROCESSED_DIR / "clean_performance.csv", dtype={"amfi_code": str})

    nav_df["nav_date"] = pd.to_datetime(nav_df["nav_date"])
    nav_df = nav_df.sort_values(["amfi_code", "nav_date"]).reset_index(drop=True)
    nav_df["daily_return"] = nav_df.groupby("amfi_code")["nav"].pct_change()

    # Save returns_computed.csv
    nav_df.to_csv(PROCESSED_DIR / "returns_computed.csv", index=False)

    # Benchmark daily returns (NIFTY100 primary, NIFTY50 secondary)
    bench_df["date"] = pd.to_datetime(bench_df["date"])
    nifty100 = (
        bench_df[bench_df["index_name"] == "NIFTY100"]
        .sort_values("date")
        .set_index("date")["close_value"]
        .pct_change()
        .dropna()
    )

    records = []
    for _, fund in fund_df.iterrows():
        code = fund["amfi_code"]
        sub = nav_df[nav_df["amfi_code"] == code].dropna(subset=["daily_return"]).copy()
        fund_nav = nav_df[nav_df["amfi_code"] == code].reset_index(drop=True)
        nav_s = fund_nav["nav"]
        nav_dates = fund_nav["nav_date"]
        rets = sub["daily_return"]
        n_days = len(rets)
        if n_days < 20:
            continue

        ann_return = float((1.0 + rets).prod() ** (TRADING_DAYS_PER_YEAR / n_days) - 1.0)
        ann_vol = float(rets.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR))

        cagr_1y = compute_cagr(nav_s, 1)
        cagr_3y = compute_cagr(nav_s, 3)
        cagr_5y = compute_cagr(nav_s, 5)

        sharpe = (ann_return - RISK_FREE_RATE_ANN) / ann_vol if ann_vol > 0 else 0.0

        neg_rets = rets[rets < 0]
        downside_std = float(neg_rets.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)) if len(neg_rets) > 1 else ann_vol
        sortino = (ann_return - RISK_FREE_RATE_ANN) / downside_std if downside_std > 0 else 0.0

        # OLS Alpha & Beta vs NIFTY100
        merged_b = pd.concat([sub.set_index("nav_date")["daily_return"], nifty100], axis=1, join="inner").dropna().sort_index()
        merged_b.columns = ["fund_ret", "bench_ret"]
        if len(merged_b) > 20:
            slope, intercept, _, _, _ = stats.linregress(merged_b["bench_ret"], merged_b["fund_ret"])
            beta = float(slope)
            alpha = float(intercept * TRADING_DAYS_PER_YEAR)
            tracking_error = float((merged_b["fund_ret"] - merged_b["bench_ret"]).std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR))
        else:
            beta, alpha, tracking_error = np.nan, np.nan, np.nan

        if len(merged_b) >= 63:
            win63 = merged_b.iloc[-63:]
            _, r_intercept, _, _, _ = stats.linregress(win63["bench_ret"], win63["fund_ret"])
            rolling_3m_alpha = float(r_intercept * TRADING_DAYS_PER_YEAR)
        else:
            rolling_3m_alpha = np.nan

        # Max Drawdown & Peak/Trough Dates
        running_max = nav_s.cummax()
        dd = nav_s / running_max - 1.0
        trough_idx = int(dd.idxmin())
        max_dd = float(dd.iloc[trough_idx])
        peak_idx = int(nav_s.iloc[: trough_idx + 1].idxmax())
        max_dd_peak_date = nav_dates.iloc[peak_idx].strftime("%Y-%m-%d")
        max_dd_trough_date = nav_dates.iloc[trough_idx].strftime("%Y-%m-%d")

        records.append({
            "amfi_code": code,
            "scheme_name": fund["scheme_name"],
            "fund_house": fund["fund_house"],
            "category": fund["category"],
            "sub_category": fund["sub_category"],
            "plan": fund["plan"],
            "expense_ratio_pct": fund["expense_ratio_pct"],
            "risk_category": fund["risk_category"],
            "n_trading_days": n_days,
            "ann_return_pct": round(ann_return * 100, 2),
            "cagr_1yr_pct": round(cagr_1y * 100, 2),
            "cagr_3yr_pct": round(cagr_3y * 100, 2),
            "cagr_5yr_pct": round(cagr_5y * 100, 2),
            "ann_volatility_pct": round(ann_vol * 100, 2),
            "sharpe_ratio": round(sharpe, 3),
            "sortino_ratio": round(sortino, 3),
            "alpha_pct": round(alpha * 100, 2) if pd.notna(alpha) else np.nan,
            "beta": round(beta, 3) if pd.notna(beta) else np.nan,
            "tracking_error_pct": round(tracking_error * 100, 2) if pd.notna(tracking_error) else np.nan,
            "rolling_3m_alpha_latest_pct": round(rolling_3m_alpha * 100, 2) if pd.notna(rolling_3m_alpha) else np.nan,
            "max_drawdown_pct": round(max_dd * 100, 2),
            "max_dd_peak_date": max_dd_peak_date,
            "max_dd_trough_date": max_dd_trough_date,
        })

    metrics_df = pd.DataFrame(records)
    metrics_df = metrics_df.merge(perf_raw[["amfi_code", "aum_crore", "morningstar_rating"]], on="amfi_code", how="left")

    # Composite Fund Scorecard (0-100):
    # 30% 3yr CAGR rank + 25% Sharpe rank + 20% Alpha rank + 15% Expense Ratio (inv) + 10% Max DD (inv)
    r_3y = metrics_df["cagr_3yr_pct"].rank(pct=True) * 100
    r_sharpe = metrics_df["sharpe_ratio"].rank(pct=True) * 100
    r_alpha = metrics_df["alpha_pct"].rank(pct=True) * 100
    r_exp = metrics_df["expense_ratio_pct"].rank(pct=True, ascending=False) * 100
    r_dd = metrics_df["max_drawdown_pct"].rank(pct=True, ascending=True) * 100  # less negative = higher rank

    metrics_df["composite_score"] = (
        0.30 * r_3y + 0.25 * r_sharpe + 0.20 * r_alpha + 0.15 * r_exp + 0.10 * r_dd
    ).round(2)
    metrics_df = metrics_df.sort_values("composite_score", ascending=False).reset_index(drop=True)
    metrics_df["rank"] = metrics_df.index + 1

    # Export individual D4 reports
    metrics_df[["amfi_code", "scheme_name", "sub_category", "cagr_1yr_pct", "cagr_3yr_pct", "cagr_5yr_pct", "ann_return_pct"]].to_csv(
        PROCESSED_DIR / "cagr_report.csv", index=False
    )
    metrics_df[["amfi_code", "scheme_name", "sub_category", "sharpe_ratio"]].to_csv(
        PROCESSED_DIR / "sharpe_values.csv", index=False
    )
    metrics_df[["amfi_code", "scheme_name", "sub_category", "sortino_ratio"]].to_csv(
        PROCESSED_DIR / "sortino_values.csv", index=False
    )
    metrics_df[["amfi_code", "scheme_name", "sub_category", "alpha_pct", "beta", "tracking_error_pct", "rolling_3m_alpha_latest_pct"]].to_csv(
        PROCESSED_DIR / "alpha_beta.csv", index=False
    )
    metrics_df[["amfi_code", "scheme_name", "sub_category", "max_drawdown_pct", "max_dd_peak_date", "max_dd_trough_date"]].to_csv(
        PROCESSED_DIR / "max_drawdown.csv", index=False
    )
    metrics_df.to_csv(PROCESSED_DIR / "fund_scorecard.csv", index=False)

    logger.info("Exported D4 metrics & fund_scorecard.csv (%d schemes).", len(metrics_df))
    return metrics_df


if __name__ == "__main__":
    df = compute_all_metrics()
    print(df[["rank", "scheme_name", "sub_category", "cagr_3yr_pct", "sharpe_ratio", "alpha_pct", "composite_score"]].head(10).to_string(index=False))
