"""
AI Analyst Pipeline — Data Ingestor
=====================================
Pulls and simulates live financial/sales data from multiple sources.
In production this would connect to real APIs (Alpha Vantage, Salesforce,
internal databases). For the portfolio demonstration it generates
realistic synthetic data that mirrors what those sources return.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import os
import random

np.random.seed(int(datetime.now().timestamp()) % 10000)  # Different each run for realism

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# FX pairs to monitor (mirrors what a fintech treasury desk would track)
FX_PAIRS = ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "NZD/USD"]

# Sales pipeline stages to monitor
PIPELINE_STAGES = ["MQL", "SQL", "Demo", "Proposal", "Negotiation", "Closed Won"]


def ingest_fx_market_data(lookback_days: int = 30) -> pd.DataFrame:
    """
    Simulates pulling FX market data (in production: Alpha Vantage, Bloomberg API).
    Returns OHLCV data with spread and volatility for each pair.
    """
    records = []
    end_date = datetime.now()

    for pair in FX_PAIRS:
        # Base prices that are realistic for each pair
        base_prices = {
            "EUR/USD": 1.0850, "GBP/USD": 1.2650, "USD/JPY": 148.50,
            "AUD/USD": 0.6550, "USD/CAD": 1.3650, "NZD/USD": 0.6100,
        }
        price = base_prices.get(pair, 1.0)
        vol   = 0.0008 if "JPY" not in pair else 0.08  # JPY has different scale

        for day in range(lookback_days, 0, -1):
            date = end_date - timedelta(days=day)
            if date.weekday() >= 5:  # Skip weekends
                continue

            daily_change = np.random.normal(0, vol)
            price = price * (1 + daily_change)

            high  = price * (1 + abs(np.random.normal(0, vol/2)))
            low   = price * (1 - abs(np.random.normal(0, vol/2)))
            open_ = price * (1 + np.random.normal(0, vol/4))
            vol_m = random.randint(80_000, 450_000)  # Volume in millions
            spread = random.uniform(0.00010, 0.00030) if "JPY" not in pair else random.uniform(0.010, 0.030)

            records.append({
                "date":          date.date(),
                "pair":          pair,
                "open":          round(open_, 5 if "JPY" not in pair else 3),
                "high":          round(high, 5 if "JPY" not in pair else 3),
                "low":           round(low, 5 if "JPY" not in pair else 3),
                "close":         round(price, 5 if "JPY" not in pair else 3),
                "volume_mm":     vol_m,
                "spread":        round(spread, 5),
                "daily_return":  round(daily_change * 100, 4),
            })

    df = pd.DataFrame(records).sort_values(["pair", "date"])
    return df


def ingest_pipeline_data(n_days: int = 30) -> pd.DataFrame:
    """
    Simulates pulling current sales pipeline data (in production: Salesforce API).
    Returns daily pipeline snapshots with stage counts and ACV.
    """
    records = []
    end_date = datetime.now()
    reps = ["Sarah Chen", "Marcus Johnson", "Emily Rodriguez", "David Kim",
            "Amanda Torres", "James Wilson", "Lisa Park", "Robert Davis"]

    for day in range(n_days, 0, -1):
        date = end_date - timedelta(days=day)
        if date.weekday() >= 5:
            continue

        for rep in reps:
            base_opps = random.randint(5, 20)
            for stage in PIPELINE_STAGES:
                count = max(0, int(base_opps * random.uniform(0.3, 1.2)))
                avg_acv = random.randint(15000, 120000)
                records.append({
                    "date":    date.date(),
                    "rep":     rep,
                    "stage":   stage,
                    "count":   count,
                    "total_acv": count * avg_acv,
                    "avg_acv": avg_acv,
                })

    return pd.DataFrame(records)


def ingest_kpi_data() -> dict:
    """
    Simulates pulling current KPI snapshot (in production: BI database query).
    Returns a dict of real-time business metrics.
    """
    return {
        "timestamp":           datetime.now().isoformat(),
        "mrr":                 random.randint(285_000, 315_000),
        "mrr_mom_change_pct":  round(random.uniform(-3, 8), 2),
        "pipeline_total":      random.randint(4_200_000, 6_800_000),
        "pipeline_vs_30d_pct": round(random.uniform(-5, 15), 2),
        "win_rate_30d":        round(random.uniform(0.18, 0.28), 3),
        "avg_deal_size":       random.randint(42_000, 68_000),
        "avg_sales_cycle_days":random.randint(45, 75),
        "leads_this_week":     random.randint(80, 160),
        "mqls_this_week":      random.randint(20, 50),
        "demos_scheduled":     random.randint(12, 30),
        "churn_this_month":    random.randint(0, 4),
        "nps_score":           round(random.uniform(32, 58), 1),
    }


def save_ingested_data(fx_df: pd.DataFrame, pipeline_df: pd.DataFrame, kpis: dict) -> dict:
    """Save all ingested data to disk with timestamp."""
    os.makedirs(DATA_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    paths = {
        "fx":       f"{DATA_DIR}/fx_{ts}.csv",
        "pipeline": f"{DATA_DIR}/pipeline_{ts}.csv",
        "kpis":     f"{DATA_DIR}/kpis_{ts}.json",
    }

    fx_df.to_csv(paths["fx"], index=False)
    pipeline_df.to_csv(paths["pipeline"], index=False)
    with open(paths["kpis"], "w") as f:
        json.dump(kpis, f, indent=2)

    # Also save as "latest" for dashboard quick-load
    fx_df.to_csv(f"{DATA_DIR}/fx_latest.csv", index=False)
    pipeline_df.to_csv(f"{DATA_DIR}/pipeline_latest.csv", index=False)
    with open(f"{DATA_DIR}/kpis_latest.json", "w") as f:
        json.dump(kpis, f, indent=2)

    return paths


if __name__ == "__main__":
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] Ingesting data...")
    fx_df = ingest_fx_market_data()
    pipeline_df = ingest_pipeline_data()
    kpis = ingest_kpi_data()
    paths = save_ingested_data(fx_df, pipeline_df, kpis)
    print(f"  FX records: {len(fx_df)}")
    print(f"  Pipeline records: {len(pipeline_df)}")
    print(f"  KPIs: {len(kpis)} metrics")
    print(f"  Saved to: {DATA_DIR}")
