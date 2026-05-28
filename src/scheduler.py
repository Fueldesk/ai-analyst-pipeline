"""
AI Analyst Pipeline — Scheduler
=================================
Demonstrates scheduling capability: run the pipeline on a configurable
cron-like schedule. In production this would be:
  - A cron job: 0 7 * * 1-5 python3 pipeline_runner.py
  - An Airflow/Prefect DAG
  - A Kubernetes CronJob

This implementation uses Python's schedule library for a self-contained demo.
Run this to see the pipeline execute on schedule and observe the log.
"""

import schedule
import time
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def scheduled_run():
    """Wrapper for scheduled pipeline execution."""
    print(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] Scheduled run triggered")
    from src.pipeline_runner import run_pipeline
    run_pipeline(label="scheduled")


def run_scheduler(interval_minutes: int = 60, run_once: bool = False):
    """
    Start the scheduler.

    Args:
        interval_minutes: How often to run (default: 60 min / every hour)
        run_once: If True, run immediately and exit (for testing)
    """
    print(f"AI Analyst Pipeline Scheduler")
    print(f"Interval: every {interval_minutes} minutes")
    print(f"Press Ctrl+C to stop\n")

    if run_once:
        scheduled_run()
        return

    # Run immediately on start
    scheduled_run()

    # Then on schedule
    schedule.every(interval_minutes).minutes.do(scheduled_run)

    print(f"\nScheduler active. Next run in {interval_minutes} minutes.")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="AI Analyst Pipeline Scheduler")
    parser.add_argument("--interval", type=int, default=60,
                        help="Run interval in minutes (default: 60)")
    parser.add_argument("--once", action="store_true",
                        help="Run once immediately and exit")
    args = parser.parse_args()
    run_scheduler(interval_minutes=args.interval, run_once=args.once)
