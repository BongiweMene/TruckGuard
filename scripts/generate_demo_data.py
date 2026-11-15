"""Regenerate the seed CSV files in data/ (all FICTIONAL demonstration data).

Run from the project root:  python scripts/generate_demo_data.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from core.route_data import point_at_fraction  # noqa: E402

DEMO = config.ORIGIN_DEMO
lat3, lon3 = point_at_fraction(0.45)  # TRK-003 last-known position (45 % along the schematic route)

trucks = pd.DataFrame(
    [
        ["TRK-001", "Rigid flatbed", "DEMO-001-EC", "DRV-001", "In transit", "Passed", "Building materials (palletised)",
         "George (N2)", -33.9630, 22.4610, "George Depot", "2026-08-14", 184200, DEMO],
        ["TRK-002", "Container carrier", "DEMO-002-EC", "DRV-002", "In transit", "Due", "General freight (containers)",
         "Humansdorp (N2)", -34.0320, 24.7710, "Cape Town Harbor", "2026-07-30", 241750, DEMO],
        ["TRK-003", "Road tanker (corrosives)", "DEMO-003-EC", "DRV-003", "In transit", "Passed", "Hydrochloric Acid",
         "N2 near Riversdale (illustrative)", round(lat3, 4), round(lon3, 4), "Port Elizabeth Depot", "2026-09-05", 129480, DEMO],
        ["TRK-004", "Road tanker (flammable liquids)", "DEMO-004-EC", "DRV-004", "Scheduled", "Overdue", "Diesel",
         "Mossel Bay Depot", -34.1830, 22.1460, "Port Elizabeth Depot", "2026-06-18", 312900, DEMO],
    ],
    columns=["truck_id", "vehicle_type", "registration", "assigned_driver_id", "status", "inspection_status",
             "cargo_type", "location_name", "lat", "lon", "destination", "last_maintenance", "mileage_km", "data_origin"],
)

feature_cols = config.FEATURE_NAMES
drivers = pd.DataFrame(
    [
        ["DRV-001", "Sipho Dlamini", "TRK-001", 3.0, 2.0, 1.0, 46.0, 15.0, 0, 0, DEMO],
        ["DRV-002", "Anele Jacobs", "TRK-002", 5.0, 3.0, 2.0, 50.0, 25.0, 0, 0, DEMO],
        ["DRV-003", "Lerato Maseko", "TRK-003", 4.0, 2.5, 1.5, 48.0, 20.0, 0, 0, DEMO],
        ["DRV-004", "Thabo Nkosi", "TRK-004", 19.0, 11.0, 8.0, 66.0, 55.0, 3, 34, DEMO],
    ],
    columns=["driver_id", "name", "assigned_truck_id"] + feature_cols + ["data_origin"],
)

trips = pd.DataFrame(
    [
        ["TRP-1001", "TRK-003", "DRV-003", "Hydrochloric Acid", "Class 8 - Corrosive", 16000, "Cape Town Harbor",
         "Port Elizabeth Depot", "N2", "In transit", 45, True, "Hazardous - corrosive (declared)", "2026-10-24", "2026-10-26", DEMO],
        ["TRP-1002", "TRK-001", "DRV-001", "Building materials (palletised)", "Non-hazardous", 12000, "Cape Town",
         "George Depot", "N2", "In transit", 55, False, "Non-hazardous (declared)", "2026-10-25", "2026-10-25", DEMO],
        ["TRP-1003", "TRK-002", "DRV-002", "General freight (containers)", "Non-hazardous", 18000, "Port Elizabeth Depot",
         "Cape Town Harbor", "N2", "In transit", 15, False, "Non-hazardous (declared)", "2026-10-25", "2026-10-26", DEMO],
        ["TRP-1004", "TRK-004", "DRV-004", "Diesel", "Class 3 - Flammable liquid", 24000, "Mossel Bay Depot",
         "Port Elizabeth Depot", "N2", "Scheduled", 0, True, "Hazardous - flammable liquid (declared)", "2026-10-27", "2026-10-27", DEMO],
    ],
    columns=["trip_id", "truck_id", "driver_id", "cargo_type", "cargo_class", "cargo_load_kg", "origin", "destination",
             "route_ref", "status", "progress_pct", "is_hazardous", "declared_risk", "start_date", "eta_date", "data_origin"],
)

CHECK_ITEMS = [
    "Safety Data Sheet (SDS) on board",
    "Transport document completed",
    "Emergency information in cab",
    "Containment / tank condition check",
    "Placards and labels displayed",
    "Protective equipment available",
    "Driver dangerous-goods training record",
    "Route review for dangerous goods",
]
check_rows = []
for item, status, note in zip(
    CHECK_ITEMS,
    ["Complete", "Complete", "Complete", "Complete", "Complete", "Complete", "Pending", "Pending"],
    ["", "", "", "", "", "", "Record not yet uploaded (demo field)", "Awaiting review (demo field)"],
):
    check_rows.append(["TRP-1001", item, status, note, DEMO])
for item, status, note in zip(
    CHECK_ITEMS,
    ["Complete", "Pending", "Missing", "Pending", "Complete", "Complete", "Pending", "Missing"],
    ["", "Not yet completed (demo field)", "No emergency information recorded (demo field)", "Check not recorded (demo field)",
     "", "", "Record not yet uploaded (demo field)", "No route review recorded (demo field)"],
):
    check_rows.append(["TRP-1004", item, status, note, DEMO])
cargo_checks = pd.DataFrame(check_rows, columns=["trip_id", "item", "status", "note", "data_origin"])

inspections = pd.DataFrame(
    [
        ["INS-001", "TRK-001", "2026-10-02", "Demo Inspector A", "Passed", 0, "Routine inspection (demo record).", DEMO],
        ["INS-002", "TRK-002", "2026-09-21", "Demo Inspector B", "Passed", 0, "Routine inspection (demo record).", DEMO],
        ["INS-003", "TRK-003", "2026-10-10", "Demo Inspector A", "Passed", 0, "Pre-trip inspection (demo record).", DEMO],
        ["INS-004", "TRK-004", "2026-07-28", "Demo Inspector B", "Passed", 0, "Last recorded inspection; next one overdue (demo record).", DEMO],
    ],
    columns=["inspection_id", "truck_id", "date", "inspector", "status", "outstanding_issues", "notes", "data_origin"],
)

INSPECTION_ITEMS = [
    "Vehicle condition", "Tyres", "Braking system", "Lights and indicators",
    "Required documentation", "Cargo containment checks", "Safety equipment", "Driver readiness review",
]
inspection_items = pd.DataFrame(
    [[t, i, "Pass", "", DEMO] for t in ["TRK-001", "TRK-002", "TRK-003", "TRK-004"] for i in INSPECTION_ITEMS],
    columns=["truck_id", "item", "result", "notes", "data_origin"],
)

SIM, HIST = config.ORIGIN_SIM, config.ORIGIN_HIST
alerts = pd.DataFrame(
    [
        ["ALT-001", "2026-10-24 06:42", "TRK-004", "DRV-004", "Driver behaviour", "High",
         "Assessed driver risk category is High for a scheduled hazardous trip (TRP-1004).", "Open",
         "Supervisor to review the assessment and trip assignment before dispatch.", "", SIM],
        ["ALT-002", "2026-10-24 06:45", "TRK-004", "DRV-004", "Inspection", "High",
         "Scheduled vehicle inspection is 34 days overdue.", "Open",
         "Arrange inspection before any dispatch.", "", SIM],
        ["ALT-003", "2026-10-24 07:10", "TRK-004", "DRV-004", "Cargo documentation", "Medium",
         "Emergency information and route review fields are missing for TRP-1004 (demo fields).", "Open",
         "Complete the missing fields and have them verified.", "", SIM],
        ["ALT-004", "2026-10-23 14:20", "TRK-003", "DRV-003", "Cargo documentation", "Medium",
         "Driver training record and route review still pending for TRP-1001 (demo fields).", "Under review",
         "Confirm records with the compliance officer.", "", SIM],
        ["ALT-005", "2026-10-23 09:05", "TRK-002", "DRV-002", "Inspection", "Low",
         "Vehicle inspection falls due within the next week.", "Open",
         "Book an inspection slot.", "", SIM],
        ["ALT-006", "2026-10-22 18:30", "TRK-003", "DRV-003", "Route", "Medium",
         "Simulated route deviation beyond the approved corridor during a prototype test.", "Reviewed",
         "None. Test event only.", "Test event from the route simulation; no real vehicle involved.", HIST],
        ["ALT-007", "2026-10-20 11:00", "TRK-001", "DRV-001", "Driver behaviour", "Low",
         "Two harsh-braking events in one week (demo).", "Resolved",
         "Discuss with driver.", "Reviewed with driver (demo record); no further action.", HIST],
        ["ALT-008", "2026-10-18 03:40", "TRK-002", "DRV-002", "Vehicle", "Medium",
         "Tyre pressure advisory (demo).", "Resolved",
         "Check pressures at next stop.", "Pressures checked and corrected (demo record).", HIST],
        ["ALT-009", "2026-10-15 16:15", "TRK-001", "DRV-001", "Route", "Low",
         "Route advisory: confirm vehicle height against structure clearances before dispatch (demo).", "Reviewed",
         "Confirm clearances on the planned route.", "Clearance check recorded (demo record).", HIST],
        ["ALT-010", "2026-10-12 08:00", "TRK-004", "DRV-004", "Cargo documentation", "Critical",
         "Containment check not recorded for a hazardous cargo trip (simulated scenario).", "Under review",
         "Do not dispatch until a qualified person has confirmed containment.", "", SIM],
    ],
    columns=["alert_id", "timestamp", "truck_id", "driver_id", "category", "severity", "description", "status",
             "recommended_follow_up", "resolution_notes", "record_type"],
)
alerts["data_origin"] = DEMO

out = ROOT / "data"
out.mkdir(exist_ok=True)
for name, df in {
    "trucks": trucks, "drivers": drivers, "trips": trips, "cargo_checks": cargo_checks,
    "inspections": inspections, "inspection_items": inspection_items, "safety_alerts": alerts,
}.items():
    df.to_csv(out / f"{name}.csv", index=False)
    print(f"wrote data/{name}.csv ({len(df)} rows)")
