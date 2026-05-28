"""
AI Analyst Pipeline — Analysis Engine
=======================================
Statistical analysis and anomaly detection on ingested financial data.
Designed to run automatically on each pipeline execution — zero manual steps.
"""

import pandas as pd
import numpy as np
from scipy import stats
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")


# ── Anomaly Detection ─────────────────────────────────────────────────────────

def detect_fx_anomalies(fx_df: pd.DataFrame, z_threshold: float = 2.5) -> pd.DataFrame:
    """
    Z-score anomaly detection on FX daily returns.
    Flags days where price movement exceeded N standard deviations from rolling mean.
    This is a simplified version of what risk desks use for intraday alerts.
    """
    anomalies = []

    for pair in fx_df["pair"].unique():
        pair_df = fx_df[fx_df["pair"] == pair].copy().sort_values("date")

        if len(pair_df) < 10:
            continue

        # Rolling z-score (20-day window)
        rolling_mean = pair_df["daily_return"].rolling(20, min_periods=5).mean()
        rolling_std  = pair_df["daily_return"].rolling(20, min_periods=5).std()
        pair_df["z_score"] = (pair_df["daily_return"] - rolling_mean) / rolling_std.replace(0, np.nan)

        flagged = pair_df[pair_df["z_score"].abs() > z_threshold].copy()
        flagged["anomaly_type"] = "Z-Score Spike"
        flagged["severity"] = flagged["z_score"].abs().apply(
            lambda z: "Critical" if z > 4 else "High" if z > 3 else "Medium"
        )
        anomalies.append(flagged)

    if not anomalies:
        return pd.DataFrame()

    result = pd.concat(anomalies, ignore_index=True)
    return result[["date", "pair", "daily_return", "z_score", "anomaly_type", "severity"]]


def detect_pipeline_anomalies(pipeline_df: pd.DataFrame) -> list:
    """
    Detect sales pipeline anomalies:
    - Sudden stage count drops (deals disappearing)
    - Unusual day-over-day pipeline value changes
    - Rep-level outliers vs. team
    """
    alerts = []
    daily = pipeline_df.groupby("date").agg(
        total_acv=("total_acv", "sum"),
        total_count=("count", "sum"),
    ).reset_index().sort_values("date")

    if len(daily) >= 5:
        acv_pct_change = daily["total_acv"].pct_change()
        for i, row in daily.iterrows():
            change = acv_pct_change.get(i, 0) if i > 0 else 0
            if pd.notna(change) and abs(change) > 0.15:
                direction = "dropped" if change < 0 else "surged"
                alerts.append({
                    "date":     str(row["date"]),
                    "type":     "Pipeline Anomaly",
                    "severity": "High" if abs(change) > 0.25 else "Medium",
                    "message":  f"Total pipeline {direction} {abs(change):.0%} to ${row['total_acv']:,.0f}",
                })

    return alerts


# ── Market Analysis ───────────────────────────────────────────────────────────

def analyze_fx_trends(fx_df: pd.DataFrame) -> dict:
    """
    Comprehensive FX market analysis:
    - Trend direction per pair (linear regression slope)
    - Volatility regime (current vs. 30-day avg)
    - Correlation matrix between pairs
    - Range analysis (where are we in the recent range?)
    """
    results = {}
    pivot_close = fx_df.pivot(index="date", columns="pair", values="close")

    for pair in fx_df["pair"].unique():
        pair_df = fx_df[fx_df["pair"] == pair].sort_values("date").copy()
        if len(pair_df) < 5:
            continue

        # Trend: linear regression on close price
        x = np.arange(len(pair_df))
        slope, intercept, r_value, p_value, _ = stats.linregress(x, pair_df["close"])

        # Volatility
        returns = pair_df["daily_return"].dropna()
        recent_vol  = returns.tail(5).std()
        baseline_vol = returns.std()
        vol_regime = "High" if recent_vol > baseline_vol * 1.3 else \
                     "Low"  if recent_vol < baseline_vol * 0.7 else "Normal"

        # Range position (0 = at 30d low, 1 = at 30d high)
        period_high = pair_df["high"].max()
        period_low  = pair_df["low"].min()
        current     = pair_df["close"].iloc[-1]
        range_pct   = (current - period_low) / (period_high - period_low) if period_high != period_low else 0.5

        results[pair] = {
            "current_price":   round(current, 5),
            "trend_slope":     round(slope, 6),
            "trend_direction": "Bullish" if slope > 0 else "Bearish",
            "trend_strength":  round(abs(r_value), 3),
            "trend_pvalue":    round(p_value, 4),
            "significant":     p_value < 0.05,
            "vol_regime":      vol_regime,
            "recent_vol":      round(recent_vol, 4),
            "baseline_vol":    round(baseline_vol, 4),
            "range_position":  round(range_pct, 3),
            "30d_high":        round(period_high, 5),
            "30d_low":         round(period_low, 5),
            "daily_return":    round(pair_df["daily_return"].iloc[-1], 4),
        }

    # Correlation matrix (last 20 days)
    if len(pivot_close) >= 10:
        corr_matrix = pivot_close.tail(20).pct_change().corr().round(3)
    else:
        corr_matrix = pd.DataFrame()

    return {"pairs": results, "correlation": corr_matrix}


def analyze_pipeline_health(pipeline_df: pd.DataFrame, kpis: dict) -> dict:
    """
    Sales pipeline health analysis: stage velocity, conversion proxies,
    rep performance distribution, coverage ratio.
    """
    latest_date = pipeline_df["date"].max()
    latest = pipeline_df[pipeline_df["date"] == latest_date]

    by_stage = latest.groupby("stage").agg(
        total_count=("count", "sum"),
        total_acv=("total_acv", "sum"),
        avg_acv=("avg_acv", "mean"),
    ).reset_index()

    by_rep = latest.groupby("rep").agg(
        total_count=("count", "sum"),
        total_acv=("total_acv", "sum"),
    ).reset_index().sort_values("total_acv", ascending=False)

    # Coverage ratio (pipeline / MRR target)
    mrr = kpis.get("mrr", 300_000)
    annual_target = mrr * 12
    quarterly_target = annual_target / 4
    pipeline_total = by_stage["total_acv"].sum()
    coverage_ratio = pipeline_total / quarterly_target

    return {
        "by_stage":         by_stage,
        "by_rep":           by_rep,
        "pipeline_total":   pipeline_total,
        "coverage_ratio":   coverage_ratio,
        "coverage_status":  "Healthy" if coverage_ratio >= 3 else "Warning" if coverage_ratio >= 2 else "Critical",
        "kpis":             kpis,
        "snapshot_date":    str(latest_date),
    }


# ── Narrative Scoring ─────────────────────────────────────────────────────────

def score_overall_health(fx_analysis: dict, pipeline_health: dict,
                          fx_anomalies: pd.DataFrame, pipeline_alerts: list) -> dict:
    """
    Aggregate health scoring: 0-100 composite across FX market and pipeline.
    This is what the automated report uses as its headline finding.
    """
    score = 85  # Start healthy

    # Penalize for anomalies
    if len(fx_anomalies) > 0:
        critical = len(fx_anomalies[fx_anomalies["severity"] == "Critical"])
        high     = len(fx_anomalies[fx_anomalies["severity"] == "High"])
        score -= (critical * 8) + (high * 4)

    # Penalize for pipeline alerts
    for alert in pipeline_alerts:
        if alert["severity"] == "High": score -= 6
        else: score -= 3

    # Penalize for high volatility regimes
    high_vol_pairs = sum(1 for p in fx_analysis["pairs"].values()
                         if p["vol_regime"] == "High")
    score -= high_vol_pairs * 3

    # Penalize for poor pipeline coverage
    coverage = pipeline_health.get("coverage_ratio", 3)
    if coverage < 2: score -= 15
    elif coverage < 3: score -= 5

    score = max(0, min(100, score))

    if score >= 75:   status = "Healthy"
    elif score >= 50: status = "Caution"
    else:             status = "Alert"

    return {
        "score":        score,
        "status":       status,
        "fx_anomalies": len(fx_anomalies),
        "pipeline_alerts": len(pipeline_alerts),
        "high_vol_pairs":  high_vol_pairs,
        "coverage_ratio":  round(coverage, 2),
    }
