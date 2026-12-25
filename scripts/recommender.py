"""
Bluestock Fintech - Mutual Fund Analytics Platform
Fund Recommendation Engine (Deliverable D6)

Recommends top mutual funds based on investor risk appetite
(Low / Moderate / High / Very High) ranked by Sharpe Ratio and Composite Score.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"

RISK_MAP = {
    "low": ["Low"],
    "moderate": ["Moderate"],
    "high": ["High", "Very High"],
    "very high": ["Very High"],
}


def recommend_funds(risk_appetite: str = "Moderate", top_n: int = 3, plan: str | None = None) -> pd.DataFrame:
    """Return top `top_n` funds by Sharpe Ratio matching `risk_appetite`."""
    scorecard_path = PROCESSED_DIR / "fund_scorecard.csv"
    if not scorecard_path.exists():
        raise FileNotFoundError(f"Run compute_metrics.py first: {scorecard_path}")

    df = pd.read_csv(scorecard_path, dtype={"amfi_code": str})
    allowed_risks = RISK_MAP.get(risk_appetite.strip().lower(), ["Moderate"])
    filtered = df[df["risk_category"].isin(allowed_risks)].copy()

    if plan:
        filtered = filtered[filtered["plan"].str.lower() == plan.strip().lower()]

    if filtered.empty:
        filtered = df.copy()

    filtered = filtered.sort_values(["sharpe_ratio", "composite_score"], ascending=False).head(top_n)
    cols = [
        "amfi_code", "scheme_name", "fund_house", "sub_category", "plan",
        "risk_category", "cagr_3yr_pct", "sharpe_ratio", "alpha_pct",
        "expense_ratio_pct", "max_drawdown_pct", "composite_score",
    ]
    return filtered[cols].reset_index(drop=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bluestock Mutual Fund Recommender")
    parser.add_argument("--risk", default="Moderate", choices=["Low", "Moderate", "High", "Very High"], help="Investor risk appetite")
    parser.add_argument("--top", type=int, default=3, help="Number of funds to recommend")
    parser.add_argument("--plan", default=None, choices=["Direct", "Regular"], help="Optional plan filter")
    args = parser.parse_args()

    recs = recommend_funds(args.risk, top_n=args.top, plan=args.plan)
    print(f"\nTop {args.top} Recommended Funds for Risk Appetite = {args.risk}:")
    print(recs.to_string(index=False))
