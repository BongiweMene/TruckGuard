"""Fleet record operations (no Streamlit dependency, so they can be unit-tested)."""
from __future__ import annotations

from datetime import date
from typing import Any, Mapping

import pandas as pd

import config
from core import data_store
from core.validation import (
    derive_inspection_status,
    validate_inspection,
    validate_vehicle_record,
)

TRUCK_COLUMNS = ["truck_id", "vehicle_type", "registration", "assigned_driver_id", "status", "inspection_status",
                 "cargo_type", "location_name", "lat", "lon", "destination", "last_maintenance", "mileage_km", "data_origin"]


def upsert_vehicle(record: Mapping[str, Any], editing: bool) -> list[str]:
    """Add or update a vehicle. Returns a list of error messages (empty on success)."""
    errors = validate_vehicle_record(record)
    trucks = data_store.load("trucks")
    truck_id = str(record.get("truck_id", "")).strip()
    exists = truck_id in set(trucks["truck_id"])
    if not editing and exists:
        errors.append(f"Truck ID '{truck_id}' already exists.")
    if editing and not exists:
        errors.append(f"Truck ID '{truck_id}' was not found.")
    if errors:
        return errors

    row = {c: record.get(c, "") for c in TRUCK_COLUMNS}
    row["truck_id"] = truck_id
    row["data_origin"] = config.ORIGIN_USER
    trucks = trucks[trucks["truck_id"] != truck_id]
    trucks = pd.concat([trucks, pd.DataFrame([row])], ignore_index=True)
    data_store.save("trucks", trucks.sort_values("truck_id").reset_index(drop=True))
    assign_driver(truck_id, str(record.get("assigned_driver_id", "") or ""))
    return []


def assign_driver(truck_id: str, driver_id: str) -> None:
    """Keep trucks.assigned_driver_id and drivers.assigned_truck_id consistent."""
    trucks = data_store.load("trucks")
    drivers = data_store.load("drivers")
    if driver_id:
        trucks.loc[(trucks["assigned_driver_id"] == driver_id) & (trucks["truck_id"] != truck_id), "assigned_driver_id"] = ""
        drivers.loc[drivers["assigned_truck_id"] == truck_id, "assigned_truck_id"] = ""
        drivers.loc[drivers["driver_id"] == driver_id, "assigned_truck_id"] = truck_id
    else:
        drivers.loc[drivers["assigned_truck_id"] == truck_id, "assigned_truck_id"] = ""
    trucks.loc[trucks["truck_id"] == truck_id, "assigned_driver_id"] = driver_id
    data_store.save("trucks", trucks)
    data_store.save("drivers", drivers)


def next_id(prefix: str, existing: pd.Series, width: int = 3) -> str:
    numbers = []
    for value in existing.astype(str):
        tail = value.split("-")[-1]
        if tail.isdigit():
            numbers.append(int(tail))
    return f"{prefix}-{(max(numbers) + 1 if numbers else 1):0{width}d}"


def record_inspection(truck_id: str, inspector: str, inspected_on: date, items: Mapping[str, str],
                      item_notes: Mapping[str, str], notes: str) -> tuple[list[str], str | None]:
    """Record a completed demonstration inspection. Returns (errors, inspection_id)."""
    errors = validate_inspection({"inspector": inspector, "date": inspected_on, "notes": notes}, items)
    if errors:
        return errors, None

    status = derive_inspection_status(items)
    inspections = data_store.load("inspections")
    inspection_id = next_id("INS", inspections["inspection_id"])
    failed = [name for name, result in items.items() if result == "Fail"]
    row = {
        "inspection_id": inspection_id, "truck_id": truck_id, "date": inspected_on.isoformat(), "inspector": inspector.strip(),
        "status": status, "outstanding_issues": len(failed) + sum(1 for r in items.values() if r == "Not checked"),
        "notes": notes.strip(), "data_origin": config.ORIGIN_USER,
    }
    data_store.save("inspections", pd.concat([inspections, pd.DataFrame([row])], ignore_index=True))

    old_items = data_store.load("inspection_items")
    old_items = old_items[old_items["truck_id"] != truck_id]
    new_items = pd.DataFrame(
        [{"truck_id": truck_id, "item": name, "result": result, "notes": item_notes.get(name, ""),
          "data_origin": config.ORIGIN_USER} for name, result in items.items()]
    )
    data_store.save("inspection_items", pd.concat([old_items, new_items], ignore_index=True))

    trucks = data_store.load("trucks")
    trucks.loc[trucks["truck_id"] == truck_id, "inspection_status"] = status
    data_store.save("trucks", trucks)

    if failed:
        driver_id = trucks.loc[trucks["truck_id"] == truck_id, "assigned_driver_id"]
        add_alert(truck_id, driver_id.iloc[0] if len(driver_id) else "", "Inspection", "High",
                  f"Inspection {inspection_id}: failed item(s): {', '.join(failed)}.", "Resolve failed items and re-inspect.")
    return [], inspection_id


def add_alert(truck_id: str, driver_id: str, category: str, severity: str, description: str, follow_up: str) -> str:
    alerts = data_store.load("safety_alerts")
    alert_id = next_id("ALT", alerts["alert_id"])
    row = {
        "alert_id": alert_id, "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "truck_id": truck_id,
        "driver_id": driver_id, "category": category, "severity": severity, "description": description.strip(),
        "status": "Open", "recommended_follow_up": follow_up.strip(), "resolution_notes": "",
        "record_type": config.ORIGIN_USER, "data_origin": config.ORIGIN_USER,
    }
    data_store.save("safety_alerts", pd.concat([alerts, pd.DataFrame([row])], ignore_index=True))
    return alert_id


def update_alert(alert_id: str, status: str, notes: str) -> list[str]:
    from core.validation import validate_alert_update

    errors = validate_alert_update(status, notes)
    if errors:
        return errors
    alerts = data_store.load("safety_alerts")
    if alert_id not in set(alerts["alert_id"]):
        return [f"Alert '{alert_id}' was not found."]
    mask = alerts["alert_id"] == alert_id
    alerts.loc[mask, "status"] = status
    alerts.loc[mask, "resolution_notes"] = notes.strip()
    data_store.save("safety_alerts", alerts)
    return []


def update_cargo_check(trip_id: str, item: str, status: str, note: str) -> list[str]:
    if status not in ("Complete", "Pending", "Missing", "Not applicable"):
        return ["Invalid status."]
    checks = data_store.load("cargo_checks")
    mask = (checks["trip_id"] == trip_id) & (checks["item"] == item)
    if not mask.any():
        return ["Checklist item not found."]
    checks.loc[mask, ["status", "note", "data_origin"]] = [status, note.strip(), config.ORIGIN_USER]
    data_store.save("cargo_checks", checks)
    return []
