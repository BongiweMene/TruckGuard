"""Safety inspections (prototype checklist, not an official inspection standard)."""
from datetime import date

import streamlit as st

import config
from components.layout import card, esc, footer, notice, page_header, section_title, show, synthetic_notice
from components.risk_badges import status_badge
from core import analytics, data_store, fleet_ops
from core.validation import CHECK_RESULTS, derive_inspection_status

ITEMS = ["Vehicle condition", "Tyres", "Braking system", "Lights and indicators",
         "Required documentation", "Cargo containment checks", "Safety equipment", "Driver readiness review"]

page_header("Safety Inspections", "Review inspection status and record a completed demonstration inspection.",
            "images/inspection.jpg", "Illustration of a tanker beside an inspection checklist")
synthetic_notice()
notice("warn", "This checklist is a prototype. It is not an exhaustive or official inspection standard and does not replace statutory "
               "inspections or the judgement of qualified inspectors.", "Prototype checklist.")

trucks = data_store.load("trucks")
if trucks.empty:
    notice("info", "No vehicles to inspect. Add a vehicle on the Fleet Management page.")
    footer()
    st.stop()

awaiting = trucks[trucks["inspection_status"].isin(analytics.AWAITING_INSPECTION)]
if awaiting.empty:
    notice("ok", "No trucks are currently awaiting inspection.")
else:
    notice("warn", "Awaiting inspection: " + ", ".join(f'{r.truck_id} ({r.inspection_status})' for r in awaiting.itertuples()), "Action needed.")

truck_id = st.selectbox("Truck", trucks["truck_id"].tolist(), key="si_truck")
truck = trucks[trucks["truck_id"] == truck_id].iloc[0]
history = data_store.load("inspections")
history = history[history["truck_id"] == truck_id].sort_values("date", ascending=False)
latest_items = data_store.load("inspection_items")
latest_items = latest_items[latest_items["truck_id"] == truck_id]

a, b = st.columns(2)
with a:
    card(f"{truck_id}: current status", [("Inspection status", status_badge(truck["inspection_status"])),
                                         ("Last recorded inspection", esc(history["date"].iloc[0]) if not history.empty else "None recorded"),
                                         ("Inspector", esc(history["inspector"].iloc[0]) if not history.empty else "n/a")], feature=True)
with b:
    outstanding = latest_items[latest_items["result"] != "Pass"]
    if latest_items.empty:
        notice("info", "No checklist results recorded for this truck yet.")
    elif outstanding.empty:
        notice("ok", "All items on the latest recorded checklist are marked Pass.")
    else:
        st.markdown("**Outstanding issues from the latest checklist**")
        st.dataframe(outstanding[["item", "result", "notes"]].rename(columns=str.title), hide_index=True)

section_title("Record a completed inspection")
with st.form(f"si_form_{truck_id}"):
    c1, c2 = st.columns(2)
    inspector = c1.text_input("Inspector name (demonstration)", placeholder="Demo Inspector C")
    inspected_on = c2.date_input("Inspection date", value=date.today(), max_value=date.today())
    st.caption("Each item starts as 'Not checked' so nothing is passed by default.")
    results, item_notes = {}, {}
    cols = st.columns(2)
    for i, item in enumerate(ITEMS):
        with cols[i % 2]:
            results[item] = st.selectbox(item, CHECK_RESULTS, index=2, key=f"si_{truck_id}_{item}")
    notes = st.text_area("Notes (required if any item fails)", key=f"si_notes_{truck_id}")
    preview = derive_inspection_status(results)
    submitted = st.form_submit_button("Record inspection")

if submitted:
    errors, inspection_id = fleet_ops.record_inspection(truck_id, inspector, inspected_on, results,
                                                        {k: notes for k, v in results.items() if v == "Fail"}, notes)
    if errors:
        for e in errors:
            st.error(e)
    else:
        st.success(f"Inspection {inspection_id} recorded with status '{derive_inspection_status(results)}'. Truck status updated.")
        st.rerun()

section_title("Inspection history")
if history.empty:
    notice("info", "No inspections recorded for this truck.")
else:
    st.dataframe(history.rename(columns=lambda c: c.replace("_", " ").title()), hide_index=True)
footer()
