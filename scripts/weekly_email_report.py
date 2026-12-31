"""
Bluestock Fintech - Mutual Fund Analytics Platform
Automated Weekly HTML Email Report Generator (Bonus B5)

Generates a styled HTML weekly performance summary at:
  reports/weekly_performance_report.html
Optionally dispatches via SMTP when SMTP_HOST, SMTP_USER, SMTP_PASS, EMAIL_TO
environment variables are configured (or --send flag is passed).
"""

from __future__ import annotations

import argparse
import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"


def generate_html_report() -> Path:
    """Build weekly performance HTML report from processed analytics CSVs."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    scorecard = pd.read_csv(PROCESSED_DIR / "fund_scorecard.csv")
    sip = pd.read_csv(PROCESSED_DIR / "clean_monthly_sip_inflows.csv")
    var_df = pd.read_csv(PROCESSED_DIR / "var_cvar_report.csv")

    top5 = scorecard.head(5)[[
        "rank", "scheme_name", "sub_category", "cagr_3yr_pct",
        "sharpe_ratio", "alpha_pct", "composite_score",
    ]]
    latest_sip = sip.sort_values("month").iloc[-1]
    worst_var = var_df.head(5)[["scheme_name", "sub_category", "daily_var_95_pct", "daily_cvar_95_pct"]]

    generated_at = datetime.now().strftime("%d %b %Y, %I:%M %p")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Bluestock Weekly Mutual Fund Performance Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; background: #f4f6f9; color: #1a202c; margin: 0; padding: 24px; }}
    .card {{ max-width: 820px; margin: auto; background: #ffffff; border-radius: 8px; padding: 28px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
    .header {{ background: #0f2c59; color: #ffffff; padding: 18px 24px; border-radius: 6px; margin-bottom: 20px; }}
    .header h1 {{ margin: 0; font-size: 20px; }}
    .header p {{ margin: 4px 0 0; font-size: 13px; color: #cbd5e0; }}
    .kpi-row {{ display: flex; gap: 14px; margin-bottom: 20px; }}
    .kpi {{ flex: 1; background: #edf2f7; padding: 12px 14px; border-radius: 6px; border-left: 4px solid #2b6cb0; }}
    .kpi .val {{ font-size: 18px; font-weight: bold; color: #0f2c59; }}
    .kpi .lbl {{ font-size: 12px; color: #4a5568; }}
    h2 {{ font-size: 16px; color: #0f2c59; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; margin-top: 22px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
    th {{ background: #0f2c59; color: #ffffff; text-align: left; padding: 8px; }}
    td {{ padding: 8px; border-bottom: 1px solid #e2e8f0; }}
    tr:nth-child(even) {{ background: #f8fafc; }}
    .footer {{ margin-top: 24px; font-size: 11px; color: #718096; text-align: center; }}
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>BLUESTOCK FINTECH — Weekly Mutual Fund Performance Summary</h1>
      <p>Generated on {generated_at} | Automated Analytics Digest</p>
    </div>

    <div class="kpi-row">
      <div class="kpi"><div class="val">Rs. {latest_sip['sip_inflow_crore']:,.0f} Cr</div><div class="lbl">Latest Monthly SIP ({latest_sip['month']})</div></div>
      <div class="kpi"><div class="val">{latest_sip['active_sip_accounts_crore']:.2f} Cr</div><div class="lbl">Active SIP Accounts</div></div>
      <div class="kpi"><div class="val">{top5.iloc[0]['cagr_3yr_pct']:.2f}%</div><div class="lbl">Top Fund 3Y CAGR</div></div>
      <div class="kpi"><div class="val">{top5.iloc[0]['sharpe_ratio']:.2f}</div><div class="lbl">Top Fund Sharpe Ratio</div></div>
    </div>

    <h2>Top 5 Ranked Funds (Composite Scorecard)</h2>
    {top5.to_html(index=False, border=0)}

    <h2>Tail Risk Watchlist (95% Daily VaR &amp; CVaR)</h2>
    {worst_var.to_html(index=False, border=0)}

    <div class="footer">
      Bluestock Fintech Mutual Fund Analytics Platform &bull; Educational &amp; Analytical Use Only
    </div>
  </div>
</body>
</html>
"""
    out_path = REPORTS_DIR / "weekly_performance_report.html"
    out_path.write_text(html, encoding="utf-8")
    return out_path


def send_email(html_path: Path) -> None:
    """Send HTML report via SMTP using environment variables."""
    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER")
    smtp_pass = os.environ.get("SMTP_PASS")
    email_to = os.environ.get("EMAIL_TO")

    if not all([smtp_host, smtp_user, smtp_pass, email_to]):
        print("SMTP credentials not set (SMTP_HOST, SMTP_USER, SMTP_PASS, EMAIL_TO). Saved HTML locally only.")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Bluestock Weekly MF Performance Digest — {datetime.now().strftime('%d %b %Y')}"
    msg["From"] = smtp_user
    msg["To"] = email_to
    msg.attach(MIMEText(html_path.read_text(encoding="utf-8"), "html"))

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, [email_to], msg.as_string())
    print(f"Email sent successfully to {email_to}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate & optionally email weekly MF HTML report")
    parser.add_argument("--send", action="store_true", help="Attempt SMTP email dispatch")
    args = parser.parse_args()

    report_path = generate_html_report()
    print(f"Generated weekly HTML report: {report_path}")
    if args.send:
        send_email(report_path)
