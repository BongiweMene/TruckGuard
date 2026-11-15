"""Overview dashboard / landing page."""
import pandas as pd
import streamlit as st

import config
from components import charts
from components.images import img_tag
from components.layout import card, esc, footer, notice, prototype_notice, section_title, show, synthetic_notice
from components.metrics import kpi_row
from components.risk_badges import risk_badge, severity_badge, status_badge
from core import analytics, data_store

show(f'''
<div class="tg-hero">
<div class="copy">
<div class="brand">{img_tag("icons/logo.png", "TruckGuard AI logo")}<div class="wordmark">TRUCKGUARD <b>AI</b></div></div>
<h1>Fleet safety intelligence for hazardous cargo transport</h1>
<div class="tagline">{config.TAGLINE}</div>
<p>A decision-support prototype that brings driver-risk assessment, hazardous cargo checks, route awareness,
vehicle inspections and alerts together in one place, so people can spot issues and review them before and during a journey.</p>
<div class="chips"><span class="chip">Driver risk model</span><span class="chip">Hazardous cargo</span>
<span class="chip">Route intelligence</span><span class="chip">Inspections</span><span class="chip">Alerts</span></div>
</div>
<div class="pic">{img_tag("images/hero.jpg", "Heavy-duty truck on a highway at dusk with safety and AI icons")}</div>
</div>
''')

prototype_notice()
synthetic_notice()

k = analytics.kpis()
section_title("Operational overview")
kpi_row([
    {"label": "Total trucks", "value": k["total_trucks"], "color": config.BLUE},
    {"label": "Total drivers", "value": k["total_drivers"], "color": config.BLUE},
    {"label": "Active demonstration trips", "value": k["active_trips"], "sub": f'{k["scheduled_trips"]} scheduled', "color": config.BLUE},
    {"label": "Hazardous cargo trips", "value": k["hazardous_trips"], "color": config.ORANGE},
])
kpi_row([
    {"label": "\u25CF Drivers assessed Low", "value": k["risk_counts"]["Low"], "color": config.GREEN},
    {"label": "\u25B2 Drivers assessed Elevated", "value": k["risk_counts"]["Elevated"], "color": config.AMBER},
    {"label": "\u25A0 Drivers assessed High", "value": k["risk_counts"]["High"], "color": config.RED},
    {"label": "Trucks awaiting inspection", "value": k["awaiting_inspection"], "color": config.AMBER},
    {"label": "Outstanding safety alerts", "value": k["open_alerts"], "sub": f'{k["critical_or_high_open"]} high or critical', "color": config.RED},
])

drivers = analytics.driver_assessments()
left, right = st.columns(2)
with left:
    st.plotly_chart(charts.risk_distribution(k["risk_counts"]), key="ov_risk_donut")
with right:
    st.plotly_chart(charts.driver_risk_bars(drivers), key="ov_driver_bars")

left, right = st.columns(2)
with left:
    st.plotly_chart(charts.cargo_breakdown(analytics.cargo_breakdown()), key="ov_cargo")
with right:
    st.plotly_chart(charts.trip_status(analytics.trip_status_counts()), key="ov_trip_status")

section_title("Recent safety alerts and featured hazardous trip")
col_alerts, col_trip = st.columns([1.3, 1])
with col_alerts:
    alerts = data_store.load("safety_alerts")
    open_alerts = alerts[alerts["status"].isin(analytics.OPEN_ALERT_STATUSES)].sort_values("timestamp", ascending=False).head(5)
    if open_alerts.empty:
        notice("ok", "No outstanding alerts in the current data.")
    for a in open_alerts.itertuples():
        show(f'''
        <div class="card"><div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
        <b>{esc(a.alert_id)} &middot; {esc(a.category)}</b><span>{severity_badge(a.severity)} {status_badge(a.status)}</span></div>
        <div style="margin:6px 0">{esc(a.description)}</div>
        <div class="small">{esc(a.truck_id)} &middot; {esc(a.timestamp)} &middot; {esc(a.record_type)}</div></div>
        ''')
with col_trip:
    trips = data_store.load("trips")
    featured = trips[(trips["truck_id"] == "TRK-003") & trips["is_hazardous"]]
    if featured.empty:
        featured = trips[trips["is_hazardous"]]
    if featured.empty:
        notice("info", "No hazardous cargo trip in the current data.")
    else:
        t = featured.iloc[0]
        driver = drivers[drivers["driver_id"] == t["driver_id"]]
        driver_name = driver["name"].iloc[0] if not driver.empty else t["driver_id"]
        outstanding = len(analytics.outstanding_cargo_items(t["trip_id"]))
        card(f'Featured demonstration trip {t["trip_id"]}', [
            ("Cargo", esc(t["cargo_type"])), ("Load", f'{int(t["cargo_load_kg"]):,} kg'),
            ("Truck / driver", f'{esc(t["truck_id"])} / {esc(driver_name)}'),
            ("Route", f'{esc(t["origin"])} \u2192 {esc(t["destination"])} ({esc(t["route_ref"])})'),
            ("Status", status_badge(t["status"])), ("Outstanding review items", str(outstanding)),
        ], feature=True)
        st.caption("Fictional demonstration scenario. Open the Hazardous Cargo page for details.")

section_title("Fleet snapshot")
fleet = analytics.fleet_overview()
f1, f2 = st.columns(2)
status_filter = f1.multiselect("Vehicle status", sorted(fleet["status"].unique()), default=sorted(fleet["status"].unique()), key="ov_status")
risk_filter = f2.multiselect("Assessed driver risk", sorted(fleet["risk_category"].unique()), default=sorted(fleet["risk_category"].unique()), key="ov_risk")
view = fleet[fleet["status"].isin(status_filter) & fleet["risk_category"].isin(risk_filter)]
if view.empty:
    notice("info", "No trucks match the selected filters.")
else:
    st.dataframe(view[["truck_id", "vehicle_type", "driver_name", "status", "inspection_status", "cargo_type", "risk_category", "location_name"]]
                 .rename(columns=lambda c: c.replace("_", " ").title()), hide_index=True)

section_title("Operations at a glance")
show(f'''
<div class="gallery">
<div class="imgcard">{img_tag("images/depot.jpg", "Illustration of a freight depot at night with trucks parked at loading bays")}<div class="cap"><b>Depot operations</b><span>Fleet readiness and inspections before dispatch.</span></div></div>
<div class="imgcard">{img_tag("images/highway.jpg", "Illustration of a national highway with an N2 gantry sign")}<div class="cap"><b>Route awareness</b><span>An illustrative N2 corridor with simulated deviation checks.</span></div></div>
<div class="imgcard">{img_tag("images/tanker.jpg", "Illustration of a road tanker with a hazard diamond")}<div class="cap"><b>Tanker transport</b><span>Hazardous cargo documentation and containment review.</span></div></div>
</div>
''')
footer()
