-- Bluestock Fintech - Mutual Fund Analytics Platform
-- Star Schema DDL for SQLite (bluestock_mf.db)

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_portfolio;
DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_sip_industry;
DROP TABLE IF EXISTS fact_category_inflows;
DROP TABLE IF EXISTS fact_industry_folios;
DROP TABLE IF EXISTS fact_benchmarks;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

CREATE TABLE dim_fund (
    amfi_code          TEXT PRIMARY KEY,
    fund_house         TEXT NOT NULL,
    scheme_name        TEXT NOT NULL,
    category           TEXT NOT NULL,
    sub_category       TEXT NOT NULL,
    plan               TEXT NOT NULL,
    launch_date        DATE,
    benchmark          TEXT,
    expense_ratio_pct  REAL,
    exit_load_pct      REAL,
    min_sip_amount     REAL,
    min_lumpsum_amount REAL,
    fund_manager       TEXT,
    risk_category      TEXT,
    sebi_category_code TEXT
);

CREATE TABLE dim_date (
    date_id     INTEGER PRIMARY KEY,
    date        DATE NOT NULL UNIQUE,
    year        INTEGER NOT NULL,
    month       INTEGER NOT NULL,
    quarter     INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekday  INTEGER NOT NULL
);

CREATE TABLE fact_nav (
    amfi_code        TEXT NOT NULL,
    nav_date         DATE NOT NULL,
    nav              REAL NOT NULL CHECK (nav > 0),
    daily_return_pct REAL,
    PRIMARY KEY (amfi_code, nav_date),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

CREATE TABLE fact_transactions (
    tx_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    investor_id        TEXT NOT NULL,
    transaction_date   DATE NOT NULL,
    amfi_code          TEXT NOT NULL,
    transaction_type   TEXT NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr         REAL NOT NULL CHECK (amount_inr > 0),
    state              TEXT,
    city               TEXT,
    city_tier          TEXT,
    age_group          TEXT,
    gender             TEXT,
    annual_income_lakh REAL,
    payment_mode       TEXT,
    kyc_status         TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

CREATE TABLE fact_performance (
    amfi_code          TEXT PRIMARY KEY,
    as_of_date         DATE NOT NULL,
    scheme_name        TEXT,
    fund_house         TEXT,
    category           TEXT,
    plan               TEXT,
    return_1yr_pct     REAL,
    return_3yr_pct     REAL,
    return_5yr_pct     REAL,
    benchmark_3yr_pct  REAL,
    alpha              REAL,
    beta               REAL,
    sharpe_ratio       REAL,
    sortino_ratio      REAL,
    std_dev_ann_pct    REAL,
    max_drawdown_pct   REAL,
    aum_crore          REAL,
    expense_ratio_pct  REAL,
    morningstar_rating INTEGER,
    risk_grade         TEXT,
    is_negative_sharpe INTEGER,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

CREATE TABLE fact_portfolio (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code         TEXT NOT NULL,
    stock_symbol      TEXT NOT NULL,
    stock_name        TEXT,
    sector            TEXT,
    weight_pct        REAL,
    market_value_cr   REAL,
    current_price_inr REAL,
    portfolio_date    DATE,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code)
);

CREATE TABLE fact_aum (
    date           DATE NOT NULL,
    fund_house     TEXT NOT NULL,
    aum_lakh_crore REAL NOT NULL,
    aum_crore      REAL NOT NULL,
    num_schemes    INTEGER,
    PRIMARY KEY (date, fund_house)
);

CREATE TABLE fact_sip_industry (
    month                     TEXT PRIMARY KEY,
    sip_inflow_crore          REAL NOT NULL,
    active_sip_accounts_crore REAL,
    new_sip_accounts_lakh     REAL,
    sip_aum_lakh_crore        REAL,
    yoy_growth_pct            REAL
);

CREATE TABLE fact_category_inflows (
    month            TEXT NOT NULL,
    category         TEXT NOT NULL,
    net_inflow_crore REAL NOT NULL,
    PRIMARY KEY (month, category)
);

CREATE TABLE fact_industry_folios (
    month               TEXT PRIMARY KEY,
    total_folios_crore  REAL NOT NULL,
    equity_folios_crore REAL,
    debt_folios_crore   REAL,
    hybrid_folios_crore REAL,
    others_folios_crore REAL
);

CREATE TABLE fact_benchmarks (
    date             DATE NOT NULL,
    index_name       TEXT NOT NULL,
    close_value      REAL NOT NULL,
    daily_return_pct REAL,
    PRIMARY KEY (date, index_name)
);

-- Indexes for fast analytical queries
CREATE INDEX idx_fact_nav_date ON fact_nav(nav_date);
CREATE INDEX idx_fact_nav_amfi ON fact_nav(amfi_code);
CREATE INDEX idx_fact_tx_amfi ON fact_transactions(amfi_code);
CREATE INDEX idx_fact_tx_date ON fact_transactions(transaction_date);
CREATE INDEX idx_fact_tx_state ON fact_transactions(state);
CREATE INDEX idx_fact_tx_investor ON fact_transactions(investor_id);
CREATE INDEX idx_fact_portfolio_amfi ON fact_portfolio(amfi_code);
CREATE INDEX idx_fact_benchmarks_name ON fact_benchmarks(index_name);
