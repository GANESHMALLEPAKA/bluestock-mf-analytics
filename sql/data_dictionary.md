# Bluestock Mutual Fund Analytics — Data Dictionary

## Star Schema Overview (`bluestock_mf.db`)

| Table | Type | Grain | Rows |
|---|---|---|---|
| `dim_fund` | Dimension | 1 row per AMFI scheme | 40 |
| `dim_date` | Dimension | 1 row per calendar date in dataset | 1,296 |
| `fact_nav` | Fact | Scheme × Business Day | 46,000 |
| `fact_transactions` | Fact | 1 row per investor transaction | 32,778 |
| `fact_performance` | Fact | 1 row per scheme (latest snapshot) | 40 |
| `fact_portfolio` | Fact | Scheme × Stock holding | 322 |
| `fact_aum` | Fact | Quarter × Fund House | 90 |
| `fact_sip_industry` | Fact | Month (Industry-wide) | 48 |
| `fact_category_inflows` | Fact | Month × Category | 144 |
| `fact_industry_folios` | Fact | Snapshot Month (Industry-wide) | 21 |
| `fact_benchmarks` | Fact | Business Day × Index | 8,050 |

## Key Unit Conventions
- **`aum_lakh_crore`** (`fact_aum`, `fact_sip_industry`): AMC-level or Industry-level AUM in **Rs. Lakh Crore** (1 Lakh Crore = 100,000 Crore).
- **`aum_crore`** (`fact_aum`, `fact_performance`): Scheme-level or AMC-level AUM in **Rs. Crore**.
- **`sip_inflow_crore`**, **`net_inflow_crore`**, **`market_value_cr`**: Values in **Rs. Crore**.
- **`amount_inr`**, **`current_price_inr`**: Values in **Indian Rupees (INR)**.
- **`annual_income_lakh`**: Investor annual income in **Rs. Lakh**.
- **`expense_ratio_pct`**, **`return_*_pct`**, **`std_dev_ann_pct`**, **`max_drawdown_pct`**: Percentages (e.g., `1.54` = `1.54%`).
