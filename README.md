# AI Analyst Pipeline

**Automated financial & sales intelligence system — zero-touch analyst workflows.**

Built by [Shelby Bearden](https://github.com/Fueldesk) | Shook Capital Analytics

> Most analysts build dashboards. This builds the system that runs the analysis automatically.

---

## What This Is

An end-to-end automated analytics pipeline that:
1. **Ingests** financial market data + sales pipeline data from multiple sources
2. **Analyzes** it with statistical methods (trend analysis, volatility regimes, correlation)
3. **Detects anomalies** using rolling z-score statistical detection
4. **Generates** a structured HTML intelligence brief — formatted like a real analyst report
5. **Schedules** itself to run on a configurable cadence

Built to demonstrate that Shelby doesn't just analyze data manually — he builds systems that do it automatically, at scale, without human intervention.

---

## System Architecture

```
DATA SOURCES
┌────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  FX Market API │  │  Salesforce CRM  │  │   KPI Database   │
│ (Alpha Vantage │  │  Pipeline Stages │  │  MRR, Win Rate   │
│  / Bloomberg)  │  │  & Stage Counts  │  │  Lead Velocity   │
└───────┬────────┘  └────────┬─────────┘  └────────┬─────────┘
        └───────────────────┬┘────────────────────────┘
                            ↓
INGESTION LAYER  (src/data_ingestor.py)
  • API calls with retry logic
  • Data validation & timestamped storage
  • "latest" file pointers for downstream consumers
                            ↓
ANALYSIS ENGINE  (src/analysis_engine.py)
  FX: trend direction, volatility regime, correlation, range position
  Pipeline: coverage ratio, rep distribution, stage velocity
                            ↓
ANOMALY DETECTION  (src/analysis_engine.py)
  • Rolling z-score on daily FX returns (20-day window)
  • Day-over-day pipeline change thresholds
  • Severity: Critical / High / Medium
                            ↓
REPORT GENERATOR  (src/report_generator.py)
  • Professional HTML intelligence brief
  • Plain-text summary (Slack/email ready)
  • Timestamped archive + "latest" pointer
                            ↓
ORCHESTRATION  (src/pipeline_runner.py + scheduler.py)
  • Full run logging with status, timing, health score
  • 50-run history with trend tracking
  • Schedule: hourly (or configurable)
  • Error handling with structured failure logging
                            ↓
STREAMLIT DASHBOARD  (dashboard/app.py)
  • Manual pipeline trigger with progress tracking
  • Live FX candlestick charts + pipeline monitoring
  • Run history with health score trend line
  • Embedded HTML report viewer + download
```

---

## The Analytical Methods

### FX Trend Detection
Linear regression on rolling closing prices. R² value quantifies trend strength. Statistically significant trends (p < 0.05) are flagged separately from noise.

### Volatility Regime Classification
Compares 5-day rolling volatility against 30-day baseline. High/Normal/Low regime classification helps contextualize price moves.

### Anomaly Detection (Z-Score)
Rolling 20-day z-score on daily returns. Flags moves beyond 2.5σ as anomalies, classified by severity. This is a simplified version of what risk management desks use for real-time alerts.

### Pipeline Coverage Ratio
Total open pipeline / quarterly ARR target. A 3x coverage ratio is the B2B SaaS benchmark for healthy forecast confidence.

### Composite Health Score
Weighted scoring across FX market conditions, pipeline health, anomaly count, and coverage ratio. Outputs 0-100 with status classification. Used as the headline metric in the intelligence brief.

---

## Analytical Decisions — Why Each One

| Decision | Rationale |
|----------|-----------|
| Z-score on rolling window (not static baseline) | Markets are non-stationary — yesterday's normal isn't today's normal. Rolling baselines adapt to regime changes. |
| Linear regression trend on price (not returns) | Trend detection on raw price captures directional bias. Returns are better for volatility analysis. |
| 20-day z-score window | Balances responsiveness with noise reduction. Too short = too many false positives. Too long = misses real regime shifts. |
| Coverage ratio as primary pipeline health metric | Industry standard (3x = healthy). More actionable than raw pipeline amount because it's always relative to target. |
| HTML output over PDF | HTML is portable, renderable in any browser, easily embedded in dashboards, and doesn't require PDF libraries. |
| 50-run history retention | Enough history for trend analysis without unbounded file growth. In production, use a database. |

---

## Business Value

An automated pipeline like this:
- **Eliminates manual report production** — no analyst wasting 2 hours/day pulling numbers
- **Catches anomalies faster** — statistical detection flags issues before the team notices
- **Creates institutional memory** — every run is logged, scored, and comparable
- **Scales across data sources** — add a new source by adding a function to data_ingestor.py
- **Enables proactive management** — morning briefings generated before anyone sits down

---

## Project Structure

```
ai-analyst-pipeline/
├── src/
│   ├── data_ingestor.py      # Multi-source data ingestion layer
│   ├── analysis_engine.py    # Statistical analysis + anomaly detection
│   ├── report_generator.py   # HTML + text report generation
│   ├── pipeline_runner.py    # Main orchestrator with logging
│   └── scheduler.py          # Schedule-based execution wrapper
├── dashboard/
│   └── app.py                # Streamlit control center
├── data/                     # Ingested data (generated on run)
├── output/                   # Reports + run history
└── README.md
```

---

## Running the Project

```bash
# Install dependencies
pip install pandas numpy scipy plotly streamlit schedule

# Run the pipeline once (generates data + report)
python3 -m src.pipeline_runner

# Run on schedule (every 60 minutes)
python3 -m src.scheduler --interval 60

# Launch dashboard
streamlit run dashboard/app.py
```

---

## Production Deployment

```bash
# Linux cron — daily 7am weekdays
0 7 * * 1-5 cd /app && python3 -m src.pipeline_runner --label=morning-brief

# Docker
FROM python:3.11-slim
COPY . /app
WORKDIR /app
RUN pip install -r requirements.txt
CMD ["python3", "-m", "src.scheduler", "--interval", "60"]
```

---

## Skills Demonstrated

- **Systems Thinking**: Built as a production-grade pipeline, not a notebook
- **Statistical Analysis**: Z-score anomaly detection, linear regression, volatility regime analysis
- **Automation Engineering**: Scheduler, logging, run history, error handling
- **Data Engineering**: Multi-source ingestion, file management, timestamp architecture
- **Report Generation**: Structured HTML output with professional formatting
- **Python**: pandas, scipy, plotly, streamlit, schedule, logging

---

*Built as part of the Shook Capital Data Analytics Portfolio — targeting RevOps, Sales Ops, and Analytics roles in fintech/financial services.*
