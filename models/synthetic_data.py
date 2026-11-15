"""Reproducible SYNTHETIC training data for the demonstration driver-risk model.

IMPORTANT: this is not real driver or accident data. Labels are produced by a transparent, hand-written
scoring rule plus noise, so a model trained on it can only learn that rule. It exists to demonstrate the
machine-learning workflow (training, evaluation, prediction, explanation), not to measure real-world risk.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import config

# Weights of the hand-written scoring rule used to create labels.
RULE_WEIGHTS = {
    "speeding_per_100km": 0.10,
    "harsh_braking_per_100km": 0.12,
    "harsh_cornering_per_100km": 0.15,
    "hours_over_48": 0.035,       # (avg_weekly_hours - 48) when positive
    "night_driving_pct": 0.012,
    "incidents_12m": 0.45,
    "inspection_overdue_days": 0.02,
}
NOISE_SD = 0.3
# Score cut-offs chosen so roughly 2/3 of drivers fall in "Low", ~1/4 "Elevated", ~1/10 "High".
ELEVATED_THRESHOLD = 1.9
HIGH_THRESHOLD = 2.9


def rule_score(df: pd.DataFrame) -> pd.Series:
    w = RULE_WEIGHTS
    return (
        w["speeding_per_100km"] * df["speeding_per_100km"]
        + w["harsh_braking_per_100km"] * df["harsh_braking_per_100km"]
        + w["harsh_cornering_per_100km"] * df["harsh_cornering_per_100km"]
        + w["hours_over_48"] * (df["avg_weekly_hours"] - 48).clip(lower=0)
        + w["night_driving_pct"] * df["night_driving_pct"]
        + w["incidents_12m"] * df["incidents_12m"]
        + w["inspection_overdue_days"] * df["inspection_overdue_days"]
    )


def generate(n_samples: int = 4000, seed: int = config.RANDOM_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(
        {
            "speeding_per_100km": np.clip(rng.gamma(2.0, 2.0, n_samples), 0, 30),
            "harsh_braking_per_100km": np.clip(rng.gamma(2.0, 1.5, n_samples), 0, 20),
            "harsh_cornering_per_100km": np.clip(rng.gamma(1.8, 1.0, n_samples), 0, 15),
            "avg_weekly_hours": np.clip(rng.normal(49, 9, n_samples), 20, 84),
            "night_driving_pct": np.clip(rng.beta(2, 5, n_samples) * 100, 0, 100),
            "incidents_12m": np.clip(rng.poisson(0.4, n_samples), 0, 6).astype(float),
        }
    )
    overdue = rng.random(n_samples) < 0.2
    df["inspection_overdue_days"] = np.where(overdue, np.clip(rng.gamma(1.5, 18, n_samples), 1, 90), 0.0).round()
    df["speeding_per_100km"] = df["speeding_per_100km"].round(1)
    df["harsh_braking_per_100km"] = df["harsh_braking_per_100km"].round(1)
    df["harsh_cornering_per_100km"] = df["harsh_cornering_per_100km"].round(1)
    df["avg_weekly_hours"] = df["avg_weekly_hours"].round(1)
    df["night_driving_pct"] = df["night_driving_pct"].round(1)

    score = rule_score(df) + rng.normal(0, NOISE_SD, n_samples)
    label = np.zeros(n_samples, dtype=int)
    label[score >= ELEVATED_THRESHOLD] = 1
    label[score >= HIGH_THRESHOLD] = 2
    df["risk_level"] = label
    return df[config.FEATURE_NAMES + ["risk_level"]]
