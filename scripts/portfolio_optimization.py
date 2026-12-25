"""
Bluestock Fintech - Mutual Fund Analytics Platform
Bonus B3 (Monte Carlo 5-Year NAV Projection) & Bonus B4 (Markowitz Efficient Frontier)
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import numpy as np
import pandas as pd
from scipy.optimize import minimize

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
TRADING_DAYS = 252
RF_RATE = 0.065


def run_monte_carlo(
    amfi_code: str,
    years: int = 5,
    n_sims: int = 1000,
    seed: int = 42,
) -> Tuple[pd.DataFrame, np.ndarray]:
    """Simulate 5-year daily NAV paths using Geometric Brownian Motion (GBM)."""
    nav_df = pd.read_csv(PROCESSED_DIR / "clean_nav.csv", dtype={"amfi_code": str})
    sub = nav_df[nav_df["amfi_code"] == str(amfi_code)].sort_values("nav_date")
    if sub.empty:
        raise ValueError(f"AMFI code {amfi_code} not found in clean_nav.csv")

    rets = sub["nav"].pct_change().dropna()
    mu = float(rets.mean())
    sigma = float(rets.std(ddof=1))
    s0 = float(sub["nav"].iloc[-1])

    n_steps = years * TRADING_DAYS
    rng = np.random.default_rng(seed)
    dt = 1.0
    drift = (mu - 0.5 * sigma ** 2) * dt
    shocks = sigma * np.sqrt(dt) * rng.standard_normal((n_steps, n_sims))
    log_returns = drift + shocks

    paths = np.zeros((n_steps + 1, n_sims))
    paths[0, :] = s0
    paths[1:, :] = s0 * np.exp(np.cumsum(log_returns, axis=0))

    summary_df = pd.DataFrame({
        "trading_day": np.arange(n_steps + 1),
        "year": np.arange(n_steps + 1) / TRADING_DAYS,
        "p10_nav": np.percentile(paths, 10, axis=1),
        "p50_median_nav": np.percentile(paths, 50, axis=1),
        "p90_nav": np.percentile(paths, 90, axis=1),
        "mean_nav": paths.mean(axis=1),
    })
    return summary_df, paths


def run_markowitz_frontier(
    amfi_codes: List[str] | None = None,
    n_portfolios: int = 5000,
    seed: int = 42,
) -> dict:
    """Compute Markowitz Efficient Frontier, Max-Sharpe, and Min-Volatility portfolios for 5 funds."""
    scorecard = pd.read_csv(PROCESSED_DIR / "fund_scorecard.csv", dtype={"amfi_code": str})
    nav_df = pd.read_csv(PROCESSED_DIR / "clean_nav.csv", dtype={"amfi_code": str}, parse_dates=["nav_date"])

    if amfi_codes is None:
        # Pick top 5 diverse funds across categories
        selected = (
            scorecard.sort_values("composite_score", ascending=False)
            .drop_duplicates(subset=["sub_category"])
            .head(5)
        )
        amfi_codes = selected["amfi_code"].tolist()

    sub_nav = nav_df[nav_df["amfi_code"].isin(amfi_codes)]
    piv = sub_nav.pivot(index="nav_date", columns="amfi_code", values="nav").sort_index().dropna()
    rets = piv.pct_change().dropna()

    mean_ann = rets.mean() * TRADING_DAYS
    cov_ann = rets.cov() * TRADING_DAYS
    n_assets = len(amfi_codes)

    rng = np.random.default_rng(seed)
    sim_results = np.zeros((n_portfolios, 3 + n_assets))
    for i in range(n_portfolios):
        w = rng.random(n_assets)
        w /= w.sum()
        p_ret = float(np.dot(w, mean_ann))
        p_vol = float(np.sqrt(np.dot(w.T, np.dot(cov_ann, w))))
        p_sharpe = (p_ret - RF_RATE) / p_vol if p_vol > 0 else 0.0
        sim_results[i, 0] = p_ret * 100
        sim_results[i, 1] = p_vol * 100
        sim_results[i, 2] = p_sharpe
        sim_results[i, 3:] = w

    name_map = dict(zip(scorecard["amfi_code"], scorecard["scheme_name"]))
    cols = ["ann_return_pct", "ann_volatility_pct", "sharpe_ratio"] + [name_map.get(c, c) for c in piv.columns]
    sim_df = pd.DataFrame(sim_results, columns=cols)

    # Exact optimisation for Max Sharpe & Min Volatility
    bounds = tuple((0.0, 1.0) for _ in range(n_assets))
    constraints = ({"type": "eq", "fun": lambda w: np.sum(w) - 1.0},)
    init_w = np.ones(n_assets) / n_assets

    def neg_sharpe(w):
        r = np.dot(w, mean_ann)
        v = np.sqrt(np.dot(w.T, np.dot(cov_ann, w)))
        return -(r - RF_RATE) / v if v > 0 else 0.0

    def port_vol(w):
        return np.sqrt(np.dot(w.T, np.dot(cov_ann, w)))

    opt_sharpe = minimize(neg_sharpe, init_w, method="SLSQP", bounds=bounds, constraints=constraints)
    opt_minvol = minimize(port_vol, init_w, method="SLSQP", bounds=bounds, constraints=constraints)

    def summarize_opt(w_opt: np.ndarray) -> dict:
        r = float(np.dot(w_opt, mean_ann)) * 100
        v = float(np.sqrt(np.dot(w_opt.T, np.dot(cov_ann, w_opt)))) * 100
        s = (r / 100 - RF_RATE) / (v / 100) if v > 0 else 0.0
        weights = {name_map.get(c, c): round(float(w) * 100, 2) for c, w in zip(piv.columns, w_opt)}
        return {"return_pct": round(r, 2), "volatility_pct": round(v, 2), "sharpe": round(s, 3), "weights_pct": weights}

    return {
        "simulated_portfolios": sim_df,
        "max_sharpe_portfolio": summarize_opt(opt_sharpe.x),
        "min_vol_portfolio": summarize_opt(opt_minvol.x),
        "codes": list(piv.columns),
    }


if __name__ == "__main__":
    mc_df, _ = run_monte_carlo("119551")
    print("Monte Carlo 5Y projection tail (AMFI 119551):")
    print(mc_df.tail(3).to_string(index=False))
    mk = run_markowitz_frontier()
    print("\nMax Sharpe Portfolio:", mk["max_sharpe_portfolio"])
    print("Min Volatility Portfolio:", mk["min_vol_portfolio"])
