# Power BI Desktop Build Guide (`bluestock_mf_dashboard.pbix`)

All cleaned, model-ready CSVs are already prepared in `data/processed/`. Importing the CSVs directly (instead of SQLite ODBC) requires zero driver setup.

---

## 1. Load Data (`Home → Get Data → Text/CSV`)
Import these files from `bluestock_mf_capstone/data/processed/`:
1. `clean_fund_master.csv`
2. `clean_nav.csv`
3. `clean_transactions.csv`
4. `clean_aum_by_fund_house.csv`
5. `clean_monthly_sip_inflows.csv`
6. `clean_category_inflows.csv`
7. `clean_industry_folio_count.csv`
8. `clean_benchmark_indices.csv`
9. `fund_scorecard.csv`
10. `clean_portfolio_holdings.csv`

> In **Transform Data (Power Query)**, confirm `amfi_code` is **Text** in all tables and date columns (`date`, `nav_date`, `transaction_date`) are **Date**.

---

## 2. Create Relationships (`Model View`)
Link `clean_fund_master[amfi_code]` (**One**) to (**Many**):
- `clean_nav[amfi_code]`
- `clean_transactions[amfi_code]`
- `fund_scorecard[amfi_code]`
- `clean_portfolio_holdings[amfi_code]`

---

## 3. Copy-Paste DAX Measures (`Home → New Measure`)
```dax
Total AMC AUM (L Cr) =
VAR MaxDate = MAX(clean_aum_by_fund_house[date])
RETURN CALCULATE(SUM(clean_aum_by_fund_house[aum_lakh_crore]), clean_aum_by_fund_house[date] = MaxDate)

Latest Monthly SIP (Cr) =
VAR MaxMonth = MAX(clean_monthly_sip_inflows[month])
RETURN CALCULATE(SUM(clean_monthly_sip_inflows[sip_inflow_crore]), clean_monthly_sip_inflows[month] = MaxMonth)

Total Folios (Cr) =
VAR MaxMonth = MAX(clean_industry_folio_count[month])
RETURN CALCULATE(MAX(clean_industry_folio_count[total_folios_crore]), clean_industry_folio_count[month] = MaxMonth)

Total Tx Volume (Cr) = DIVIDE(SUM(clean_transactions[amount_inr]), 10000000, 0)

Avg SIP Ticket (INR) = CALCULATE(AVERAGE(clean_transactions[amount_inr]), clean_transactions[transaction_type] = "SIP")
```

---

## 4. Build the 4 Report Pages (2+ Slicers per Page)

### Page 1 — Industry Overview
- **Slicers (2)**: `clean_aum_by_fund_house[date].[Year]`, `clean_aum_by_fund_house[fund_house]`
- **4 KPI Cards**: `Total AMC AUM (L Cr)`, `Latest Monthly SIP (Cr)`, `Total Folios (Cr)`, `COUNTROWS(clean_fund_master)` (`40` Schemes)
- **Line Chart**: X = `clean_aum_by_fund_house[date]`, Y = `aum_lakh_crore`, Legend = `fund_house`
- **Clustered Bar Chart**: Y = `fund_house`, X = `Total AMC AUM (L Cr)`
- **Area Chart**: X = `clean_industry_folio_count[month]`, Y = `equity_folios_crore`, `debt_folios_crore`, `hybrid_folios_crore`

### Page 2 — Fund Performance
- **Slicers (3)**: `clean_fund_master[fund_house]`, `clean_fund_master[sub_category]`, `clean_fund_master[plan]`
- **Scatter Chart**: X = `fund_scorecard[ann_volatility_pct]`, Y = `fund_scorecard[cagr_3yr_pct]`, Size = `aum_crore`, Legend = `sub_category`, Values = `scheme_name`
- **Table**: `rank`, `scheme_name`, `sub_category`, `plan`, `cagr_3yr_pct`, `sharpe_ratio`, `alpha_pct`, `max_drawdown_pct`, `composite_score` (enable Drill-through on `scheme_name`)
- **Line Chart**: X = `clean_nav[nav_date]`, Y = Average `nav`, Legend = `clean_fund_master[scheme_name]`

### Page 3 — Investor Analytics
- **Slicers (3)**: `clean_transactions[state]`, `clean_transactions[age_group]`, `clean_transactions[city_tier]`
- **Clustered Bar Chart**: Y = `state`, X = `Total Tx Volume (Cr)`
- **Donut Chart**: Legend = `transaction_type`, Values = `Total Tx Volume (Cr)`
- **Clustered Column Chart**: X = `age_group`, Y = `Avg SIP Ticket (INR)`
- **Line Chart**: X = `transaction_date` (Month), Y = Count of `investor_id`, Legend = `transaction_type`

### Page 4 — SIP & Market Trends
- **Slicers (2)**: `clean_category_inflows[month]`, `clean_category_inflows[category]`
- **Line & Clustered Column Chart**: X = `clean_monthly_sip_inflows[month]`, Column Y = `sip_inflow_crore`, Line Y = `yoy_growth_pct`
- **Matrix (Heatmap)**: Rows = `clean_category_inflows[category]`, Columns = `month`, Values = `net_inflow_crore` → Format Cell Elements → Background Color (Red-Yellow-Green)
- **Clustered Bar Chart**: Y = `category`, X = Sum of `net_inflow_crore` (Top N = 5)

---

## 5. Save & Export
1. Save as `bluestock_mf_capstone/dashboard/bluestock_mf_dashboard.pbix`
2. `File → Export → Export to PDF` → save as `bluestock_mf_capstone/dashboard/Dashboard.pdf`
3. Export/screenshot each of the 4 pages as PNG for your final submission.
