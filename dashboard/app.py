"""
AI Analyst Pipeline — Streamlit Dashboard
==========================================
Control center for the automated pipeline:
  - Trigger manual runs
  - View run history and health scores
  - Browse historical intelligence reports
  - Monitor live FX market data
  - Track pipeline health metrics

Author: Shelby Bearden | Shook Capital Analytics
"""

import os
import sys
import json
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Analyst Pipeline",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stApp { background-color: #0d1117; color: #e6edf3; }
    .stSidebar { background-color: #161b22; }
    div[data-testid="metric-container"] {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 16px;
    }
    h1, h2, h3 { color: #e6edf3; }
    .run-card {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 14px;
        margin: 6px 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .status-success { color: #3fb950; }
    .status-failed  { color: #f85149; }
    .arch-box {
        background: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 20px;
        font-family: 'Courier New', monospace;
        font-size: 12px;
        color: #8b949e;
        white-space: pre;
    }
    .trigger-btn { background: #238636 !important; }
</style>
""", unsafe_allow_html=True)

PLOTLY_DARK = dict(
    template="plotly_dark",
    paper_bgcolor="#0d1117",
    plot_bgcolor="#0d1117",
    font=dict(color="#e6edf3", family="Inter, sans-serif"),
)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")
DATA_DIR   = os.path.join(os.path.dirname(__file__), "..", "data")


def load_run_history():
    path = os.path.join(OUTPUT_DIR, "run_history.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return []


def load_latest_data():
    """Load the most recent ingested data files."""
    result = {}
    fx_path = os.path.join(DATA_DIR, "fx_latest.csv")
    pp_path = os.path.join(DATA_DIR, "pipeline_latest.csv")
    kp_path = os.path.join(DATA_DIR, "kpis_latest.json")

    if os.path.exists(fx_path):
        result["fx"] = pd.read_csv(fx_path)
    if os.path.exists(pp_path):
        result["pipeline"] = pd.read_csv(pp_path)
    if os.path.exists(kp_path):
        with open(kp_path) as f:
            result["kpis"] = json.load(f)
    return result


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 AI Analyst Pipeline")
    st.markdown("*Shook Capital Analytics*")
    st.markdown("---")
    st.markdown("""
    **Architecture**
    ```
    Ingestor → Engine → Anomaly Detector
       ↓           ↓           ↓
    [Data Files]  [Analysis]  [Alerts]
                    ↓
             Report Generator
                    ↓
             [HTML Report]
    ```
    """)
    st.markdown("---")
    st.markdown("**Schedule:** Hourly (market hours)")
    st.markdown("**Sources:** FX API + CRM/Salesforce")
    st.caption("Built by Shelby Bearden")
    st.caption("github.com/Fueldesk")

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 🤖 AI Analyst Pipeline")
st.markdown("*Automated financial & sales intelligence — zero-touch analyst workflows*")
st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tabs = st.tabs([
    "🚀 Run Pipeline",
    "📊 Live Data Monitor",
    "📋 Run History",
    "📄 Latest Report",
    "🏗️ Architecture",
])


# ──────────────────────────────────────────────────────────────────────────────
# TAB 1: RUN PIPELINE
# ──────────────────────────────────────────────────────────────────────────────
with tabs[0]:
    st.markdown("## Pipeline Control Center")
    st.markdown("""
    This panel triggers the full automated pipeline. In production, this runs on a
    schedule (cron/Airflow) without human intervention. This UI provides on-demand
    triggering for ad-hoc analysis or testing.
    """)

    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown("""
        **What the pipeline does in one click:**
        1. 📥 **Ingest** — Pull FX market data + sales pipeline snapshot + KPIs
        2. 🔬 **Analyze** — Trend analysis, volatility regimes, pipeline health
        3. 🚨 **Detect** — Statistical anomaly detection (z-score on returns)
        4. 📊 **Score** — Composite health scoring across all data streams
        5. 📄 **Report** — Generate structured HTML intelligence brief
        6. 💾 **Log** — Save run metadata, update run history
        """)

    with col2:
        run_label = st.text_input("Run Label (optional)", placeholder="e.g., morning-brief")

    st.markdown("---")
    col_btn, col_status = st.columns([1, 3])
    with col_btn:
        trigger = st.button("▶ Run Pipeline Now", type="primary", use_container_width=True)

    if trigger:
        with col_status:
            progress_bar = st.progress(0)
            status_text  = st.empty()

            steps = [
                ("Ingesting data...", 20),
                ("Running analysis engine...", 40),
                ("Detecting anomalies...", 60),
                ("Scoring health...", 75),
                ("Generating report...", 90),
                ("Saving outputs...", 100),
            ]

            try:
                from src.pipeline_runner import run_pipeline
                for msg, pct in steps:
                    status_text.markdown(f"⚙️ {msg}")
                    progress_bar.progress(pct)
                    time.sleep(0.1)

                result = run_pipeline(label=run_label or "manual")
                progress_bar.progress(100)
                status_text.markdown("✅ Pipeline complete!")
                st.success(f"Run complete | Health: {result['health_score']}/100 ({result['health_status']}) | Duration: {result['duration_sec']:.1f}s")
                st.cache_data.clear()
                st.rerun()
            except Exception as e:
                st.error(f"Pipeline failed: {e}")


# ──────────────────────────────────────────────────────────────────────────────
# TAB 2: LIVE DATA MONITOR
# ──────────────────────────────────────────────────────────────────────────────
with tabs[1]:
    st.markdown("## Live Data Monitor")

    data = load_latest_data()

    if not data:
        st.info("No data yet. Run the pipeline first.")
    else:
        kpis = data.get("kpis", {})
        if kpis:
            c1, c2, c3, c4 = st.columns(4)
            with c1: st.metric("MRR", f"${kpis.get('mrr', 0):,.0f}",
                                delta=f"{kpis.get('mrr_mom_change_pct', 0):+.1f}% MoM")
            with c2: st.metric("Pipeline Total", f"${kpis.get('pipeline_total', 0)/1e6:.1f}M",
                                delta=f"{kpis.get('pipeline_vs_30d_pct', 0):+.1f}% vs 30d")
            with c3: st.metric("30d Win Rate", f"{kpis.get('win_rate_30d', 0):.0%}")
            with c4: st.metric("NPS Score", f"{kpis.get('nps_score', 0):.0f}")

        if "fx" in data:
            st.markdown("### FX Market Data")
            fx_df = data["fx"]

            pairs = fx_df["pair"].unique().tolist()
            selected = st.selectbox("Select Currency Pair", pairs)

            pair_data = fx_df[fx_df["pair"] == selected].sort_values("date")

            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=pair_data["date"],
                open=pair_data["open"],
                high=pair_data["high"],
                low=pair_data["low"],
                close=pair_data["close"],
                name=selected,
                increasing_line_color="#3fb950",
                decreasing_line_color="#f85149",
            ))
            fig.update_layout(
                title=f"{selected} — 30-Day Price Action",
                xaxis_title="Date",
                yaxis_title="Price",
                **PLOTLY_DARK,
                height=380,
                xaxis_rangeslider_visible=False,
            )
            st.plotly_chart(fig, use_container_width=True)

        if "pipeline" in data:
            st.markdown("### Pipeline Snapshot")
            pipe_df = data["pipeline"]
            latest = pipe_df[pipe_df["date"] == pipe_df["date"].max()]
            by_stage = latest.groupby("stage")["total_acv"].sum().reset_index()

            stage_order = ["MQL", "SQL", "Demo", "Proposal", "Negotiation", "Closed Won"]
            by_stage["stage"] = pd.Categorical(by_stage["stage"], categories=stage_order, ordered=True)
            by_stage = by_stage.sort_values("stage")

            fig = px.bar(by_stage, x="stage", y="total_acv",
                         title="Pipeline ACV by Stage (Latest Snapshot)",
                         color="total_acv", color_continuous_scale="Blues",
                         labels={"total_acv": "Total ACV ($)", "stage": "Stage"})
            fig.update_layout(**PLOTLY_DARK, height=340, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)


# ──────────────────────────────────────────────────────────────────────────────
# TAB 3: RUN HISTORY
# ──────────────────────────────────────────────────────────────────────────────
with tabs[2]:
    st.markdown("## Pipeline Run History")

    history = load_run_history()
    if not history:
        st.info("No runs yet. Trigger the pipeline to see history.")
    else:
        hist_df = pd.DataFrame(history)

        c1, c2, c3 = st.columns(3)
        with c1: st.metric("Total Runs", len(hist_df))
        with c2:
            success_count = (hist_df["status"] == "success").sum()
            st.metric("Success Rate", f"{success_count/len(hist_df):.0%}")
        with c3:
            if "health_score" in hist_df.columns:
                avg_score = hist_df["health_score"].mean()
                st.metric("Avg Health Score", f"{avg_score:.0f}/100")

        if "health_score" in hist_df.columns:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=hist_df["timestamp"], y=hist_df["health_score"],
                mode="lines+markers", name="Health Score",
                line=dict(color="#58a6ff", width=2),
                marker=dict(size=8, color=["#3fb950" if s >= 75 else "#ffa657" if s >= 50 else "#f85149"
                                            for s in hist_df["health_score"]]),
            ))
            fig.add_hline(y=75, line_dash="dash", line_color="#3fb950", annotation_text="Healthy threshold")
            fig.add_hline(y=50, line_dash="dash", line_color="#ffa657", annotation_text="Caution threshold")
            fig.update_layout(title="Health Score Over Time", **PLOTLY_DARK, height=320)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Run Log")
        display_cols = ["timestamp", "status", "health_score", "health_status",
                        "fx_anomalies", "pipeline_alerts", "duration_sec", "label"]
        available = [c for c in display_cols if c in hist_df.columns]
        st.dataframe(hist_df[available].sort_values("timestamp", ascending=False),
                     hide_index=True, use_container_width=True)


# ──────────────────────────────────────────────────────────────────────────────
# TAB 4: LATEST REPORT
# ──────────────────────────────────────────────────────────────────────────────
with tabs[3]:
    st.markdown("## Latest Intelligence Report")
    report_path = os.path.join(OUTPUT_DIR, "latest_report.html")

    if os.path.exists(report_path):
        with open(report_path, encoding="utf-8") as f:
            html_content = f.read()

        mtime = os.path.getmtime(report_path)
        mtime_str = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
        st.caption(f"Last generated: {mtime_str}")
        st.download_button(
            "⬇️ Download Report HTML",
            data=html_content,
            file_name="intelligence_brief.html",
            mime="text/html",
        )
        st.components.v1.html(html_content, height=800, scrolling=True)
    else:
        st.info("No report generated yet. Run the pipeline first.")


# ──────────────────────────────────────────────────────────────────────────────
# TAB 5: ARCHITECTURE
# ──────────────────────────────────────────────────────────────────────────────
with tabs[4]:
    st.markdown("## System Architecture")
    st.markdown("""
    <div style="background:#161b22;border:1px solid #30363d;border-radius:8px;padding:24px;font-family:'Courier New',monospace;font-size:13px;color:#e6edf3;line-height:1.8;">

    <b style="color:#58a6ff;">AI ANALYST PIPELINE — SYSTEM ARCHITECTURE</b>
    <br><br>

    <b style="color:#3fb950;">DATA SOURCES</b>
    ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
    │  FX Market API  │  │  Salesforce CRM │  │   KPI Database  │
    │  (Alpha Vantage │  │  Pipeline Data  │  │  MRR, Win Rate  │
    │   / Bloomberg)  │  │  & Stage Counts │  │  Lead Velocity  │
    └────────┬────────┘  └────────┬────────┘  └────────┬────────┘
             └──────────────────┬─┘──────────────────────┘
                                ↓
    <b style="color:#3fb950;">INGESTION LAYER</b>  (src/data_ingestor.py)
    ┌──────────────────────────────────────────────────────────┐
    │  • Rate-limited API calls with retry logic               │
    │  • Data validation & schema enforcement                  │
    │  • Timestamped file storage (CSV + JSON)                 │
    │  • "latest" file pointers for downstream consumers       │
    └──────────────────────────┬───────────────────────────────┘
                               ↓
    <b style="color:#3fb950;">ANALYSIS ENGINE</b>  (src/analysis_engine.py)
    ┌──────────────────────────────────────────────────────────┐
    │  FX Analysis:          Pipeline Analysis:                │
    │  • Linear regression   • Stage velocity                  │
    │  • Volatility regime   • Coverage ratio                  │
    │  • Correlation matrix  • Rep distribution                │
    │  • Range position      • ACV concentration               │
    └──────────────────────────┬───────────────────────────────┘
                               ↓
    <b style="color:#3fb950;">ANOMALY DETECTION</b>  (src/analysis_engine.py)
    ┌──────────────────────────────────────────────────────────┐
    │  • Rolling z-score on FX daily returns (window=20)       │
    │  • Pipeline day-over-day change thresholds               │
    │  • Severity classification: Critical / High / Medium     │
    └──────────────────────────┬───────────────────────────────┘
                               ↓
    <b style="color:#3fb950;">REPORT GENERATOR</b>  (src/report_generator.py)
    ┌──────────────────────────────────────────────────────────┐
    │  • HTML intelligence brief (professional styling)        │
    │  • Plain-text summary (for Slack/email delivery)         │
    │  • Timestamped archive + "latest" pointer                │
    └──────────────────────────┬───────────────────────────────┘
                               ↓
    <b style="color:#3fb950;">ORCHESTRATION</b>  (src/pipeline_runner.py + scheduler.py)
    ┌──────────────────────────────────────────────────────────┐
    │  • Full run logging with status + timing                 │
    │  • Run history JSON (last 50 runs retained)              │
    │  • Schedule: hourly via schedule library (demo)          │
    │  • Production: Airflow DAG / Kubernetes CronJob          │
    │  • Error handling with structured failure logging        │
    └──────────────────────────┬───────────────────────────────┘
                               ↓
    <b style="color:#3fb950;">DASHBOARD</b>  (dashboard/app.py — Streamlit)
    ┌──────────────────────────────────────────────────────────┐
    │  • Manual pipeline trigger                               │
    │  • Live data monitoring (FX candlestick + pipeline)      │
    │  • Run history with health score trend                   │
    │  • Embedded HTML report viewer + download                │
    └──────────────────────────────────────────────────────────┘

    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Production Deployment Pattern")
    st.code("""
# Production cron job (Linux)
# Runs M-F at 7am — generates the morning intelligence brief
0 7 * * 1-5 cd /app && python3 -m src.pipeline_runner --label=morning-brief

# Airflow equivalent (DAG pseudocode)
@dag(schedule="0 7 * * 1-5", tags=["analytics", "automated"])
def analyst_pipeline():
    ingest = PythonOperator(task_id="ingest", python_callable=run_ingestion)
    analyze = PythonOperator(task_id="analyze", python_callable=run_analysis)
    report = PythonOperator(task_id="report", python_callable=run_report)
    notify = SlackOperator(task_id="notify", channel="#analytics")
    ingest >> analyze >> report >> notify
    """, language="python")

st.markdown("---")
st.caption("AI Analyst Pipeline | Built by Shelby Bearden | Shook Capital Analytics | github.com/Fueldesk/ai-analyst-pipeline")
