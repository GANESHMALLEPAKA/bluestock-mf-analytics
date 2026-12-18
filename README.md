# Bluestock Fintech — Mutual Fund Analytics Platform

End-to-end Data Engineering, ETL Pipeline, Quantitative Risk Analytics, Interactive 4-Page Dashboard, and Automated Reporting for Indian Mutual Funds.

## Project Structure

```text
bluestock_mf_capstone/
├── data/
│   ├── raw/                  # 10 original AMFI/market/investor CSVs + live mfapi.in snapshots
│   ├── processed/            # 10 cleaned CSVs + D4/D6 analytical reports (scorecard, VaR, cohorts)
│   └── db/                   # bluestock_mf.db (SQLite star schema — gitignored, rebuilt via ETL)
├── notebooks/
│   ├── 01_data_ingestion.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_eda_analysis.ipynb
│   ├── 04_performance_analytics.ipynb
│   └── 05_advanced_analytics.ipynb
├── scripts/
│   ├── data_ingestion.py     # Raw CSV inspection & AMFI code validation
│   ├── etl_pipeline.py       # Master ETL (business-day ffill + SQLite star schema loader)
│   ├── live_nav_fetch.py     # mfapi.in live NAV fetcher + Weekday 8 PM cron/Task Scheduler setup (B1)
│   ├── compute_metrics.py    # 252-day CAGR, Sharpe, Sortino, OLS Alpha/Beta, Scorecard (D4)
│   ├── recommender.py        # Risk-appetite fund recommendation engine (D6)
│   ├── portfolio_optimization.py  # 5Y Monte Carlo (B3) & Markowitz Efficient Frontier (B4)
│   ├── weekly_email_report.py     # Automated HTML weekly performance digest (B5)
│   └── run_pipeline.py       # Master end-to-end runner
├── sql/
│   ├── schema.sql            # 11-table Star Schema DDL + indexes
│   ├── queries.sql           # 10 analytical SQL queries
│   └── data_dictionary.md    # Column definitions & unit conventions
├── dashboard/
│   └── app.py                # 4-Page Interactive Streamlit Dashboard (D5 / Bonus B2)
├── reports/
│   ├── figures/              # Exported high-res PNG charts
│   ├── Final_Report.pdf      # Comprehensive capstone report (D7)
│   ├── Presentation.pptx     # 12-slide executive presentation (D7)
│   └── weekly_performance_report.html  # Automated weekly HTML digest (B5)
├── .gitignore
├── requirements.txt
└── README.md
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Full Pipeline (Rebuilds `bluestock_mf.db` & All Metrics)
```bash
python scripts/run_pipeline.py
```
> Note: `*.db` files are excluded from Git via `.gitignore`. Running `etl_pipeline.py` (or `run_pipeline.py`) recreates `data/db/bluestock_mf.db` from `sql/schema.sql` and `data/raw/`.

### 3. Launch the Interactive 4-Page Dashboard (Streamlit — Bonus B2)
```bash
streamlit run dashboard/app.py
```

### 4. Bonus Challenges Implemented
- **B1 — Scheduled Weekday 8 PM Live NAV Fetch**: `python scripts/live_nav_fetch.py` (run `python scripts/live_nav_fetch.py --show-schedule` for `cron` and Windows `schtasks` commands).
- **B2 — Interactive Streamlit Web App**: `dashboard/app.py` with 4 pages and 2–3 interactive slicers per page.
- **B3 — 5-Year Monte Carlo Simulation**: `scripts/portfolio_optimization.py` (`run_monte_carlo`) + Notebook 05 + Dashboard Page 4.
- **B4 — Markowitz Efficient Frontier**: `scripts/portfolio_optimization.py` (`run_markowitz_frontier`) for 5 diverse funds + Dashboard Page 4.
- **B5 — Automated Weekly HTML Email Report**: `python scripts/weekly_email_report.py` (outputs `reports/weekly_performance_report.html`; pass `--send` with `SMTP_HOST`, `SMTP_USER`, `SMTP_PASS`, `EMAIL_TO` env vars to email).
