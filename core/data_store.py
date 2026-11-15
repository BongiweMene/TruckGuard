"""Tiny CSV-backed data layer (no database, no network).

* Seed (demonstration) data lives in  data/*.csv  and is never modified by the app.
* When a user edits something in the app, the full table is saved to  user_data/<table>.csv  and that
  copy is used from then on.  Deleting the user_data folder (or pressing "Reset demo data" in the app)
  restores the original demonstration data.
"""
from __future__ import annotations

import pandas as pd

import config

TABLES = ["trucks", "drivers", "trips", "cargo_checks", "inspections", "inspection_items", "safety_alerts", "users"]

NUMERIC = {
    "trucks": ["lat", "lon", "mileage_km"],
    "drivers": config.FEATURE_NAMES,
    "trips": ["cargo_load_kg", "progress_pct"],
    "inspections": ["outstanding_issues"],
}
BOOLEAN = {"trips": ["is_hazardous"]}


def _coerce(name: str, df: pd.DataFrame) -> pd.DataFrame:
    for col in NUMERIC.get(name, []):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in BOOLEAN.get(name, []):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.lower().isin(["true", "1", "yes"])
    return df


def _path(name: str, user: bool):
    return (config.USER_DATA_DIR if user else config.DATA_DIR) / f"{name}.csv"


def load(name: str) -> pd.DataFrame:
    if name not in TABLES:
        raise KeyError(f"Unknown table '{name}'")
    path = _path(name, True) if _path(name, True).exists() else _path(name, False)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    return _coerce(name, df)


def load_seed(name: str) -> pd.DataFrame:
    return _coerce(name, pd.read_csv(_path(name, False), dtype=str, keep_default_na=False))


def save(name: str, df: pd.DataFrame) -> None:
    if name not in TABLES:
        raise KeyError(f"Unknown table '{name}'")
    config.USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(_path(name, True), index=False)


def is_modified(name: str) -> bool:
    return _path(name, True).exists()


def any_modified() -> bool:
    return any(_path(name, True).exists() for name in TABLES)


def reset_all() -> None:
    if config.USER_DATA_DIR.exists():
        for name in TABLES:
            path = _path(name, True)
            if path.exists():
                path.unlink()
        if not any(config.USER_DATA_DIR.iterdir()):
            config.USER_DATA_DIR.rmdir()
