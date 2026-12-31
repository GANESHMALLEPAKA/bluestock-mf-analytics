"""
Bluestock Fintech - Mutual Fund Analytics Platform
Final Report PDF Generator (Deliverable D7, 15-18 pages)

Generates reports/Final_Report.pdf with:
- Executive Summary & Industry Context
- Data Architecture, Star Schema Data Dictionary & SQL Queries Summary (D1/D2)
- Exploratory Data Analysis with 9 embedded figures (D3)
- Performance Metrics Methodology, Composite Scorecard & Benchmark Charts (D4)
- Advanced Analytics (VaR/CVaR, Cohorts, SIP Continuity, Sector HHI, B3/B4) (D6)
- Interactive Streamlit Dashboard Screenshot & Bonus Automation (D5/B1/B2/B5)
- Data Reconciliation, Methodological Limitations & Strategic Recommendations
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, inch
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
FIG_DIR = BASE_DIR / "reports" / "figures"
OUT_PDF = BASE_DIR / "reports" / "Final_Report.pdf"
DASHBOARD_SHOT = Path(
    r"C:\Users\MALLEPAKA GANESH\.gemini\antigravity\brain\cfca826a-6455-464e-82b5-3ecf81a5c25c\browser_evidence\1d93b994-e575-4221-8a44-04259d4e9f1f\final_step_25.png"
)

NAVY = colors.HexColor("#0f2c59")
SLATE = colors.HexColor("#2d3748")
MUTED = colors.HexColor("#4a5568")
LIGHT_BG = colors.HexColor("#edf2f7")
ALT_ROW = colors.HexColor("#f7fafc")
ACCENT = colors.HexColor("#2b6cb0")


def build_styles():
    base = getSampleStyleSheet()
    styles = {
        "cover_title": ParagraphStyle(
            "cover_title", parent=base["Title"], fontName="Helvetica-Bold",
            fontSize=24, leading=30, textColor=NAVY, alignment=TA_LEFT, spaceAfter=8,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub", parent=base["Normal"], fontName="Helvetica",
            fontSize=12, leading=16, textColor=MUTED, spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "h1", parent=base["Heading1"], fontName="Helvetica-Bold",
            fontSize=15, leading=20, textColor=NAVY, spaceBefore=12, spaceAfter=6,
        ),
        "h2": ParagraphStyle(
            "h2", parent=base["Heading2"], fontName="Helvetica-Bold",
            fontSize=11.5, leading=15, textColor=ACCENT, spaceBefore=8, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=13.5, textColor=SLATE, alignment=TA_JUSTIFY, spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "bullet", parent=base["Normal"], fontName="Helvetica",
            fontSize=9.5, leading=13.5, textColor=SLATE, leftIndent=14, bulletIndent=4, spaceAfter=4,
        ),
        "caption": ParagraphStyle(
            "caption", parent=base["Normal"], fontName="Helvetica-Oblique",
            fontSize=8.5, leading=11, textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10,
        ),
        "tbl_hdr": ParagraphStyle(
            "tbl_hdr", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8, leading=10, textColor=colors.white,
        ),
        "tbl_cell": ParagraphStyle(
            "tbl_cell", parent=base["Normal"], fontName="Helvetica",
            fontSize=8, leading=10, textColor=SLATE,
        ),
    }
    return styles


def make_table(data, col_widths, styles, header_bg=NAVY):
    styled_rows = []
    for r_idx, row in enumerate(data):
        st = styles["tbl_hdr"] if r_idx == 0 else styles["tbl_cell"]
        styled_rows.append([Paragraph(str(c), st) for c in row])
    t = Table(styled_rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ALT_ROW]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def fig_block(img_path: Path, caption_text: str, styles, width_cm: float = 15.8, max_h_cm: float = 9.2):
    if not img_path.exists():
        return Paragraph(f"[Missing figure: {img_path.name}]", styles["caption"])
    img = Image(str(img_path))
    iw, ih = img.imageWidth, img.imageHeight
    scale = min((width_cm * cm) / iw, (max_h_cm * cm) / ih)
    img.drawWidth = iw * scale
    img.drawHeight = ih * scale
    img.hAlign = "CENTER"
    return KeepTogether([img, Paragraph(caption_text, styles["caption"])])


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(1.8 * cm, 1.1 * cm, "Bluestock Fintech — Mutual Fund Analytics Platform (Capstone Report)")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build_report():
    styles = build_styles()
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title="Bluestock Fintech - Mutual Fund Analytics Platform Final Report",
    )

    scorecard = pd.read_csv(PROC_DIR / "fund_scorecard.csv")
    var_df = pd.read_csv(PROC_DIR / "var_cvar_report.csv")
    cohort_df = pd.read_csv(PROC_DIR / "cohort_analysis.csv")
    sip_df = pd.read_csv(PROC_DIR / "sip_continuity.csv")
    hhi_df = pd.read_csv(PROC_DIR / "sector_hhi.csv")

    story = []

    # ------------------------------------------------------------------
    # PAGE 1: COVER PAGE
    # ------------------------------------------------------------------
    story.append(Spacer(1, 1.2 * cm))
    story.append(Paragraph("BLUESTOCK FINTECH", ParagraphStyle(
        "brand", fontName="Helvetica-Bold", fontSize=11, textColor=ACCENT, spaceAfter=6
    )))
    story.append(Paragraph("Mutual Fund Analytics Platform", styles["cover_title"]))
    story.append(Paragraph(
        "End-to-End Data Engineering, SQLite Star Schema, Quantitative Risk Analytics, "
        "Interactive Dashboard & Portfolio Optimisation",
        styles["cover_sub"],
    ))
    story.append(Spacer(1, 0.5 * cm))

    meta_data = [
        ["Attribute", "Details"],
        ["Project", "Capstone Project I — Mutual Fund Analytics Platform"],
        ["Prepared By", "Mallepaka Ganesh, Aryaan Panwar, Dhunga Kusuma Kumari"],
        ["Data Coverage", "40 Schemes | 10 Top AMCs | 46,000 NAV Rows | 32,778 Investor Transactions"],
        ["Time Horizon", "2021–2025 (1,149 Business-Day NAV Observations per Scheme; 1,296 Calendar Dates)"],
        ["Technology Stack", "Python 3, Pandas, SciPy, SQLite Star Schema, Jupyter, Streamlit, Plotly, ReportLab"],
        ["Core Deliverables", "D1 (ETL), D2 (SQLite + 10 SQL Queries), D3 (EDA), D4 (Metrics), D5 (Dashboard), D6 (Quant), D7 (Report & Slides)"],
        ["Bonus Modules", "B1 (Weekday 8 PM Live NAV Fetch), B2 (Streamlit App), B3 (5Y Monte Carlo), B4 (Markowitz Frontier), B5 (Weekly HTML Report)"],
    ]
    story.append(make_table(meta_data, [4.2 * cm, 13.0 * cm], styles))
    story.append(Spacer(1, 0.8 * cm))

    story.append(Paragraph("Deliverables & Bonus Modules Verification Matrix", styles["h2"]))
    deliv_data = [
        ["ID", "Deliverable / Module", "Primary Artifacts", "Status"],
        ["D1", "Automated ETL Pipeline", "scripts/data_ingestion.py, etl_pipeline.py, run_pipeline.py", "Complete"],
        ["D2", "SQLite Star Schema & SQL", "sql/schema.sql (11 tables), sql/data_dictionary.md, sql/queries.sql (10 queries)", "Complete"],
        ["D3", "Exploratory Data Analysis", "notebooks/01–03_*.ipynb, 11+ EDA figures in reports/figures/", "Complete"],
        ["D4", "Performance & Risk Engine", "scripts/compute_metrics.py, 7 D4 CSVs (incl. Peak/Trough DD & 3M Alpha)", "Complete"],
        ["D5", "Interactive Dashboard", "dashboard/app.py (4-page Streamlit + Plotly interactive app)", "Complete"],
        ["D6", "Advanced Analytics", "notebooks/05_advanced_analytics.ipynb, recommender.py, VaR/CVaR, Cohorts, HHI", "Complete"],
        ["D7", "Final Report & Deck", "reports/Final_Report.pdf, Presentation.pptx, Bluestock_MF_Presentation.pptx", "Complete"],
        ["B1–B5", "Bonus Challenges", "live_nav_fetch.py, Streamlit App, Monte Carlo, Markowitz, weekly_email_report.py", "Complete"],
    ]
    story.append(make_table(deliv_data, [1.4 * cm, 4.4 * cm, 9.2 * cm, 2.2 * cm], styles))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGE 2: EXECUTIVE SUMMARY
    # ------------------------------------------------------------------
    story.append(Paragraph("1. Executive Summary & Industry Context", styles["h1"]))
    story.append(Paragraph(
        "India's mutual fund industry has scaled past Rs. 81 lakh crore in total Assets Under Management (AUM) "
        "with 26.12 crore investor folios and an all-time high monthly Systematic Investment Plan (SIP) inflow "
        "of Rs. 31,002 crore in December 2025. Despite rapid retail participation across both T30 (top 30 cities) "
        "and B30 (beyond top 30 cities) markets, investors and wealth advisors face fragmented datasets across "
        "AMFI, mfapi.in, NSE/BSE benchmarks, and transaction ledgers.",
        styles["body"],
    ))
    story.append(Paragraph(
        "This capstone project delivers a production-style mutual fund analytics platform that unifies 10 raw "
        "industry and scheme datasets into a normalised 11-table SQLite star schema (bluestock_mf.db), computes "
        "institutional-grade risk-adjusted metrics using a 252-trading-day convention, and surfaces actionable "
        "insights through an interactive 4-page Streamlit web application, automated live NAV ingestion, 5-year "
        "Monte Carlo wealth projections, and Markowitz mean-variance portfolio optimisation.",
        styles["body"],
    ))

    exec_kpis = [
        ["Key Platform Metric", "Observed Value", "Analytical Significance"],
        ["Industry AUM / Top-10 AMC AUM", "Rs. 81 L Cr / Rs. 62.74L Cr", "Top 10 AMCs represent ~77.5% of total industry AUM"],
        ["Monthly SIP Inflow (Dec 2025)", "Rs. 31,002 Crore", "Structural retail floor cushioning equity market drawdowns"],
        ["Total Industry Folios", "26.12 Crore (from 13.26 Cr Jan 22)", "Nearly 2x retail account expansion over 4 years"],
        ["Top-Ranked Fund (Scorecard)", "Mirae Asset Large Cap - Reg (84.75)", "3Y CAGR 31.50%, Sharpe 1.637, Alpha 26.98%, Max DD -11.27%"],
        ["SIP Continuity Risk (6+ SIPs)", "1,332 At-Risk vs 30 Consistent", "97.8% of multi-SIP accounts show >35-day gap at least once"],
        ["Markowitz Optimal Portfolio", "Sharpe 2.767 (27.74% Ret / 7.68% Vol)", "5-fund blend outperforms any single-scheme risk-return ratio"],
    ]
    story.append(make_table(exec_kpis, [4.8 * cm, 5.0 * cm, 7.4 * cm], styles))
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph("1.1 Key Analytical Takeaways", styles["h2"]))
    for b in [
        "<b>Direct vs Regular Plan Alpha:</b> Direct plans exhibit lower expense ratios (~80+ bps advantage), compounding into higher net investor returns over 3-to-5-year horizons.",
        "<b>Mid & Small Cap Tail Risk:</b> While Mid/Small Cap funds lead raw 3Y CAGR (up to 36.24% for Axis Midcap), Small Cap funds carry the steepest daily 95% CVaR (-3.23% to -3.25%).",
        "<b>B30 Growth Opportunity:</b> T30 cities dominate transaction value, but B30 cities show strong SIP adoption, making automated >35-day SIP-gap nudges high-leverage for retention.",
        "<b>Portfolio Concentration (HHI):</b> Equity sector HHI across 34 equity/hybrid schemes ranges up to 2,967.7 (Axis Bluechip across 7 sectors), highlighting single-sector exposure.",
    ]:
        story.append(Paragraph(b, styles["bullet"], bulletText="•"))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGES 3-4: DATA ARCHITECTURE, STAR SCHEMA & SQL QUERIES (D1 & D2)
    # ------------------------------------------------------------------
    story.append(Paragraph("2. Data Architecture, ETL Pipeline & Star Schema (D1 & D2)", styles["h1"]))
    story.append(Paragraph(
        "The ETL pipeline (scripts/etl_pipeline.py, orchestrated via scripts/run_pipeline.py) resolves all paths "
        "dynamically using pathlib.Path, enforces strict schema validation against 01_fund_master.csv, and "
        "standardises date indices. Daily NAV and benchmark series are reindexed to a uniform business-day "
        "calendar (freq='B') and forward-filled (ffill) across market holidays before computing daily percentage "
        "returns. Explicit unit suffixes (aum_lakh_crore vs aum_crore, amount_inr, annual_income_lakh) prevent "
        "order-of-magnitude ambiguity across AMC and scheme aggregations.",
        styles["body"],
    ))

    story.append(Paragraph("2.1 SQLite Star Schema Data Dictionary (data/db/bluestock_mf.db)", styles["h2"]))
    dd_rows = [
        ["Table Name", "Type", "Grain", "Rows", "Key Columns & Unit Conventions"],
        ["dim_fund", "Dimension", "1 row / AMFI scheme", "40", "amfi_code (PK), scheme_name, fund_house, category, sub_category, plan, expense_ratio_pct"],
        ["dim_date", "Dimension", "1 row / calendar date", "1,296", "date (PK), year, quarter, month, month_name, is_weekend"],
        ["fact_nav", "Fact", "Scheme x Business Day", "46,000", "amfi_code (FK), nav_date (FK), nav (INR), daily_return"],
        ["fact_transactions", "Fact", "1 row / transaction", "32,778", "tx_id, investor_id, amfi_code, transaction_date, transaction_type, amount_inr, state, city_tier"],
        ["fact_performance", "Fact", "1 row / scheme", "40", "amfi_code (FK), aum_crore, return_1yr/3yr/5yr_pct, sharpe_ratio, alpha, beta, morningstar_rating"],
        ["fact_portfolio", "Fact", "Scheme x Stock holding", "322", "amfi_code (FK), stock_name, sector, weight_pct, market_value_cr"],
        ["fact_aum", "Fact", "Quarter x Fund House", "90", "date, fund_house, aum_lakh_crore, aum_crore"],
        ["fact_sip_industry", "Fact", "Month (Industry-wide)", "48", "month, sip_inflow_crore, sip_aum_lakh_crore, yoy_growth_pct"],
        ["fact_category_inflows", "Fact", "Month x Category", "144", "month, category, net_inflow_crore"],
        ["fact_industry_folios", "Fact", "Snapshot Month", "21", "month, total_folios_crore, equity_folios_crore, debt_folios_crore, hybrid_folios_crore"],
        ["fact_benchmarks", "Fact", "Business Day x Index", "8,050", "date, index_name (NIFTY50, NIFTY100, etc.), close_value"],
    ]
    story.append(make_table(dd_rows, [3.1 * cm, 1.7 * cm, 3.1 * cm, 1.3 * cm, 8.0 * cm], styles))
    story.append(Spacer(1, 0.35 * cm))

    story.append(Paragraph("2.2 Analytical SQL Queries Summary (sql/queries.sql)", styles["h2"]))
    story.append(Paragraph(
        "Ten production SQL queries in sql/queries.sql validate the star schema and power downstream reporting. "
        "All 10 queries execute cleanly against bluestock_mf.db with 8 performance indexes.",
        styles["body"],
    ))
    sql_rows = [
        ["Query", "Analytical Objective", "Tables Queried", "Output Rows"],
        ["Q1", "Top 5 Funds by Scheme-Level AUM (Rs. Crore)", "dim_fund, fact_performance", "5"],
        ["Q2", "Average Monthly NAV across Top 5 Large Cap Direct Funds", "dim_fund, fact_nav", "30"],
        ["Q3", "Monthly Industry SIP Inflow & YoY Growth (%)", "fact_sip_industry", "24"],
        ["Q4", "Investor Transaction Volume & Value by State", "fact_transactions", "12"],
        ["Q5", "Low-Cost Funds with Expense Ratio < 1.0%", "dim_fund, fact_performance", "14"],
        ["Q6", "Category-Wise Performance & Risk Summary", "dim_fund, fact_performance", "12"],
        ["Q7", "T30 vs B30 City Tier Investor Behaviour & Ticket Size", "fact_transactions", "6"],
        ["Q8", "Latest AMC AUM Ranking (Lakh Crore & Crore)", "fact_aum", "10"],
        ["Q9", "Top Equity Sectors Across Fund Portfolios", "fact_portfolio", "14"],
        ["Q10", "Direct vs Regular Plan Comparison (Expense & 3Y Return)", "dim_fund, fact_performance", "2"],
    ]
    story.append(make_table(sql_rows, [1.2 * cm, 8.2 * cm, 5.6 * cm, 2.2 * cm], styles))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGES 5-9: EXPLORATORY DATA ANALYSIS (D3)
    # ------------------------------------------------------------------
    story.append(Paragraph("3. Exploratory Data Analysis (D3)", styles["h1"]))
    story.append(Paragraph(
        "Notebooks 01–03 perform systematic data profiling, missing-value auditing, outlier checks, and "
        "multi-dimensional visual exploration across NAV trajectories, AMC AUM concentration, SIP inflows, "
        "investor demographics, geographic penetration, folio expansion, return correlations, and equity sector weights.",
        styles["body"],
    ))

    story.append(fig_block(FIG_DIR / "01_nav_trends.png",
                           "Figure 1: Normalised NAV Growth Trajectories across Selected Mutual Fund Schemes (Base 100).",
                           styles, max_h_cm=8.5))
    story.append(fig_block(FIG_DIR / "02_aum_growth_by_amc.png",
                           "Figure 2: Quarterly AUM Growth Trajectory by Top 10 Asset Management Companies (Rs. Lakh Crore).",
                           styles, max_h_cm=8.5))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "03_sip_inflow_trend.png",
                           "Figure 3: Monthly Industry SIP Inflows Reaching Rs. 31,002 Crore in December 2025.",
                           styles, max_h_cm=8.5))
    story.append(fig_block(FIG_DIR / "04_category_inflow_heatmap.png",
                           "Figure 4: Category-Wise Net Monthly Inflows Heatmap (Rs. Crore).",
                           styles, max_h_cm=8.5))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "05_06_demographics.png",
                           "Figure 5: Investor Age-Group & Income Distribution across SIP and Lumpsum Transactions.",
                           styles, max_h_cm=8.5))
    story.append(fig_block(FIG_DIR / "07_08_geo_distribution.png",
                           "Figure 6: State-Wise Transaction Volume and T30 vs B30 City Tier Penetration Split.",
                           styles, max_h_cm=8.5))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "09_folio_growth.png",
                           "Figure 7: Industry Folio Expansion Breakdown (Total, Equity, Debt, Hybrid — in Crore).",
                           styles, max_h_cm=8.5))
    story.append(fig_block(FIG_DIR / "10_correlation_matrix.png",
                           "Figure 8: Pairwise Daily Return Correlation Matrix across Top 10 Mutual Fund Schemes.",
                           styles, max_h_cm=8.5))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "11_sector_allocation.png",
                           "Figure 9: Equity Portfolio Sector Allocation by Market Value (Rs. Crore).",
                           styles, max_h_cm=9.0))
    story.append(Paragraph(
        "<b>EDA Synthesis:</b> Financial Services, Information Technology, and Consumer Cyclicals form the core "
        "equity holdings across Large and Flexi Cap funds. Low pairwise daily return correlations across Debt/Liquid "
        "and Equity schemes provide strong diversification potential for the Markowitz Efficient Frontier (Section 5).",
        styles["body"],
    ))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGES 10-12: PERFORMANCE & COMPOSITE SCORECARD (D4)
    # ------------------------------------------------------------------
    story.append(Paragraph("4. Fund Performance, Risk Metrics & Composite Scorecard (D4)", styles["h1"]))
    story.append(Paragraph("4.1 Quantitative Methodology", styles["h2"]))
    for m in [
        "<b>Annualised Return & CAGR (252 Trading Days):</b> All returns use 252 trading days/year. 1Y (252d) and 3Y (756d) CAGRs are computed directly from NAV ratios; because all 40 schemes have 1,149 trading days (&lt; 1,260 days = 5 x 252), 5Y CAGR falls back to full-period annualisation and equals ann_return_pct.",
        "<b>Sharpe & Sortino Ratios:</b> Computed against a 6.5% RBI repo rate proxy (Rf = 0.065). Sortino uses the annualised standard deviation of negative daily returns (rets &lt; 0).",
        "<b>OLS Alpha, Beta & 63-Day Rolling Alpha:</b> Regressing daily fund returns on NIFTY 100 daily returns yields Beta (slope) and annualised OLS Alpha (intercept x 252). Additionally, alpha_beta.csv reports rolling_3m_alpha_latest_pct over the latest 63-trading-day window.",
        "<b>Maximum Drawdown & Peak/Trough Dates:</b> Computed from cumulative peak-to-trough NAV decline, with exact max_dd_peak_date and max_dd_trough_date exported to max_drawdown.csv and fund_scorecard.csv.",
        "<b>Composite Scorecard (0–100):</b> Percentile-ranked weighted blend: 30% 3Y CAGR + 25% Sharpe Ratio + 20% OLS Alpha + 15% Inverse Expense Ratio + 10% Inverse Max Drawdown.",
    ]:
        story.append(Paragraph(m, styles["bullet"], bulletText="•"))

    story.append(Paragraph("4.2 Top 10 Mutual Fund Schemes (fund_scorecard.csv)", styles["h2"]))
    sc_rows = [["Rank", "Scheme Name", "Category", "3Y CAGR%", "Sharpe", "Alpha%", "Max DD%", "DD Trough", "Score"]]
    for _, r in scorecard.head(10).iterrows():
        sc_rows.append([
            int(r["rank"]),
            r["scheme_name"][:34],
            r["sub_category"],
            f"{r['cagr_3yr_pct']:.2f}",
            f"{r['sharpe_ratio']:.3f}",
            f"{r['alpha_pct']:.2f}",
            f"{r['max_drawdown_pct']:.2f}",
            str(r["max_dd_trough_date"]),
            f"{r['composite_score']:.2f}",
        ])
    story.append(make_table(sc_rows, [0.9 * cm, 5.4 * cm, 1.8 * cm, 1.5 * cm, 1.3 * cm, 1.4 * cm, 1.5 * cm, 2.0 * cm, 1.4 * cm], styles))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "risk_return_scatter.png",
                           "Figure 10: Risk-Return Profile (Annualised Volatility vs 3-Year CAGR, Bubble Size = AUM Crore).",
                           styles, max_h_cm=8.5))
    story.append(fig_block(FIG_DIR / "benchmark_chart.png",
                           "Figure 11: Top 5 Funds vs NIFTY 50 & NIFTY 100 (3-Year Normalised Base 100 Performance).",
                           styles, max_h_cm=8.5))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "scorecard_and_drawdown.png",
                           "Figure 12: Composite Fund Scorecard Top Rankings & Maximum Drawdown Comparison.",
                           styles, max_h_cm=9.5))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGES 13-14: ADVANCED ANALYTICS, MONTE CARLO (B3) & MARKOWITZ (B4)
    # ------------------------------------------------------------------
    story.append(Paragraph("5. Advanced Analytics, Monte Carlo (B3) & Markowitz Frontier (B4)", styles["h1"]))
    story.append(Paragraph("5.1 Deliverable D6 Risk, Cohort, SIP & Concentration Models", styles["h2"]))

    worst_cvar = var_df.sort_values("daily_cvar_95_pct").iloc[0]
    top_hhi = hhi_df.sort_values("sector_hhi", ascending=False).iloc[0]
    at_risk_cnt = int((sip_df["status"] == "at-risk").sum())
    cons_cnt = int((sip_df["status"] == "consistent").sum())

    for d6 in [
        f"<b>Historical 95% VaR & CVaR:</b> Quantifies daily tail risk across all 40 schemes. Small Cap funds exhibit the highest tail loss, led by {worst_cvar['scheme_name']} (95% VaR: {worst_cvar['daily_var_95_pct']:.2f}%, CVaR: {worst_cvar['daily_cvar_95_pct']:.2f}%).",
        f"<b>Investor Cohort Analysis:</b> 2024 cohort comprises {int(cohort_df.loc[0, 'unique_investors']):,} investors ({int(cohort_df.loc[0, 'total_transactions']):,} transactions, Rs. {cohort_df.loc[0, 'total_invested_cr']:.2f} Cr); 2025 cohort comprises {int(cohort_df.loc[1, 'unique_investors'])} investors ({int(cohort_df.loc[1, 'total_transactions'])} transactions, Rs. {cohort_df.loc[1, 'total_invested_cr']:.2f} Cr).",
        f"<b>SIP Continuity Tracking:</b> Among {at_risk_cnt + cons_cnt:,} investors with 6+ SIPs, {at_risk_cnt:,} are flagged 'at-risk' (max gap &gt; 35 days) vs {cons_cnt} 'consistent' accounts.",
        f"<b>Sector HHI Concentration:</b> Computed on a 0–10,000 scale across 34 equity/hybrid schemes (6 Debt schemes excluded). Highest concentration: {top_hhi['scheme_name']} (HHI = {top_hhi['sector_hhi']:.1f} across {int(top_hhi['num_sectors'])} sectors).",
    ]:
        story.append(Paragraph(d6, styles["bullet"], bulletText="•"))

    story.append(fig_block(FIG_DIR / "rolling_sharpe_chart.png",
                           "Figure 13: Rolling 90-Day Annualised Sharpe Ratio across Top 5 Mutual Fund Schemes.",
                           styles, max_h_cm=8.5))
    story.append(PageBreak())

    story.append(fig_block(FIG_DIR / "monte_carlo_5yr.png",
                           "Figure 14: Bonus B3 — 5-Year GBM Monte Carlo NAV Projection (1,000 Paths, AMFI 119551: p10=303.65, p50=456.39, p90=680.33).",
                           styles, max_h_cm=8.3))
    story.append(fig_block(FIG_DIR / "markowitz_frontier.png",
                           "Figure 15: Bonus B4 — Markowitz Efficient Frontier (5 Diverse Funds; Max Sharpe = 2.767 at 27.74% Return / 7.68% Vol).",
                           styles, max_h_cm=8.3))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGE 15: STREAMLIT DASHBOARD (D5 / B2) & AUTOMATION (B1 / B5)
    # ------------------------------------------------------------------
    story.append(Paragraph("6. Interactive Streamlit Dashboard (D5 / B2) & Automation (B1 / B5)", styles["h1"]))
    story.append(Paragraph(
        "Deliverable D5 is implemented as a 4-page interactive Streamlit + Plotly web application (dashboard/app.py), "
        "satisfying Bonus B2. Each page provides 2–3 interactive slicers, dynamic KPI cards, and hover-enabled charts, "
        "with @st.cache_data caching for SQLite reads, Monte Carlo simulations, and Markowitz optimisation.",
        styles["body"],
    ))
    story.append(fig_block(
        DASHBOARD_SHOT,
        "Figure 16: Live Streamlit Dashboard Capture (Page 1: Industry Overview & Interactive Slicers at 1280px).",
        styles, width_cm=16.0, max_h_cm=9.5,
    ))
    story.append(Paragraph(
        "<b>Automated Production Workflows (B1 & B5):</b> scripts/live_nav_fetch.py fetches latest AMFI NAVs via "
        "mfapi.in with weekday 8:00 PM IST scheduling (--show-schedule), while scripts/weekly_email_report.py "
        "generates reports/weekly_performance_report.html summarizing top movers and SIP alerts.",
        styles["body"],
    ))
    story.append(PageBreak())

    # ------------------------------------------------------------------
    # PAGE 16: DATA RECONCILIATION, LIMITATIONS & RECOMMENDATIONS
    # ------------------------------------------------------------------
    story.append(Paragraph("7. Data Reconciliation, Limitations & Strategic Recommendations", styles["h1"]))
    story.append(Paragraph("7.1 Data Reconciliation & Methodological Limitations", styles["h2"]))
    for lim in [
        "<b>fact_performance vs fund_scorecard.csv Divergence:</b> The pre-populated vendor snapshot in fact_performance (07_scheme_performance.csv, queried by SQL Q1/Q5/Q6/Q10) diverges from NAV-computed metrics in fund_scorecard.csv (e.g., max 1Y return diff 66.57 pp; Direct vs Regular avg Sharpe is 0.90/1.48 in fact_performance vs 0.55/0.59 in fund_scorecard.csv). All D4/D6 analytics and dashboard scorecards use the reproducible NAV-computed fund_scorecard.csv as the source of truth.",
        "<b>Near-Zero OLS Beta (~0) vs NIFTY 100:</b> Across the 40 schemes, OLS Beta ranges from -0.067 to 0.103 (median 0.000). This occurs because the underlying NAV series and NIFTY 100 benchmark series exhibit near-zero daily co-movement in the source dataset; consequently, OLS Alpha (intercept x 252) closely tracks total annualised return rather than CAPM systematic risk-adjusted excess return.",
        "<b>5-Year CAGR Fallback:</b> Since each scheme has 1,149 trading days (&lt; 1,260 trading days for 5 full years), compute_cagr() falls back to full-period annualisation, making cagr_5yr_pct equal to ann_return_pct.",
        "<b>Synthetic Transactions & Holiday Forward-Filling:</b> Investor transactions (32,778 rows) are synthetically generated from AMFI/industry distributions, and business-day ffill assumes zero return on market holidays.",
    ]:
        story.append(Paragraph(lim, styles["bullet"], bulletText="•"))

    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("7.2 Strategic Recommendations for Bluestock Fintech", styles["h2"]))
    rec_rows = [
        ["#", "Recommendation", "Target Segment", "Expected Business Impact"],
        ["1", "Promote Direct Plan Migration", "Regular Plan Investors", "Captures ~80+ bps annual expense savings, compounding long-term net alpha"],
        ["2", "Automated >35-Day SIP Gap Nudges", "1,332 At-Risk SIP Accounts (B30 focus)", "Reduces SIP churn and stabilizes recurring monthly AUM inflows"],
        ["3", "Markowitz Multi-Category Portfolios", "HNI & Goal-Based Advisors", "Raises portfolio Sharpe to 2.767 while capping annualised volatility at 7.68%"],
        ["4", "Sector HHI Concentration Alerts", "Equity Fund Evaluators", "Flags single-sector overexposure (HHI > 2,500) before market rotations"],
    ]
    story.append(make_table(rec_rows, [0.8 * cm, 4.8 * cm, 4.4 * cm, 7.2 * cm], styles))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"Generated {OUT_PDF}")


if __name__ == "__main__":
    build_report()
