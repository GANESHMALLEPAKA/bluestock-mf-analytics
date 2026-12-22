-- Bluestock Fintech - Mutual Fund Analytics Platform
-- 10 Analytical SQL Queries for SQLite (bluestock_mf.db)

-- 1. Top 5 Funds by Scheme-Level AUM (Rs. Crore)
SELECT
    p.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.sub_category,
    f.plan,
    p.aum_crore,
    p.return_3yr_pct,
    p.sharpe_ratio
FROM fact_performance p
JOIN dim_fund f ON p.amfi_code = f.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- 2. Average NAV per Month (Sampled across Top 5 Large Cap Direct Funds)
SELECT
    strftime('%Y-%m', n.nav_date) AS year_month,
    f.scheme_name,
    ROUND(AVG(n.nav), 4) AS avg_nav,
    ROUND(MIN(n.nav), 4) AS min_nav,
    ROUND(MAX(n.nav), 4) AS max_nav
FROM fact_nav n
JOIN dim_fund f ON n.amfi_code = f.amfi_code
WHERE f.sub_category = 'Large Cap' AND f.plan = 'Direct'
GROUP BY year_month, f.scheme_name
ORDER BY year_month DESC, f.scheme_name
LIMIT 30;

-- 3. Monthly SIP Inflow & YoY Growth (%)
SELECT
    month,
    sip_inflow_crore,
    active_sip_accounts_crore,
    sip_aum_lakh_crore,
    ROUND(yoy_growth_pct, 2) AS yoy_growth_pct
FROM fact_sip_industry
ORDER BY month DESC
LIMIT 24;

-- 4. Investor Transactions Summary by State (Volume & Total INR)
SELECT
    state,
    COUNT(*) AS tx_count,
    COUNT(DISTINCT investor_id) AS unique_investors,
    SUM(CASE WHEN transaction_type = 'SIP' THEN amount_inr ELSE 0 END) AS total_sip_inr,
    SUM(CASE WHEN transaction_type = 'Lumpsum' THEN amount_inr ELSE 0 END) AS total_lumpsum_inr,
    SUM(CASE WHEN transaction_type = 'Redemption' THEN amount_inr ELSE 0 END) AS total_redemption_inr,
    ROUND(AVG(amount_inr), 2) AS avg_tx_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_sip_inr + total_lumpsum_inr DESC;

-- 5. Low-Cost Funds with Expense Ratio < 1.0%
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    f.sub_category,
    f.plan,
    f.expense_ratio_pct,
    p.return_3yr_pct,
    p.sharpe_ratio,
    p.alpha
FROM dim_fund f
JOIN fact_performance p ON f.amfi_code = p.amfi_code
WHERE f.expense_ratio_pct < 1.0
ORDER BY p.sharpe_ratio DESC;

-- 6. Category-Wise Performance & Risk Summary
SELECT
    f.sub_category,
    COUNT(*) AS num_schemes,
    ROUND(AVG(p.return_1yr_pct), 2) AS avg_1yr_return_pct,
    ROUND(AVG(p.return_3yr_pct), 2) AS avg_3yr_return_pct,
    ROUND(AVG(p.sharpe_ratio), 2) AS avg_sharpe,
    ROUND(AVG(p.std_dev_ann_pct), 2) AS avg_volatility_pct,
    ROUND(AVG(p.max_drawdown_pct), 2) AS avg_max_dd_pct
FROM dim_fund f
JOIN fact_performance p ON f.amfi_code = p.amfi_code
GROUP BY f.sub_category
ORDER BY avg_3yr_return_pct DESC;

-- 7. T30 vs B30 City Tier Investor Behaviour
SELECT
    city_tier,
    transaction_type,
    COUNT(*) AS tx_count,
    COUNT(DISTINCT investor_id) AS unique_investors,
    ROUND(SUM(amount_inr) / 1e7, 2) AS total_amount_crore,
    ROUND(AVG(amount_inr), 2) AS avg_ticket_inr
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, total_amount_crore DESC;

-- 8. Latest AMC AUM Ranking (Lakh Crore & Crore)
SELECT
    fund_house,
    date AS latest_quarter,
    aum_lakh_crore,
    aum_crore,
    num_schemes
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum)
ORDER BY aum_lakh_crore DESC;

-- 9. Top Equity Sectors Across Fund Portfolios
SELECT
    sector,
    COUNT(DISTINCT amfi_code) AS funds_holding,
    ROUND(AVG(weight_pct), 2) AS avg_weight_pct,
    ROUND(SUM(market_value_cr), 2) AS total_market_value_cr
FROM fact_portfolio
GROUP BY sector
ORDER BY total_market_value_cr DESC;

-- 10. Direct vs Regular Plan Comparison (Expense Ratio & 3Y Return)
SELECT
    f.plan,
    COUNT(*) AS scheme_count,
    ROUND(AVG(f.expense_ratio_pct), 2) AS avg_expense_ratio_pct,
    ROUND(AVG(p.return_3yr_pct), 2) AS avg_3yr_return_pct,
    ROUND(AVG(p.alpha), 2) AS avg_alpha,
    ROUND(AVG(p.sharpe_ratio), 2) AS avg_sharpe
FROM dim_fund f
JOIN fact_performance p ON f.amfi_code = p.amfi_code
GROUP BY f.plan;
