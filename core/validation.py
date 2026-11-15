"""Input validation shared by the app, the model and the tests."""
from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Mapping

import config

VEHICLE_STATUSES = ["Active", "In transit", "Scheduled", "Maintenance", "Out of service"]
INSPECTION_STATUSES = ["Passed", "Failed", "Incomplete", "Due", "Overdue"]
ALERT_STATUSES = ["Open", "Under review", "Reviewed", "Resolved"]
CHECK_RESULTS = ["Pass", "Fail", "Not checked"]


class ValidationError(ValueError):
    """Raised when inputs cannot be used safely."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _to_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def validate_features(values: Mapping[str, Any]) -> tuple[dict[str, float], list[str]]:
    """Validate model inputs. Returns (clean_values, errors). Nothing is silently clipped."""
    clean: dict[str, float] = {}
    errors: list[str] = []
    for spec in config.FEATURES:
        if spec.name not in values:
            errors.append(f"{spec.label}: value is missing.")
            continue
        number = _to_float(values[spec.name])
        if number is None:
            errors.append(f"{spec.label}: '{values[spec.name]}' is not a valid number.")
            continue
        if number < spec.minimum or number > spec.maximum:
            errors.append(
                f"{spec.label}: {number:g} is outside the supported range "
                f"{spec.minimum:g}\u2013{spec.maximum:g} {spec.unit}."
            )
            continue
        if spec.integer and abs(number - round(number)) > 1e-9:
            errors.append(f"{spec.label}: must be a whole number.")
            continue
        clean[spec.name] = float(round(number)) if spec.integer else float(number)
    return clean, errors


def require_valid_features(values: Mapping[str, Any]) -> dict[str, float]:
    clean, errors = validate_features(values)
    if errors:
        raise ValidationError(errors)
    return clean


def validate_vehicle_record(record: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    truck_id = str(record.get("truck_id", "")).strip()
    if not truck_id:
        errors.append("Truck ID is required.")
    elif len(truck_id) > 20 or not all(c.isalnum() or c in "-_" for c in truck_id):
        errors.append("Truck ID may only contain letters, numbers, '-' and '_' (max 20 characters).")
    if not str(record.get("vehicle_type", "")).strip():
        errors.append("Vehicle type is required.")
    if not str(record.get("registration", "")).strip():
        errors.append("Registration identifier is required (use a fictional demo value).")
    if record.get("status") not in VEHICLE_STATUSES:
        errors.append(f"Status must be one of: {', '.join(VEHICLE_STATUSES)}.")
    if record.get("inspection_status") not in INSPECTION_STATUSES:
        errors.append(f"Inspection status must be one of: {', '.join(INSPECTION_STATUSES)}.")
    mileage = _to_float(record.get("mileage_km"))
    if mileage is None or mileage < 0 or mileage > 5_000_000:
        errors.append("Mileage must be a number between 0 and 5,000,000 km.")
    lat, lon = _to_float(record.get("lat")), _to_float(record.get("lon"))
    if lat is None or not -90 <= lat <= 90:
        errors.append("Latitude must be between -90 and 90.")
    if lon is None or not -180 <= lon <= 180:
        errors.append("Longitude must be between -180 and 180.")
    return errors


def validate_inspection(record: Mapping[str, Any], items: Mapping[str, str]) -> list[str]:
    errors: list[str] = []
    if not str(record.get("inspector", "")).strip():
        errors.append("Inspector name is required (a demonstration name is fine).")
    inspected = record.get("date")
    if not isinstance(inspected, (date, datetime)):
        errors.append("Inspection date is required.")
    elif (inspected.date() if isinstance(inspected, datetime) else inspected) > date.today():
        errors.append("Inspection date cannot be in the future.")
    if not items:
        errors.append("At least one checklist item is required.")
    for name, result in items.items():
        if result not in CHECK_RESULTS:
            errors.append(f"'{name}' has an invalid result '{result}'.")
    if any(result == "Fail" for result in items.values()) and not str(record.get("notes", "")).strip():
        errors.append("Add a note explaining each failed item before recording the inspection.")
    return errors


def derive_inspection_status(items: Mapping[str, str]) -> str:
    results = list(items.values())
    if any(r == "Fail" for r in results):
        return "Failed"
    if not results or any(r == "Not checked" for r in results):
        return "Incomplete"
    return "Passed"


def validate_alert_update(status: str, notes: str) -> list[str]:
    errors: list[str] = []
    if status not in ALERT_STATUSES:
        errors.append(f"Status must be one of: {', '.join(ALERT_STATUSES)}.")
    if status in ("Reviewed", "Resolved") and not notes.strip():
        errors.append("Add a follow-up or resolution note before marking an alert as reviewed or resolved.")
    return errors
