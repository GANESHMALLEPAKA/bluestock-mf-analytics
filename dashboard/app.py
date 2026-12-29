"""
Bluestock Fintech - Mutual Fund Analytics Platform
Interactive 4-Page Streamlit Dashboard (Deliverable D5 / Bonus B2)

Run:
  streamlit run dashboard/app.py
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "db" / "bluestock_mf.db"
PROC_DIR = BASE_DIR / "data" / "processed"
sys.path.insert(0, str(BASE_DIR / "scripts"))

from portfolio_optimization import run_markowitz_frontier, run_monte_carlo
from recommender import recommend_funds

st.set_page_config(
    page_title="Bluestock MF Analytics",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Bluestock Fintech dark theme & component styling
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.05rem;
        font-weight: 800;
        background: linear-gradient(90deg, #60A5FA 0%, #3B82F6 48%, #38BDF8 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.025em;
        margin-bottom: 0.3rem;
        line-height: 1.2;
    }
    .pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-bottom: 0.45rem;
    }
    .pill-badge {
        display: inline-block;
        background: rgba(59, 130, 246, 0.14);
        border: 1px solid rgba(59, 130, 246, 0.36);
        color: #93C5FD;
        border-radius: 999px;
        padding: 0.16rem 0.68rem;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.02em;
    }
    .sub-header {
        font-size: 0.95rem;
        color: #94A3B8;
        margin-bottom: 1.15rem;
    }
    .section-header {
        font-size: 1.1rem;
        font-weight: 700;
        color: #F1F5F9;
        border-bottom: 1px solid rgba(59, 130, 246, 0.28);
        padding-bottom: 0.4rem;
        margin: 1.25rem 0 0.85rem 0;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .section-tag {
        font-size: 0.72rem;
        font-weight: 600;
        color: #60A5FA;
        background: rgba(59, 130, 246, 0.12);
        border: 1px solid rgba(59, 130, 246, 0.25);
        border-radius: 6px;
        padding: 0.12rem 0.5rem;
    }
    div[data-testid="stHorizontalBlock"] {
        align-items: stretch !important;
    }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(17, 24, 39, 0.92) 0%, rgba(30, 41, 59, 0.70) 100%);
        border: 1px solid rgba(59, 130, 246, 0.24);
        border-left: 4px solid #3B82F6;
        border-radius: 12px;
        padding: 14px 18px;
        min-height: 128px !important;
        height: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: space-between !important;
        box-sizing: border-box !important;
        box-shadow: 0 4px 14px rgba(2, 6, 23, 0.35);
        transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(59, 130, 246, 0.20);
        border-color: rgba(96, 165, 250, 0.55);
    }
    div[data-testid="stMetricLabel"] p {
        color: #94A3B8 !important;
        font-weight: 600 !important;
        font-size: 0.82rem !important;
        white-space: nowrap !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }
    div[data-testid="stMetricValue"] {
        color: #F8FAFC !important;
        font-weight: 700 !important;
        font-size: 1.45rem !important;
    }
    .block-container {
        max-width: 96% !important;
        padding-top: 3.75rem !important;
        padding-bottom: 2.5rem !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(180deg, rgba(17, 24, 39, 0.72) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(59, 130, 246, 0.22) !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 16px rgba(2, 6, 23, 0.28);
        height: 100% !important;
    }
    section[data-testid="stSidebar"] {
        border-right: 1px solid rgba(59, 130, 246, 0.18);
    }
    section[data-testid="stSidebar"] [data-testid="stExpander"] {
        background: rgba(15, 23, 42, 0.65);
        border: 1px solid rgba(59, 130, 246, 0.24);
        border-radius: 10px;
    }
    section[data-testid="stSidebar"] [data-testid="stAlert"] {
        background: rgba(30, 58, 138, 0.22);
        border: 1px solid rgba(59, 130, 246, 0.30);
        border-radius: 10px;
        color: #CBD5E1;
    }
    div.stButton > button,
    div.stDownloadButton > button {
        background: linear-gradient(135deg, #2563EB 0%, #3B82F6 100%);
        color: #FFFFFF;
        font-weight: 600;
        border: 1px solid rgba(96, 165, 250, 0.45);
        border-radius: 8px;
        padding: 0.45rem 1.0rem;
        box-shadow: 0 2px 10px rgba(37, 99, 235, 0.28);
        transition: all 0.18s ease;
    }
    div.stButton > button:hover,
    div.stDownloadButton > button:hover {
        background: linear-gradient(135deg, #1D4ED8 0%, #2563EB 100%);
        border-color: #93C5FD;
        box-shadow: 0 6px 18px rgba(59, 130, 246, 0.42);
        transform: translateY(-1px);
        color: #FFFFFF;
    }
    div.stButton > button:active,
    div.stDownloadButton > button:active {
        transform: translateY(0);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def page_header(title: str, subtitle: str, badges: list[str] | None = None) -> None:
    """Render gradient page title, optional pill badges, and subtitle."""
    st.markdown(f'<div class="main-header">{title}</div>', unsafe_allow_html=True)
    if badges:
        pills_html = "".join(f'<span class="pill-badge">{b}</span>' for b in badges)
        st.markdown(f'<div class="pill-row">{pills_html}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sub-header">{subtitle}</div>', unsafe_allow_html=True)


def section_header(title: str, tag: str | None = None) -> None:
    """Render a section heading with a subtle accent bottom border."""
    tag_html = f'<span class="section-tag">{tag}</span>' if tag else ""
    st.markdown(f'<div class="section-header"><span>{title}</span>{tag_html}</div>', unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int | None = None) -> go.Figure:
    """Apply clean transparent background, dark-theme typography, and consistent margins."""
    upd = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        title_font=dict(size=15, color="#F8FAFC"),
        margin=dict(t=48, b=36, l=36, r=24),
    )
    if height is not None:
        upd["height"] = height
    fig.update_layout(**upd)
    return fig


@st.cache_data
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        fund = pd.read_sql("SELECT * FROM dim_fund", conn)
        aum = pd.read_sql("SELECT * FROM fact_aum", conn, parse_dates=["date"])
        sip = pd.read_sql("SELECT * FROM fact_sip_industry", conn)
        cat = pd.read_sql("SELECT * FROM fact_category_inflows", conn)
        folio = pd.read_sql("SELECT * FROM fact_industry_folios", conn)
        tx = pd.read_sql("SELECT * FROM fact_transactions", conn, parse_dates=["transaction_date"])
        bench = pd.read_sql("SELECT * FROM fact_benchmarks", conn, parse_dates=["date"])
        nav = pd.read_sql("SELECT * FROM fact_nav", conn, parse_dates=["nav_date"])
        portfolio = pd.read_sql("SELECT * FROM fact_portfolio", conn)
    scorecard = pd.read_csv(PROC_DIR / "fund_scorecard.csv", dtype={"amfi_code": str})
    var_df = pd.read_csv(PROC_DIR / "var_cvar_report.csv", dtype={"amfi_code": str})
    sip_cont = pd.read_csv(PROC_DIR / "sip_continuity.csv")
    sector_hhi = pd.read_csv(PROC_DIR / "sector_hhi.csv", dtype={"amfi_code": str})
    return fund, aum, sip, cat, folio, tx, bench, nav, portfolio, scorecard, var_df, sip_cont, sector_hhi


@st.cache_data
def cached_monte_carlo(amfi_code: str, years: int = 5, n_sims: int = 1000):
    return run_monte_carlo(amfi_code, years=years, n_sims=n_sims)


@st.cache_data
def cached_markowitz_frontier(n_portfolios: int = 3000):
    return run_markowitz_frontier(n_portfolios=n_portfolios)


fund, aum, sip, cat, folio, tx, bench, nav, portfolio, scorecard, var_df, sip_cont, sector_hhi = load_data()

# Sidebar Navigation & Controls
st.sidebar.markdown('<div class="main-header" style="font-size:1.45rem;margin-bottom:0.1rem;">Bluestock Fintech</div>', unsafe_allow_html=True)
st.sidebar.markdown('<div class="pill-row"><span class="pill-badge">MF Analytics</span><span class="pill-badge">v2.0</span></div>', unsafe_allow_html=True)
page = st.sidebar.radio(
    "Navigate Dashboard",
    [
        "1. Industry Overview",
        "2. Fund Performance & Risk",
        "3. Investor Analytics",
        "4. SIP, Market Trends & Quant Lab",
    ],
)
sb_c1, sb_c2 = st.sidebar.columns(2)
if sb_c1.button("Reset Filters", use_container_width=True):
    for k in [
        "p1_years", "p1_amcs",
        "p2_amc", "p2_cat", "p2_plan",
        "p3_states", "p3_ages", "p3_tiers",
        "p4_cats", "p4_mc_scheme",
    ]:
        st.session_state.pop(k, None)
    st.rerun()
if sb_c2.button("Refresh Data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()
st.sidebar.divider()

# ==============================================================================
# PAGE 1: INDUSTRY OVERVIEW
# ==============================================================================
if page == "1. Industry Overview":
    page_header(
        "Indian Mutual Fund Industry Overview",
        "Macro AUM growth, AMC market share, quarterly QoQ momentum, and folio expansion (2022–2025)",
        badges=["2022–2025", "Top 10 AMCs", "AMFI Macro"],
    )

    with st.sidebar.expander("Page 1 Filters", expanded=True):
        years_avail = sorted(aum["date"].dt.year.unique())
        sel_years = st.multiselect("Filter Years", years_avail, default=years_avail, key="p1_years")
        amcs_avail = sorted(aum["fund_house"].unique())
        sel_amcs = st.multiselect("Filter Fund Houses (AMC)", amcs_avail, default=amcs_avail, key="p1_amcs")

    aum_filt = aum[aum["date"].dt.year.isin(sel_years) & aum["fund_house"].isin(sel_amcs)].copy()

    # KPI Cards
    latest_sip = sip.sort_values("month").iloc[-1]
    latest_folio = folio.sort_values("month").iloc[-1]
    latest_q = aum_filt["date"].max()
    top_amc_aum = aum_filt[aum_filt["date"] == latest_q]["aum_lakh_crore"].sum() if pd.notna(latest_q) else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Top-10 AMC AUM (Latest)", f"₹{top_amc_aum:.2f}L Cr", "Industry: ₹81L Cr")
    k2.metric("Monthly SIP Inflow (Dec 25)", f"₹{latest_sip['sip_inflow_crore']:,.0f} Cr", f"+{latest_sip['yoy_growth_pct']:.1f}% YoY")
    k3.metric("Total Industry Folios", f"{latest_folio['total_folios_crore']:.2f} Cr", "From 13.26 Cr (Jan 22)")
    k4.metric("Tracked Schemes", f"{len(fund)}", "Across 10 Top AMCs")

    section_header("AMC Trajectory & Market Share", "Quarterly AUM")
    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            fig_aum_line = px.line(
                aum_filt.sort_values("date"), x="date", y="aum_lakh_crore", color="fund_house",
                title="Quarterly AUM Trajectory by AMC (₹ Lakh Crore)",
                labels={"aum_lakh_crore": "AUM (Lakh Crore)", "date": "Quarter", "fund_house": "AMC"},
            )
            style_fig(fig_aum_line, 420)
            fig_aum_line.update_layout(legend=dict(orientation="h", y=-0.25))
            st.plotly_chart(fig_aum_line, use_container_width=True)

    with col2:
        with st.container(border=True):
            if pd.notna(latest_q):
                latest_bar = aum_filt[aum_filt["date"] == latest_q].sort_values("aum_lakh_crore", ascending=True)
                fig_tree = px.treemap(
                    latest_bar, path=["fund_house"], values="aum_lakh_crore",
                    color="aum_lakh_crore", color_continuous_scale="Blues",
                    title=f"AMC Market Share Treemap ({latest_q.strftime('%Y-%m-%d')})",
                )
                fig_tree.update_traces(texttemplate="%{label}<br>₹%{value:.2f}L Cr<br>%{percentRoot:.1%}")
                style_fig(fig_tree, 420)
                fig_tree.update_layout(coloraxis_showscale=False, margin=dict(l=10, r=10, t=45, b=10))
                st.plotly_chart(fig_tree, use_container_width=True)

    section_header("Quarterly Momentum & AMC Rankings", "QoQ Growth")
    col3, col4 = st.columns(2)
    with col3:
        with st.container(border=True):
            if not aum_filt.empty:
                aum_piv = aum_filt.pivot_table(index="fund_house", columns="date", values="aum_lakh_crore").sort_index(axis=1)
                qoq = aum_piv.pct_change(axis=1) * 100.0
                qoq.columns = [c.strftime("%Y-%m") for c in qoq.columns]
                qoq = qoq.dropna(how="all", axis=1)
                fig_qoq = px.imshow(
                    qoq.round(2), color_continuous_scale="RdYlGn", color_continuous_midpoint=0, aspect="auto",
                    title="Quarterly AMC QoQ AUM Growth (%) Heatmap",
                    labels={"x": "Quarter", "y": "Fund House", "color": "QoQ %"},
                )
                st.plotly_chart(style_fig(fig_qoq, 400), use_container_width=True)

    with col4:
        with st.container(border=True):
            if pd.notna(latest_q):
                fig_bar = px.bar(
                    latest_bar, x="aum_lakh_crore", y="fund_house", orientation="h",
                    title=f"AMC AUM Ranking as of {latest_q.strftime('%Y-%m-%d')} (₹L Cr)",
                    color="aum_lakh_crore", color_continuous_scale="Teal",
                    labels={"aum_lakh_crore": "AUM (₹L Cr)", "fund_house": ""},
                )
                st.plotly_chart(style_fig(fig_bar, 400), use_container_width=True)

    section_header("Industry Folio Expansion", "Investor Adoption")
    with st.container(border=True):
        folio_m = folio.sort_values("month").melt(
            id_vars="month",
            value_vars=["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"],
            var_name="Segment",
            value_name="Folios (Crore)",
        )
        folio_m["Segment"] = folio_m["Segment"].str.replace("_folios_crore", "").str.title()
        fig_folio = px.area(
            folio_m, x="month", y="Folios (Crore)", color="Segment",
            title="Industry Folio Expansion Stacked Area (Equity / Debt / Hybrid / Others — Crore)",
        )
        st.plotly_chart(style_fig(fig_folio, 380), use_container_width=True)
        st.download_button(
            "Download Filtered AMC AUM CSV",
            data=aum_filt.to_csv(index=False).encode("utf-8"),
            file_name="bluestock_filtered_amc_aum.csv",
            mime="text/csv",
        )

# ==============================================================================
# PAGE 2: FUND PERFORMANCE & RISK
# ==============================================================================
elif page == "2. Fund Performance & Risk":
    page_header(
        "Fund Performance, Risk & Scorecard",
        "252-day CAGR, Multi-Fund Radar, Underwater Drawdown, Rolling 90D Sharpe & Return Correlation",
        badges=["Risk-Adjusted", "NIFTY 100 Benchmark", "Scorecard"],
    )

    with st.sidebar.expander("Page 2 Filters", expanded=True):
        sel_amc = st.multiselect("Fund House", sorted(scorecard["fund_house"].unique()), default=sorted(scorecard["fund_house"].unique()), key="p2_amc")
        sel_cat = st.multiselect("Sub-Category", sorted(scorecard["sub_category"].unique()), default=sorted(scorecard["sub_category"].unique()), key="p2_cat")
        sel_plan = st.multiselect("Plan Type", sorted(scorecard["plan"].unique()), default=sorted(scorecard["plan"].unique()), key="p2_plan")

    sc_filt = scorecard[
        scorecard["fund_house"].isin(sel_amc)
        & scorecard["sub_category"].isin(sel_cat)
        & scorecard["plan"].isin(sel_plan)
    ].copy()

    section_header("Risk-Return & Benchmark Drawdown", "252-Day Window")
    sel_scheme = st.selectbox("Select Fund for Benchmark & Drawdown", sc_filt["scheme_name"].tolist()) if not sc_filt.empty else None
    col_a, col_b = st.columns([1.1, 1])
    with col_a:
        with st.container(border=True):
            fig_scat = px.scatter(
                sc_filt, x="ann_volatility_pct", y="cagr_3yr_pct",
                size="aum_crore", color="sub_category", hover_name="scheme_name",
                hover_data=["sharpe_ratio", "alpha_pct", "expense_ratio_pct"],
                title="Risk-Return Profile (Volatility vs 3Y CAGR, Bubble = AUM)",
                labels={"ann_volatility_pct": "Annualised Volatility (%)", "cagr_3yr_pct": "3-Year CAGR (%)"},
            )
            if not sc_filt.empty:
                fig_scat.add_hline(y=sc_filt["cagr_3yr_pct"].median(), line_dash="dot", line_color="#94A3B8", annotation_text="Med CAGR")
                fig_scat.add_vline(x=sc_filt["ann_volatility_pct"].median(), line_dash="dot", line_color="#94A3B8", annotation_text="Med Vol")
            st.plotly_chart(style_fig(fig_scat, 430), use_container_width=True)

    with col_b:
        with st.container(border=True):
            if sel_scheme:
                sel_code = sc_filt[sc_filt["scheme_name"] == sel_scheme]["amfi_code"].iloc[0]
                f_nav = nav[nav["amfi_code"] == sel_code].sort_values("nav_date").copy()
                b_nav = bench[bench["index_name"] == "NIFTY100"].sort_values("date")
                merged = pd.merge(f_nav[["nav_date", "nav"]], b_nav[["date", "close_value"]], left_on="nav_date", right_on="date")
                if not merged.empty:
                    merged["Fund (Base 100)"] = merged["nav"] / merged["nav"].iloc[0] * 100
                    merged["NIFTY 100 (Base 100)"] = merged["close_value"] / merged["close_value"].iloc[0] * 100
                    merged["Drawdown (%)"] = (merged["nav"] / merged["nav"].cummax() - 1.0) * 100.0
                    fig_cmp = make_subplots(
                        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        row_heights=[0.62, 0.38],
                        subplot_titles=(f"vs NIFTY 100: {sel_scheme[:26]}", "Underwater Drawdown (%)"),
                    )
                    fig_cmp.add_trace(go.Scatter(x=merged["nav_date"], y=merged["Fund (Base 100)"], name="Fund (Base 100)", line=dict(color="#60A5FA", width=2)), row=1, col=1)
                    fig_cmp.add_trace(go.Scatter(x=merged["nav_date"], y=merged["NIFTY 100 (Base 100)"], name="NIFTY 100", line=dict(color="#F59E0B", width=1.8, dash="dot")), row=1, col=1)
                    fig_cmp.add_trace(go.Scatter(x=merged["nav_date"], y=merged["Drawdown (%)"], name="Drawdown %", fill="tozeroy", fillcolor="rgba(239,68,68,0.28)", line=dict(color="#EF4444", width=1.5)), row=2, col=1)
                    fig_cmp.update_layout(title_text="", legend=dict(orientation="h", y=-0.22))
                    st.plotly_chart(style_fig(fig_cmp, 430), use_container_width=True)

    section_header("Multi-Factor Radar & Rolling Sharpe", "Top 5 Schemes")
    col_c, col_d = st.columns(2)
    with col_c:
        with st.container(border=True):
            top5 = sc_filt.sort_values("composite_score", ascending=False).head(5)
            if not top5.empty:
                radar_cols = ["cagr_3yr_pct", "sharpe_ratio", "sortino_ratio", "alpha_pct"]
                norm_df = pd.DataFrame(index=top5.index)
                for col in radar_cols:
                    mn, mx = scorecard[col].min(), scorecard[col].max()
                    norm_df[col] = ((top5[col] - mn) / (mx - mn) * 100.0) if mx > mn else 50.0
                mn_e, mx_e = scorecard["expense_ratio_pct"].min(), scorecard["expense_ratio_pct"].max()
                norm_df["low_exp"] = ((mx_e - top5["expense_ratio_pct"]) / (mx_e - mn_e) * 100.0) if mx_e > mn_e else 50.0
                mn_d, mx_d = scorecard["max_drawdown_pct"].min(), scorecard["max_drawdown_pct"].max()
                norm_df["low_dd"] = ((top5["max_drawdown_pct"] - mn_d) / (mx_d - mn_d) * 100.0) if mx_d > mn_d else 50.0

                cats_r = ["3Y CAGR", "Sharpe", "Sortino", "Alpha", "Low Expense", "Low Drawdown"]
                fig_rad = go.Figure()
                for idx, r in top5.iterrows():
                    vals = [norm_df.loc[idx, c] for c in ["cagr_3yr_pct", "sharpe_ratio", "sortino_ratio", "alpha_pct", "low_exp", "low_dd"]]
                    fig_rad.add_trace(go.Scatterpolar(r=vals + [vals[0]], theta=cats_r + [cats_r[0]], fill="toself", opacity=0.55, name=r["scheme_name"][:24]))
                fig_rad.update_layout(
                    polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(visible=True, range=[0, 100])),
                    title="Top 5 Funds Multi-Factor Radar (Normalised 0–100)",
                    legend=dict(orientation="h", y=-0.18),
                )
                st.plotly_chart(style_fig(fig_rad, 430), use_container_width=True)

    with col_d:
        with st.container(border=True):
            if not top5.empty:
                top5_codes = top5["amfi_code"].tolist()
                sub_nav = nav[nav["amfi_code"].isin(top5_codes)].sort_values(["amfi_code", "nav_date"]).copy()
                piv_ret = sub_nav.pivot(index="nav_date", columns="amfi_code", values="nav").pct_change()
                roll_mean = piv_ret.rolling(90).mean() * 252
                roll_std = piv_ret.rolling(90).std() * np.sqrt(252)
                roll_sharpe = (roll_mean - 0.065) / roll_std.replace(0, np.nan)
                name_map = dict(zip(top5["amfi_code"], top5["scheme_name"].str.slice(0, 24)))
                roll_sharpe = roll_sharpe.rename(columns=name_map).dropna(how="all")
                fig_rs = px.line(
                    roll_sharpe, title="Rolling 90-Day Annualised Sharpe Ratio (Top 5)",
                    labels={"value": "Rolling Sharpe", "nav_date": "Date", "variable": "Scheme"},
                )
                fig_rs.add_hline(y=1.0, line_dash="dot", line_color="#22C55E", annotation_text="Sharpe = 1.0")
                fig_rs.update_layout(legend=dict(orientation="h", y=-0.22))
                st.plotly_chart(style_fig(fig_rs, 430), use_container_width=True)

    top_corr = sc_filt.sort_values("composite_score", ascending=False).head(10)
    if len(top_corr) >= 2:
        section_header("Return Correlation Matrix", "Top 10 Schemes")
        with st.container(border=True):
            c_codes = top_corr["amfi_code"].tolist()
            piv_c = nav[nav["amfi_code"].isin(c_codes)].pivot(index="nav_date", columns="amfi_code", values="nav").pct_change().dropna()
            cmap = dict(zip(top_corr["amfi_code"], top_corr["scheme_name"].str.slice(0, 22)))
            corr_mat = piv_c.rename(columns=cmap).corr().round(2)
            fig_corr = px.imshow(
                corr_mat, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto",
                title="Daily Return Correlation Heatmap (Top 10 Filtered Schemes)",
            )
            st.plotly_chart(style_fig(fig_corr, 420), use_container_width=True)

    section_header("Composite Fund Scorecard (0–100)", f"{len(sc_filt)} Schemes")
    with st.container(border=True):
        sc_cols = [
            "rank", "scheme_name", "fund_house", "sub_category", "plan",
            "cagr_1yr_pct", "cagr_3yr_pct", "sharpe_ratio", "sortino_ratio",
            "alpha_pct", "beta", "max_drawdown_pct", "expense_ratio_pct", "composite_score",
        ]
        st.dataframe(sc_filt[sc_cols], use_container_width=True, hide_index=True)
        st.download_button(
            "Download Filtered Scorecard CSV",
            data=sc_filt[sc_cols].to_csv(index=False).encode("utf-8"),
            file_name="bluestock_filtered_scorecard.csv",
            mime="text/csv",
        )

    section_header("Smart Fund Recommender (D6)", "Goal & Risk Match")
    with st.container(border=True):
        r_col1, r_col2 = st.columns([1, 3])
        risk_choice = r_col1.selectbox("Investor Risk Appetite", ["Low", "Moderate", "High", "Very High"], index=1)
        plan_choice = r_col1.selectbox("Preferred Plan", ["All", "Direct", "Regular"])
        recs = recommend_funds(risk_choice, top_n=3, plan=None if plan_choice == "All" else plan_choice)
        r_col2.dataframe(recs, use_container_width=True, hide_index=True)

# ==============================================================================
# PAGE 3: INVESTOR ANALYTICS
# ==============================================================================
elif page == "3. Investor Analytics":
    page_header(
        "Investor Demographics & Behavioural Analytics",
        "Hierarchical payment flows, SIP ticket distributions, State × Age heatmaps & SIP continuity risk",
        badges=["Behavioural", "SIP Continuity", "Geo-Demographics"],
    )

    with st.sidebar.expander("Page 3 Filters", expanded=True):
        sel_states = st.multiselect("State", sorted(tx["state"].unique()), default=sorted(tx["state"].unique()), key="p3_states")
        sel_ages = st.multiselect("Age Group", sorted(tx["age_group"].unique()), default=sorted(tx["age_group"].unique()), key="p3_ages")
        sel_tiers = st.multiselect("City Tier", sorted(tx["city_tier"].unique()), default=sorted(tx["city_tier"].unique()), key="p3_tiers")

    tx_f = tx[tx["state"].isin(sel_states) & tx["age_group"].isin(sel_ages) & tx["city_tier"].isin(sel_tiers)]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Filtered Transactions", f"{len(tx_f):,}")
    k2.metric("Unique Investors", f"{tx_f['investor_id'].nunique():,}")
    k3.metric("Total Volume", f"₹{tx_f['amount_inr'].sum() / 1e7:,.2f} Cr")
    at_risk_n = int((sip_cont["status"] == "at-risk").sum())
    k4.metric("At-Risk SIP Accounts", f"{at_risk_n:,}", f"of {len(sip_cont):,} (6+ SIPs)")

    section_header("Payment Flows & Ticket Distributions", "City Tier & Age")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            if not tx_f.empty:
                sb_df = tx_f.groupby(["city_tier", "transaction_type", "payment_mode"], as_index=False)["amount_inr"].sum()
                sb_df["amount_cr"] = (sb_df["amount_inr"] / 1e7).round(2)
                fig_sb = px.sunburst(
                    sb_df, path=["city_tier", "transaction_type", "payment_mode"], values="amount_cr",
                    title="Flow Hierarchy: City Tier → Tx Type → Payment Mode (₹ Cr)",
                    color="amount_cr", color_continuous_scale="Blues",
                )
                style_fig(fig_sb, 430)
                fig_sb.update_layout(coloraxis_showscale=False, margin=dict(l=10, r=10, t=45, b=10))
                st.plotly_chart(fig_sb, use_container_width=True)

    with c2:
        with st.container(border=True):
            sip_tx = tx_f[tx_f["transaction_type"] == "SIP"]
            if not sip_tx.empty:
                fig_vio = px.violin(
                    sip_tx, x="age_group", y="amount_inr", color="city_tier", box=True, points=False,
                    title="SIP Ticket Size Distribution by Age Group & City Tier (INR)",
                    labels={"amount_inr": "SIP Amount (INR)", "age_group": "Age Group", "city_tier": "City Tier"},
                )
                st.plotly_chart(style_fig(fig_vio, 430), use_container_width=True)

    section_header("Regional Matrix & SIP Continuity Risk", "35-Day Threshold")
    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            if not tx_f.empty:
                hm_sa = tx_f.pivot_table(index="state", columns="age_group", values="amount_inr", aggfunc="sum", fill_value=0) / 1e7
                fig_sa = px.imshow(
                    hm_sa.round(2), text_auto=".1f", color_continuous_scale="YlGnBu", aspect="auto",
                    title="State × Age Group Invested Volume Heatmap (₹ Crore)",
                    labels={"x": "Age Group", "y": "State", "color": "₹ Cr"},
                )
                st.plotly_chart(style_fig(fig_sa, 430), use_container_width=True)

    with c4:
        with st.container(border=True):
            fig_gap = px.histogram(
                sip_cont, x="avg_gap_days", color="status", nbins=45, barmode="overlay",
                title="SIP Continuity: Avg Gap Days Distribution (6+ SIP Investors)",
                labels={"avg_gap_days": "Average Gap Between SIPs (Days)", "count": "Investors"},
                color_discrete_map={"at-risk": "#EF4444", "consistent": "#10B981"},
            )
            fig_gap.add_vline(x=35, line_dash="dash", line_color="#F59E0B")
            fig_gap.add_annotation(
                x=35, y=0.92, yref="paper", xanchor="left", xshift=6,
                text="35-Day At-Risk Threshold", showarrow=False,
                font=dict(color="#F59E0B", size=11),
            )
            st.plotly_chart(style_fig(fig_gap, 430), use_container_width=True)

    section_header("State Volume & Monthly Activity", "Transaction Trends")
    c5, c6 = st.columns(2)
    with c5:
        with st.container(border=True):
            st_vol = tx_f.groupby("state", as_index=False)["amount_inr"].sum()
            st_vol["amount_cr"] = st_vol["amount_inr"] / 1e7
            fig_state = px.bar(
                st_vol.sort_values("amount_cr"), x="amount_cr", y="state", orientation="h",
                title="Transaction Volume by State (₹ Crore)", color="amount_cr", color_continuous_scale="Teal",
                labels={"amount_cr": "Volume (₹ Cr)", "state": ""},
            )
            st.plotly_chart(style_fig(fig_state, 380), use_container_width=True)

    with c6:
        with st.container(border=True):
            tx_f_m = tx_f.assign(ym=tx_f["transaction_date"].dt.to_period("M").astype(str))
            vol_m = tx_f_m.groupby(["ym", "transaction_type"], as_index=False)["amount_inr"].count()
            fig_vol = px.line(
                vol_m, x="ym", y="amount_inr", color="transaction_type",
                title="Monthly Transaction Count Trend", labels={"amount_inr": "Transactions", "ym": "Month"},
            )
            st.plotly_chart(style_fig(fig_vol, 380), use_container_width=True)

    section_header("Filtered Transactions Summary Export", "Grouped Summary")
    with st.container(border=True):
        tx_summary = (
            tx_f.groupby(["state", "city_tier", "age_group", "transaction_type", "payment_mode"], as_index=False)
            .agg(tx_count=("amount_inr", "count"), total_amount_inr=("amount_inr", "sum"), avg_amount_inr=("amount_inr", "mean"))
            .sort_values("total_amount_inr", ascending=False)
        )
        tx_summary["total_amount_cr"] = (tx_summary["total_amount_inr"] / 1e7).round(4)
        tx_summary["avg_amount_inr"] = tx_summary["avg_amount_inr"].round(2)
        st.dataframe(tx_summary.head(20), use_container_width=True, hide_index=True)
        st.download_button(
            "Download Filtered Transactions Summary CSV",
            data=tx_summary.to_csv(index=False).encode("utf-8"),
            file_name="bluestock_filtered_transactions_summary.csv",
            mime="text/csv",
        )

# ==============================================================================
# PAGE 4: SIP, MARKET TRENDS & QUANT LAB (BONUS B3 & B4)
# ==============================================================================
else:
    page_header(
        "SIP, Market Trends & Quant Lab (Monte Carlo + Markowitz)",
        "SIP vs NIFTY 50 + YoY Growth, Sector-Stock Treemap, HHI Concentration, Monte Carlo Fan & Markowitz Frontier",
        badges=["Bonus B3 & B4", "Monte Carlo", "Markowitz Frontier"],
    )

    with st.sidebar.expander("Page 4 Filters", expanded=True):
        cats_avail = sorted(cat["category"].unique())
        sel_cats = st.multiselect("Filter Categories (Heatmap)", cats_avail, default=cats_avail, key="p4_cats")
        mc_scheme = st.selectbox("5Y Monte Carlo Fund (B3)", scorecard["scheme_name"].tolist(), key="p4_mc_scheme")

    # (a) 2-row Subplots: SIP Inflow + NIFTY 50 + YoY Growth %
    section_header("SIP Inflows vs NIFTY 50 & Category Flows", "Market Trends")
    with st.container(border=True):
        nifty_m = bench[bench["index_name"] == "NIFTY50"].copy()
        nifty_m["month"] = nifty_m["date"].dt.to_period("M").astype(str)
        nifty_m = nifty_m.groupby("month", as_index=False)["close_value"].last()
        sip_nifty = sip.sort_values("month").merge(nifty_m, on="month", how="inner")

        fig_dual = make_subplots(
            rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.10, row_heights=[0.65, 0.35],
            specs=[[{"secondary_y": True}], [{"secondary_y": False}]],
            subplot_titles=("Monthly SIP Inflows (₹ Crore) vs NIFTY 50 Close", "SIP Inflow YoY Growth (%)"),
        )
        fig_dual.add_trace(go.Bar(x=sip_nifty["month"], y=sip_nifty["sip_inflow_crore"], name="SIP Inflow (₹ Cr)", marker_color="#3B82F6"), row=1, col=1, secondary_y=False)
        fig_dual.add_trace(go.Scatter(x=sip_nifty["month"], y=sip_nifty["close_value"], name="NIFTY 50", line=dict(color="#F59E0B", width=2.5)), row=1, col=1, secondary_y=True)
        fig_dual.add_trace(go.Scatter(x=sip_nifty["month"], y=sip_nifty["yoy_growth_pct"], name="YoY Growth %", mode="lines+markers", line=dict(color="#10B981", width=2)), row=2, col=1)
        fig_dual.update_yaxes(title_text="SIP (₹ Cr)", row=1, col=1, secondary_y=False)
        fig_dual.update_yaxes(title_text="NIFTY 50", row=1, col=1, secondary_y=True)
        fig_dual.update_yaxes(title_text="YoY %", row=2, col=1)
        fig_dual.update_layout(
            title_text="SIP Momentum vs NIFTY 50 & YoY Growth",
            legend=dict(orientation="h", y=-0.16),
        )
        st.plotly_chart(style_fig(fig_dual, 500), use_container_width=True)

    with st.container(border=True):
        cat_f = cat[cat["category"].isin(sel_cats)]
        piv_cat = cat_f.pivot(index="category", columns="month", values="net_inflow_crore")
        fig_hm = px.imshow(
            piv_cat, color_continuous_scale="RdYlGn", aspect="auto",
            title="Category-Wise Net Monthly Inflows Heatmap (₹ Crore)",
        )
        st.plotly_chart(style_fig(fig_hm, 360), use_container_width=True)

    # (b) Portfolio Sector -> Stock Treemap & Sector HHI Bar
    section_header("Portfolio Holdings & Sector Concentration", "HHI Index")
    p1, p2 = st.columns(2)
    with p1:
        with st.container(border=True):
            port_agg = portfolio.groupby(["sector", "stock_name"], as_index=False)["market_value_cr"].sum()
            port_top = port_agg.sort_values("market_value_cr", ascending=False).head(60)
            fig_ptree = px.treemap(
                port_top, path=["sector", "stock_name"], values="market_value_cr",
                color="market_value_cr", color_continuous_scale="Blues",
                title="Portfolio Holdings: Sector → Stock Treemap (₹ Cr)",
            )
            st.plotly_chart(style_fig(fig_ptree, 420), use_container_width=True)

    with p2:
        with st.container(border=True):
            hhi_top = sector_hhi.sort_values("sector_hhi", ascending=False).head(15).sort_values("sector_hhi", ascending=True)
            fig_hhi = px.bar(
                hhi_top, x="sector_hhi", y="scheme_name", orientation="h", color="sub_category",
                title="Top 15 Schemes by Sector HHI Concentration (0–10,000)",
                labels={"sector_hhi": "Sector HHI", "scheme_name": ""},
            )
            fig_hhi.add_vline(x=2500, line_dash="dash", line_color="#EF4444", annotation_text="High Conc. (2500)")
            st.plotly_chart(style_fig(fig_hhi, 420), use_container_width=True)

    # (c) 5Y Monte Carlo Fan Chart (P10/P25/P50/P75/P90) & (d) Markowitz Frontier
    section_header("Quant Lab: 5Y Monte Carlo & Efficient Frontier", "1,000 Sims / 3,000 Portfolios")
    q1, q2 = st.columns(2)
    with q1:
        with st.container(border=True):
            mc_code = scorecard[scorecard["scheme_name"] == mc_scheme]["amfi_code"].iloc[0]
            mc_df, paths = cached_monte_carlo(mc_code, years=5, n_sims=1000)
            p25 = np.percentile(paths, 25, axis=1)
            p75 = np.percentile(paths, 75, axis=1)
            fig_mc = go.Figure()
            fig_mc.add_trace(go.Scatter(x=mc_df["year"], y=mc_df["p90_nav"], line=dict(width=0), showlegend=False))
            fig_mc.add_trace(go.Scatter(x=mc_df["year"], y=mc_df["p10_nav"], fill="tonexty", fillcolor="rgba(237,137,54,0.18)", line=dict(width=0), name="P10–P90 Band"))
            fig_mc.add_trace(go.Scatter(x=mc_df["year"], y=p75, line=dict(width=0), showlegend=False))
            fig_mc.add_trace(go.Scatter(x=mc_df["year"], y=p25, fill="tonexty", fillcolor="rgba(237,137,54,0.38)", line=dict(width=0), name="P25–P75 IQR"))
            fig_mc.add_trace(go.Scatter(x=mc_df["year"], y=mc_df["p50_median_nav"], line=dict(color="#F59E0B", width=2.5), name="P50 Median"))
            fig_mc.update_layout(title=f"5Y Monte Carlo: {mc_scheme[:24]}", xaxis_title="Years", yaxis_title="Projected NAV (₹)", legend=dict(orientation="h", y=1.10))
            st.plotly_chart(style_fig(fig_mc, 430), use_container_width=True)

    with q2:
        with st.container(border=True):
            mk = cached_markowitz_frontier(n_portfolios=3000)
            sim_p = mk["simulated_portfolios"]
            ms = mk["max_sharpe_portfolio"]
            mv = mk["min_vol_portfolio"]
            fig_mk = px.scatter(
                sim_p, x="ann_volatility_pct", y="ann_return_pct", color="sharpe_ratio",
                color_continuous_scale="Viridis", title="Bonus B4: Markowitz Efficient Frontier (5 Funds)",
                labels={"ann_volatility_pct": "Volatility (%)", "ann_return_pct": "Expected Return (%)"},
            )
            fig_mk.add_scatter(x=[ms["volatility_pct"]], y=[ms["return_pct"]], mode="markers", marker=dict(size=14, color="red", symbol="star"), name=f"Max Sharpe ({ms['sharpe']})")
            fig_mk.add_scatter(x=[mv["volatility_pct"]], y=[mv["return_pct"]], mode="markers", marker=dict(size=11, color="cyan", symbol="diamond"), name="Min Volatility")
            fig_mk.update_layout(legend=dict(orientation="h", y=1.12))
            st.plotly_chart(style_fig(fig_mk, 430), use_container_width=True)

    # Optimal Max-Sharpe Weights Bar/Donut
    section_header("Optimal Max-Sharpe Portfolio Weights", f"Sharpe {ms['sharpe']}")
    w_df = pd.DataFrame(
        {"Scheme": list(ms["weights_pct"].keys()), "Weight (%)": list(ms["weights_pct"].values())}
    ).sort_values("Weight (%)", ascending=True)
    with st.container(border=True):
        w1, w2 = st.columns(2)
        with w1:
            fig_wb = px.bar(
                w_df, x="Weight (%)", y="Scheme", orientation="h", color="Weight (%)", color_continuous_scale="Blues",
                title=f"Max-Sharpe Optimal Allocation (Sharpe {ms['sharpe']} | Ret {ms['return_pct']}% | Vol {ms['volatility_pct']}%)",
            )
            st.plotly_chart(style_fig(fig_wb, 340), use_container_width=True)
        with w2:
            fig_wd = px.pie(
                w_df, names="Scheme", values="Weight (%)", hole=0.48,
                title="Max-Sharpe Portfolio Weight Split (%)",
            )
            st.plotly_chart(style_fig(fig_wd, 340), use_container_width=True)
        st.download_button(
            "Download Portfolio Weights CSV",
            data=w_df.sort_values("Weight (%)", ascending=False).to_csv(index=False).encode("utf-8"),
            file_name="bluestock_markowitz_portfolio_weights.csv",
            mime="text/csv",
        )

st.sidebar.divider()
st.sidebar.info("Data Source: AMFI India, mfapi.in, NSE/BSE & Bluestock Capstone Datasets")
