"""Fleet management: search, filter, details, map, add/edit vehicles."""
from datetime import date

import pandas as pd
import streamlit as st

import config
from components import maps
from components.layout import card, esc, footer, human_review_notice, notice, page_header, section_title, show, synthetic_notice
from components.risk_badges import risk_badge, status_badge
from core import analytics, data_store, fleet_ops
from core.validation import INSPECTION_STATUSES, VEHICLE_STATUSES

page_header("Fleet Management", "Search the fleet, review vehicle details and keep demonstration records up to date.",
            "images/depot.jpg", "Illustration of a freight depot with trucks at loading bays")
synthetic_notice()
notice("info", "Records are stored locally in the user_data folder. This prototype is not connected to live trucks, GPS devices or vehicle telemetry.")

fleet = analytics.fleet_overview()

c1, c2, c3 = st.columns([2, 1, 1])
query = c1.text_input("Search (truck ID, registration, driver, cargo, location)", key="fm_search")
status = c2.multiselect("Vehicle status", VEHICLE_STATUSES, key="fm_status")
inspection = c3.multiselect("Inspection status", INSPECTION_STATUSES, key="fm_inspection")

view = fleet.copy()
if query.strip():
    q = query.strip().lower()
    cols = ["truck_id", "registration", "driver_name", "cargo_type", "location_name", "vehicle_type"]
    view = view[view[cols].apply(lambda r: any(q in str(v).lower() for v in r), axis=1)]
if status:
    view = view[view["status"].isin(status)]
if inspection:
    view = view[view["inspection_status"].isin(inspection)]

st.caption(f"Showing {len(view)} of {len(fleet)} vehicles.")
if view.empty:
    notice("info", "No vehicles match your search or filters. Clear a filter or add a vehicle below.")
else:
    st.dataframe(view[["truck_id", "vehicle_type", "registration", "driver_name", "status", "inspection_status", "cargo_type",
                       "location_name", "destination", "last_maintenance", "mileage_km", "data_origin"]]
                 .rename(columns=lambda c: c.replace("_", " ").title()), hide_index=True)

tab_details, tab_map, tab_edit = st.tabs(["Vehicle details", "Fleet map", "Add or edit a vehicle"])

with tab_details:
    if fleet.empty:
        notice("info", "No vehicles yet. Add one in the next tab.")
    else:
        chosen = st.selectbox("Select a vehicle", fleet["truck_id"].tolist(), key="fm_detail")
        t = fleet[fleet["truck_id"] == chosen].iloc[0]
        a, b = st.columns(2)
        with a:
            card(f'{t["truck_id"]} \u00B7 {t["vehicle_type"]}', [
                ("Registration (fictional)", esc(t["registration"])), ("Vehicle status", status_badge(t["status"])),
                ("Inspection status", status_badge(t["inspection_status"])), ("Cargo", esc(t["cargo_type"])),
                ("Last maintenance", esc(t["last_maintenance"])), ("Mileage", f'{t["mileage_km"]:,.0f} km'),
                ("Record origin", esc(t["data_origin"])),
            ])
        with b:
            card("Assignment and location", [
                ("Assigned driver", esc(t["driver_name"])),
                ("Assessed driver risk", risk_badge(t["risk_category"])),
                ("Current / last-known location", esc(t["location_name"])),
                ("Destination", esc(t["destination"])),
                ("Active trip", esc(t["trip_id"]) if isinstance(t["trip_id"], str) and t["trip_id"] else "None"),
            ])
            st.caption("Risk category is model decision support only and must be reviewed by a person.")

with tab_map:
    maps.render(maps.build_fleet_map(fleet), height=460, key="fm_map")
    st.caption("Markers show last-known positions stored in the demonstration data. They are not live GPS positions. "
               "Base-map tiles need an internet connection.")

with tab_edit:
    mode = st.radio("Action", ["Add a new vehicle", "Edit an existing vehicle"], horizontal=True, key="fm_mode")
    editing = mode.startswith("Edit")
    base = None
    if editing:
        pick = st.selectbox("Vehicle to edit", fleet["truck_id"].tolist(), key="fm_edit_pick")
        base = data_store.load("trucks").set_index("truck_id").loc[pick]
    drivers = data_store.load("drivers")
    driver_options = [""] + drivers["driver_id"].tolist()
    driver_names = dict(zip(drivers["driver_id"], drivers["name"]))
    suffix = base.name if base is not None else "new"

    def val(col, default=""):
        return base[col] if base is not None else default

    with st.form(f"fm_form_{suffix}"):
        c1, c2 = st.columns(2)
        truck_id = c1.text_input("Truck ID", value=suffix if editing else "", disabled=editing, placeholder="TRK-005")
        vehicle_type = c2.text_input("Vehicle type", value=val("vehicle_type"), placeholder="Rigid flatbed")
        registration = c1.text_input("Registration identifier (use a fictional value)", value=val("registration"), placeholder="DEMO-005-EC")
        current_driver = val("assigned_driver_id")
        driver = c2.selectbox("Assigned driver", driver_options,
                              index=driver_options.index(current_driver) if current_driver in driver_options else 0,
                              format_func=lambda d: f"{d} \u2013 {driver_names[d]}" if d else "Unassigned")
        v_status = c1.selectbox("Vehicle status", VEHICLE_STATUSES, index=VEHICLE_STATUSES.index(val("status", "Active")) if val("status", "Active") in VEHICLE_STATUSES else 0)
        i_status = c2.selectbox("Inspection status", INSPECTION_STATUSES, index=INSPECTION_STATUSES.index(val("inspection_status", "Due")) if val("inspection_status", "Due") in INSPECTION_STATUSES else 3)
        cargo = c1.text_input("Cargo type", value=val("cargo_type"))
        destination = c2.text_input("Destination", value=val("destination"))
        location_name = c1.text_input("Current / last-known location", value=val("location_name"))
        mileage = c2.number_input("Mileage (km)", min_value=0.0, max_value=5_000_000.0, value=float(val("mileage_km", 0.0)), step=100.0)
        lat = c1.number_input("Latitude", min_value=-90.0, max_value=90.0, value=float(val("lat", -33.9)), format="%.4f")
        lon = c2.number_input("Longitude", min_value=-180.0, max_value=180.0, value=float(val("lon", 25.6)), format="%.4f")
        try:
            maintenance_default = date.fromisoformat(str(val("last_maintenance", date.today().isoformat())))
        except ValueError:
            maintenance_default = date.today()
        maintenance = c1.date_input("Last maintenance date", value=maintenance_default, max_value=date.today())
        submitted = st.form_submit_button("Save vehicle")

    if submitted:
        record = {
            "truck_id": truck_id if not editing else suffix, "vehicle_type": vehicle_type, "registration": registration,
            "assigned_driver_id": driver, "status": v_status, "inspection_status": i_status, "cargo_type": cargo,
            "location_name": location_name, "lat": lat, "lon": lon, "destination": destination,
            "last_maintenance": maintenance.isoformat(), "mileage_km": mileage,
        }
        errors = fleet_ops.upsert_vehicle(record, editing=editing)
        if errors:
            for e in errors:
                st.error(e)
        else:
            st.success(f'Vehicle {record["truck_id"]} saved.')
            st.rerun()
footer()
