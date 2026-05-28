"""
AI Analyst Pipeline — Pipeline Runner
=======================================
Orchestrates the full automated analysis pipeline:
  1. Ingest data from all sources
  2. Run analysis engine
  3. Detect anomalies
  4. Generate intelligence report
  5. Save outputs and log run metadata

This is the main executable — can be invoked manually or via scheduler.
Each run is logged with timestamp, status, and key metrics.
"""

import os
import sys
import json
import logging
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.data_ingestor import (
    ingest_fx_market_data,
    ingest_pipeline_data,
    ingest_kpi_data,
    save_ingested_data,
)
from src.analysis_engine import (
    detect_fx_anomalies,
    detect_pipeline_anomalies,
    analyze_fx_trends,
    analyze_pipeline_health,
    score_overall_health,
)
from src.report_generator import (
    generate_html_report,
    save_report,
    generate_text_summary,
)

# ── Logging setup ─────────────────────────────────────────────────────────────
LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "output")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "pipeline.log")),
        logging.StreamHandler(sys.stdout),
    ]
)
log = logging.getLogger(__name__)

RUN_HISTORY_FILE = os.path.join(LOG_DIR, "run_history.json")


def load_run_history() -> list:
    if os.path.exists(RUN_HISTORY_FILE):
        with open(RUN_HISTORY_FILE) as f:
            return json.load(f)
    return []


def save_run_history(history: list):
    with open(RUN_HISTORY_FILE, "w") as f:
        json.dump(history[-50:], f, indent=2)  # Keep last 50 runs


def run_pipeline(label: str = "") -> dict:
    """
    Execute the full analysis pipeline. Returns run metadata dict.
    Can be called from the scheduler, CLI, or Streamlit trigger button.
    """
    run_start = datetime.now()
    run_id    = run_start.strftime("%Y%m%d_%H%M%S")
    log.info(f"Pipeline run started | ID: {run_id}")

    try:
        # ── Step 1: Ingest ────────────────────────────────────────────────
        log.info("Step 1/5: Data ingestion...")
        fx_df       = ingest_fx_market_data(lookback_days=30)
        pipeline_df = ingest_pipeline_data(n_days=30)
        kpis        = ingest_kpi_data()
        paths       = save_ingested_data(fx_df, pipeline_df, kpis)
        log.info(f"  Ingested {len(fx_df)} FX records, {len(pipeline_df)} pipeline records")

        # ── Step 2: Analyze ───────────────────────────────────────────────
        log.info("Step 2/5: Running analysis engine...")
        fx_analysis     = analyze_fx_trends(fx_df)
        pipeline_health = analyze_pipeline_health(pipeline_df, kpis)
        log.info(f"  Analyzed {len(fx_analysis['pairs'])} FX pairs")

        # ── Step 3: Detect anomalies ──────────────────────────────────────
        log.info("Step 3/5: Anomaly detection...")
        fx_anomalies      = detect_fx_anomalies(fx_df)
        pipeline_alerts   = detect_pipeline_anomalies(pipeline_df)
        n_anomalies = len(fx_anomalies) + len(pipeline_alerts)
        log.info(f"  Detected {n_anomalies} anomalies total")

        # ── Step 4: Score ─────────────────────────────────────────────────
        log.info("Step 4/5: Scoring overall health...")
        health_score = score_overall_health(fx_analysis, pipeline_health,
                                             fx_anomalies, pipeline_alerts)
        log.info(f"  Health score: {health_score['score']}/100 ({health_score['status']})")

        # ── Step 5: Generate report ───────────────────────────────────────
        log.info("Step 5/5: Generating intelligence report...")
        html_report  = generate_html_report(fx_analysis, pipeline_health,
                                             fx_anomalies, pipeline_alerts, health_score)
        report_path  = save_report(html_report, label=label or run_id)
        text_summary = generate_text_summary(fx_analysis, pipeline_health,
                                              health_score, fx_anomalies)
        log.info(f"  Report saved: {report_path}")

        # ── Log run ───────────────────────────────────────────────────────
        duration = (datetime.now() - run_start).total_seconds()
        run_meta = {
            "run_id":           run_id,
            "timestamp":        run_start.isoformat(),
            "duration_sec":     round(duration, 2),
            "status":           "success",
            "health_score":     health_score["score"],
            "health_status":    health_score["status"],
            "fx_anomalies":     int(len(fx_anomalies)),
            "pipeline_alerts":  len(pipeline_alerts),
            "coverage_ratio":   health_score["coverage_ratio"],
            "report_path":      report_path,
            "label":            label,
        }

        history = load_run_history()
        history.append(run_meta)
        save_run_history(history)

        log.info(f"Pipeline complete | Duration: {duration:.1f}s | Status: SUCCESS")
        print("\n" + text_summary)
        return run_meta

    except Exception as e:
        duration = (datetime.now() - run_start).total_seconds()
        log.error(f"Pipeline FAILED after {duration:.1f}s: {e}", exc_info=True)
        run_meta = {
            "run_id":        run_id,
            "timestamp":     run_start.isoformat(),
            "duration_sec":  round(duration, 2),
            "status":        "failed",
            "error":         str(e),
        }
        history = load_run_history()
        history.append(run_meta)
        save_run_history(history)
        raise


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run the AI Analyst Pipeline")
    parser.add_argument("--label", default="", help="Optional label for this run")
    args = parser.parse_args()
    run_pipeline(label=args.label)
