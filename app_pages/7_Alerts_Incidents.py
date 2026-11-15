"""Alerts and incident register (fictional demonstration records plus user-entered ones)."""
import streamlit as st

import config
from components.layout import card, esc, footer, notice, page_header, section_title, show, synthetic_notice
from components.metrics import kpi_row
from components.risk_badges import severity_badge, severity_text, status_badge
from core import data_store, fleet_ops
from core.validation import ALERT_STATUSES

page_header("Alerts and Incidents", "Filter, review and follow up on safety alerts.")
synthetic_notice()
notice("info", "Alert types are labelled: 'Simulated alert' (generated for the demo), 'Historical demonstration example' "
               "(invented past examples) and 'User-entered' (added by you). None describes a real event.", "Record types.")

alerts = data_store.load("safety_alerts")
open_count = int(alerts["status"].isin(["Open", "Under review"]).sum())
kpi_row([
    {"label": "Total alerts", "value": len(alerts)},
    {"label": "Open or under review", "value": open_count, "color": config.AMBER},
    {"label": "High or critical (open)", "value": int((alerts["status"].isin(["Open", "Under review"]) & alerts["severity"].isin(["High", "Critical"])).sum()), "color": config.RED},
    {"label": "Resolved", "value": int((alerts["status"] == "Resolved").sum()), "color": config.GREEN},
])

f1, f2, f3, f4 = st.columns(4)
sev = f1.multiselect("Severity", config.SEVERITY_LEVELS, key="al_sev")
cat = f2.multiselect("Category", sorted(alerts["category"].unique()), key="al_cat")
sta = f3.multiselect("Status", ALERT_STATUSES, key="al_sta")
rec = f4.multiselect("Record type", sorted(alerts["record_type"].unique()), key="al_rec")

view = alerts.copy()
for column, chosen in (("severity", sev), ("category", cat), ("status", sta), ("record_type", rec)):
    if chosen:
        view = view[view[column].isin(chosen)]
view = view.sort_values("timestamp", ascending=False)

st.caption(f"Showing {len(view)} of {len(alerts)} alerts.")
if view.empty:
    notice("info", "No alerts match the selected filters.")
else:
    table = view[["alert_id", "timestamp", "truck_id", "driver_id", "category", "severity", "status", "record_type", "description"]].copy()
    table["severity"] = table["severity"].map(severity_text)
    st.dataframe(table.rename(columns=lambda c: c.replace("_", " ").title()), hide_index=True)

    section_title("Review an alert")
    pick = st.selectbox("Alert", view["alert_id"].tolist(), key="al_pick")
    a = alerts[alerts["alert_id"] == pick].iloc[0]
    show(f'''<div class="card feature"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px">
    <h4>{esc(a["alert_id"])} &middot; {esc(a["category"])}</h4><span>{severity_badge(a["severity"])} {status_badge(a["status"])}</span></div>
    <p>{esc(a["description"])}</p>
    <div class="row"><span>Truck / driver</span><span>{esc(a["truck_id"])} / {esc(a["driver_id"])}</span></div>
    <div class="row"><span>Date and time</span><span>{esc(a["timestamp"])}</span></div>
    <div class="row"><span>Record type</span><span>{esc(a["record_type"])}</span></div>
    <div class="row"><span>Recommended follow-up</span><span>{esc(a["recommended_follow_up"])}</span></div>
    <div class="row"><span>Resolution notes</span><span>{esc(a["resolution_notes"] or "None yet")}</span></div></div>''')
    with st.form(f"al_update_{pick}"):
        new_status = st.selectbox("Review status", ALERT_STATUSES, index=ALERT_STATUSES.index(a["status"]) if a["status"] in ALERT_STATUSES else 0)
        notes = st.text_area("Follow-up / resolution notes", value=a["resolution_notes"])
        go = st.form_submit_button("Save review")
    if go:
        errors = fleet_ops.update_alert(pick, new_status, notes)
        if errors:
            for e in errors:
                st.error(e)
        else:
            st.success("Alert updated.")
            st.rerun()

with st.expander("Add an alert (user-entered)"):
    trucks = data_store.load("trucks")
    with st.form("al_add"):
        c1, c2 = st.columns(2)
        truck = c1.selectbox("Truck", trucks["truck_id"].tolist() if not trucks.empty else [""], key="al_add_truck")
        category = c2.selectbox("Category", ["Driver behaviour", "Vehicle", "Route", "Cargo documentation", "Inspection", "Other"])
        severity = c1.selectbox("Severity", config.SEVERITY_LEVELS, index=1)
        description = st.text_area("Description")
        follow = st.text_input("Recommended follow-up")
        add = st.form_submit_button("Add alert")
    if add:
        if not description.strip():
            st.error("A description is required.")
        elif not truck:
            st.error("Select a truck.")
        else:
            drv = trucks.loc[trucks["truck_id"] == truck, "assigned_driver_id"].iloc[0]
            new_id = fleet_ops.add_alert(truck, drv, category, severity, description, follow)
            st.success(f"Alert {new_id} added.")
            st.rerun()
footer()
