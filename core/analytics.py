"""KPI and summary calculations. Everything is derived from the loaded tables (no hard-coded numbers)."""
from __future__ import annotations

import pandas as pd

import config
from core import data_store
from models.predict import predict_frame

AWAITING_INSPECTION = ["Due", "Overdue", "Incomplete", "Failed"]
OPEN_ALERT_STATUSES = ["Open", "Under review"]


def driver_assessments() -> pd.DataFrame:
    """Drivers joined with the model's assessment (decision support only)."""
    drivers = data_store.load("drivers")
    preds = predict_frame(drivers)
    return pd.concat([drivers, preds], axis=1)


def fleet_overview() -> pd.DataFrame:
    """One row per truck with driver, assessment and current trip information."""
    trucks = data_store.load("trucks")
    drivers = driver_assessments()[["driver_id", "name", "risk_category", "risk_index"]].rename(
        columns={"driver_id": "assigned_driver_id", "name": "driver_name"}
    )
    trips = data_store.load("trips")
    active = trips[trips["status"].isin(["In transit", "Scheduled", "Delayed"])]
    active = active.drop_duplicates("truck_id")[["truck_id", "trip_id", "status", "is_hazardous", "destination"]]
    active = active.rename(columns={"status": "trip_status", "destination": "trip_destination"})
    merged = trucks.merge(drivers, on="assigned_driver_id", how="left").merge(active, on="truck_id", how="left")
    merged["driver_name"] = merged["driver_name"].fillna("Unassigned")
    merged["risk_category"] = merged["risk_category"].fillna("Not assessed")
    return merged


def kpis() -> dict:
    trucks = data_store.load("trucks")
    drivers = driver_assessments()
    trips = data_store.load("trips")
    alerts = data_store.load("safety_alerts")

    risk_counts = {level: int((drivers["risk_category"] == level).sum()) for level in config.RISK_LEVELS}
    not_assessed = int((drivers["risk_category"] == "Not assessed").sum())
    active_trips = trips[trips["status"].isin(["In transit", "Delayed"])]
    return {
        "total_trucks": int(len(trucks)),
        "total_drivers": int(len(drivers)),
        "risk_counts": risk_counts,
        "not_assessed": not_assessed,
        "active_trips": int(len(active_trips)),
        "scheduled_trips": int((trips["status"] == "Scheduled").sum()),
        "awaiting_inspection": int(trucks["inspection_status"].isin(AWAITING_INSPECTION).sum()),
        "open_alerts": int(alerts["status"].isin(OPEN_ALERT_STATUSES).sum()),
        "critical_or_high_open": int(
            (alerts["status"].isin(OPEN_ALERT_STATUSES) & alerts["severity"].isin(["High", "Critical"])).sum()
        ),
        "hazardous_trips": int(trips["is_hazardous"].sum()),
    }


def cargo_breakdown() -> pd.DataFrame:
    trips = data_store.load("trips")
    out = trips.groupby("cargo_class", as_index=False).agg(trips=("trip_id", "count"), load_kg=("cargo_load_kg", "sum"))
    return out.sort_values("load_kg", ascending=False)


def trip_status_counts() -> pd.DataFrame:
    trips = data_store.load("trips")
    return trips.groupby("status", as_index=False).agg(trips=("trip_id", "count"))


def outstanding_cargo_items(trip_id: str) -> pd.DataFrame:
    checks = data_store.load("cargo_checks")
    checks = checks[checks["trip_id"] == trip_id]
    return checks[checks["status"] != "Complete"]


def risk_score_to_text(category: str) -> str:
    return {
        "Low": "Low assessed risk. Routine monitoring applies.",
        "Elevated": "Elevated assessed risk. A supervisor review is recommended.",
        "High": "High assessed risk. Human review is recommended before dispatch.",
    }.get(category, "No assessment available.")
