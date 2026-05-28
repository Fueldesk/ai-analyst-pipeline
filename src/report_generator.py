"""
AI Analyst Pipeline — Report Generator
========================================
Generates structured HTML and text intelligence reports from analysis output.
The report is structured like a professional analyst brief:
  - Executive Summary (bottom line first)
  - Market Intelligence (FX)
  - Pipeline Intelligence
  - Anomaly Log
  - Recommendations

This is the output artifact that gets delivered (email, Slack, dashboard).
"""

import os
import json
from datetime import datetime
import pandas as pd


REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")


def generate_html_report(
    fx_analysis: dict,
    pipeline_health: dict,
    fx_anomalies,
    pipeline_alerts: list,
    health_score: dict,
) -> str:
    """
    Generate a professional HTML intelligence brief.
    Styled to look like an internal analyst report.
    """
    now = datetime.now()
    ts = now.strftime("%B %d, %Y — %H:%M UTC")

    score = health_score["score"]
    score_color = "#3fb950" if score >= 75 else "#ffa657" if score >= 50 else "#f85149"
    status = health_score["status"]

    # Build FX summary rows
    fx_rows = ""
    for pair, data in fx_analysis["pairs"].items():
        trend_arrow = "↑" if data["trend_direction"] == "Bullish" else "↓"
        trend_color = "#3fb950" if data["trend_direction"] == "Bullish" else "#f85149"
        vol_color   = "#f85149" if data["vol_regime"] == "High" else \
                      "#3fb950" if data["vol_regime"] == "Low" else "#ffa657"
        sig_badge   = '<span style="color:#58a6ff;font-size:10px;">SIGNIF.</span>' if data["significant"] else ""
        fx_rows += f"""
        <tr>
            <td><b>{pair}</b></td>
            <td>{data['current_price']}</td>
            <td style="color:{trend_color};">{trend_arrow} {data['trend_direction']} {sig_badge}</td>
            <td style="color:{vol_color};">{data['vol_regime']}</td>
            <td>{data['daily_return']:+.3f}%</td>
            <td>{data['range_position']:.0%} of range</td>
        </tr>"""

    # Build anomaly rows
    anomaly_rows = ""
    if len(fx_anomalies) > 0:
        for _, row in fx_anomalies.tail(10).iterrows():
            sev_color = "#f85149" if row["severity"] == "Critical" else \
                        "#ffa657" if row["severity"] == "High" else "#d2a8ff"
            anomaly_rows += f"""
            <tr>
                <td>{row['date']}</td>
                <td>{row['pair']}</td>
                <td style="color:{sev_color};">{row['severity']}</td>
                <td>{row['daily_return']:+.3f}%</td>
                <td>{row['z_score']:.2f}σ</td>
            </tr>"""
    else:
        anomaly_rows = '<tr><td colspan="5" style="color:#8b949e;text-align:center;">No anomalies detected</td></tr>'

    # Build pipeline stage rows
    stage_rows = ""
    if not pipeline_health["by_stage"].empty:
        for _, row in pipeline_health["by_stage"].iterrows():
            stage_rows += f"""
            <tr>
                <td>{row['stage']}</td>
                <td>{int(row['total_count']):,}</td>
                <td>${row['total_acv']:,.0f}</td>
                <td>${row['avg_acv']:,.0f}</td>
            </tr>"""

    # Pipeline alerts
    alert_html = ""
    for alert in pipeline_alerts:
        alert_color = "#f85149" if alert["severity"] == "High" else "#ffa657"
        alert_html += f"""<div style="background:#1c2026;border-left:3px solid {alert_color};
            padding:8px 12px;margin:6px 0;border-radius:4px;">
            <b style="color:{alert_color};">[{alert['severity']}]</b>
            <span style="color:#e6edf3;"> {alert['message']}</span>
            <span style="color:#8b949e;font-size:11px;float:right;">{alert['date']}</span>
        </div>"""

    if not alert_html:
        alert_html = '<div style="color:#3fb950;padding:8px;">✓ No pipeline alerts</div>'

    kpis = pipeline_health.get("kpis", {})
    coverage = pipeline_health.get("coverage_ratio", 0)
    coverage_color = "#3fb950" if coverage >= 3 else "#ffa657" if coverage >= 2 else "#f85149"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Shook Capital — Intelligence Brief</title>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            background: #0d1117;
            color: #e6edf3;
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            font-size: 14px;
            line-height: 1.6;
            padding: 32px;
        }}
        .header {{
            border-bottom: 1px solid #30363d;
            padding-bottom: 24px;
            margin-bottom: 32px;
        }}
        .report-title {{ font-size: 22px; font-weight: 700; color: #e6edf3; }}
        .report-subtitle {{ color: #8b949e; font-size: 13px; margin-top: 4px; }}
        .score-badge {{
            display: inline-block;
            background: {score_color}22;
            border: 1px solid {score_color};
            border-radius: 20px;
            padding: 4px 16px;
            color: {score_color};
            font-weight: 700;
            font-size: 16px;
        }}
        .section {{ margin-bottom: 32px; }}
        .section-title {{
            font-size: 15px;
            font-weight: 700;
            color: #58a6ff;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 12px;
            padding-bottom: 6px;
            border-bottom: 1px solid #21262d;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 8px;
        }}
        th {{
            background: #161b22;
            color: #8b949e;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            padding: 8px 12px;
            text-align: left;
        }}
        td {{
            padding: 8px 12px;
            border-bottom: 1px solid #21262d;
            color: #e6edf3;
        }}
        tr:hover td {{ background: #161b22; }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 12px;
            margin-bottom: 20px;
        }}
        .kpi-card {{
            background: #161b22;
            border: 1px solid #30363d;
            border-radius: 8px;
            padding: 14px;
        }}
        .kpi-label {{ color: #8b949e; font-size: 11px; text-transform: uppercase; }}
        .kpi-value {{ color: #e6edf3; font-size: 20px; font-weight: 700; margin-top: 4px; }}
        .summary-box {{
            background: #161b22;
            border: 1px solid #30363d;
            border-left: 4px solid #58a6ff;
            border-radius: 8px;
            padding: 16px 20px;
            margin-bottom: 20px;
        }}
        .footer {{
            margin-top: 48px;
            padding-top: 16px;
            border-top: 1px solid #21262d;
            color: #6e7681;
            font-size: 11px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;">
            <div>
                <div class="report-title">📊 Shook Capital Intelligence Brief</div>
                <div class="report-subtitle">Automated Market & Pipeline Analysis — {ts}</div>
            </div>
            <div style="text-align:right;">
                <div class="score-badge">Health: {score}/100 — {status}</div>
                <div style="color:#8b949e;font-size:11px;margin-top:6px;">
                    {health_score['fx_anomalies']} FX anomalies &nbsp;|&nbsp;
                    {health_score['pipeline_alerts']} pipeline alerts &nbsp;|&nbsp;
                    Coverage: {coverage:.1f}x
                </div>
            </div>
        </div>
    </div>

    <div class="section">
        <div class="section-title">Executive Summary</div>
        <div class="summary-box">
            <b>Bottom Line:</b> Overall market health is <b style="color:{score_color};">{status}</b>
            ({score}/100). The sales pipeline shows <b style="color:{coverage_color};">{coverage:.1f}x coverage</b>
            against quarterly target ({pipeline_health.get('coverage_status', 'Unknown')}).
            {f"<b style='color:#f85149;'>⚠️ {health_score['fx_anomalies']} statistical anomalies</b> detected in FX markets — review Anomaly Log." if health_score['fx_anomalies'] > 0 else "✅ No significant FX anomalies detected."}
            {f"<b style='color:#ffa657;'>⚠️ {health_score['pipeline_alerts']} pipeline alerts</b> require attention." if health_score['pipeline_alerts'] > 0 else " Pipeline metrics within normal range."}
        </div>
    </div>

    <div class="section">
        <div class="section-title">Key Business Metrics</div>
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">MRR</div>
                <div class="kpi-value">${kpis.get('mrr', 0):,.0f}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Pipeline Total</div>
                <div class="kpi-value">${pipeline_health.get('pipeline_total', 0)/1e6:.1f}M</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">30d Win Rate</div>
                <div class="kpi-value">{kpis.get('win_rate_30d', 0):.0%}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Avg Deal Size</div>
                <div class="kpi-value">${kpis.get('avg_deal_size', 0):,.0f}</div>
            </div>
        </div>
    </div>

    <div class="section">
        <div class="section-title">FX Market Intelligence</div>
        <table>
            <thead>
                <tr>
                    <th>Pair</th><th>Price</th><th>Trend</th>
                    <th>Volatility</th><th>Daily Return</th><th>Range</th>
                </tr>
            </thead>
            <tbody>{fx_rows}</tbody>
        </table>
    </div>

    <div class="section">
        <div class="section-title">Statistical Anomaly Log</div>
        <table>
            <thead>
                <tr><th>Date</th><th>Pair</th><th>Severity</th><th>Return</th><th>Z-Score</th></tr>
            </thead>
            <tbody>{anomaly_rows}</tbody>
        </table>
    </div>

    <div class="section">
        <div class="section-title">Sales Pipeline Intelligence</div>
        {alert_html}
        <table style="margin-top:12px;">
            <thead>
                <tr><th>Stage</th><th>Deals</th><th>Total ACV</th><th>Avg ACV</th></tr>
            </thead>
            <tbody>{stage_rows}</tbody>
        </table>
    </div>

    <div class="footer">
        Generated automatically by the Shook Capital AI Analyst Pipeline &nbsp;|&nbsp;
        github.com/Fueldesk/ai-analyst-pipeline &nbsp;|&nbsp;
        Built by Shelby Bearden
    </div>
</body>
</html>"""

    return html


def save_report(html: str, label: str = "") -> str:
    """Save HTML report to output directory with timestamp."""
    os.makedirs(REPORT_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{ts}{('_' + label) if label else ''}.html"
    path = os.path.join(REPORT_DIR, filename)

    with open(path, "w", encoding="utf-8") as f:
        f.write(html)

    # Always write "latest" for easy access
    latest_path = os.path.join(REPORT_DIR, "latest_report.html")
    with open(latest_path, "w", encoding="utf-8") as f:
        f.write(html)

    return path


def generate_text_summary(fx_analysis: dict, pipeline_health: dict,
                           health_score: dict, fx_anomalies) -> str:
    """
    Plain-text version of the brief (for Slack/email/logging).
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    score = health_score["score"]
    status = health_score["status"]

    lines = [
        f"SHOOK CAPITAL — INTELLIGENCE BRIEF [{now}]",
        "=" * 55,
        f"HEALTH SCORE: {score}/100 ({status})",
        f"  FX Anomalies: {health_score['fx_anomalies']}",
        f"  Pipeline Alerts: {health_score['pipeline_alerts']}",
        f"  Pipeline Coverage: {health_score['coverage_ratio']:.1f}x",
        "",
        "FX MARKET SUMMARY:",
    ]

    for pair, data in fx_analysis["pairs"].items():
        arrow = "↑" if data["trend_direction"] == "Bullish" else "↓"
        lines.append(f"  {pair}: {data['current_price']} | {arrow} {data['trend_direction']} | "
                     f"Vol: {data['vol_regime']} | Day: {data['daily_return']:+.3f}%")

    lines += ["", "PIPELINE:", f"  Coverage: {pipeline_health.get('coverage_ratio',0):.1f}x "
              f"({pipeline_health.get('coverage_status','')})"]

    if len(fx_anomalies) > 0:
        lines += ["", f"⚠️ ANOMALIES DETECTED: {len(fx_anomalies)} FX events flagged"]

    lines += ["", f"Full report: output/latest_report.html"]

    return "\n".join(lines)
