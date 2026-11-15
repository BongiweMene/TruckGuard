"""Hazardous cargo monitoring."""
import streamlit as st

import config
from components.layout import card, esc, footer, human_review_notice, notice, page_header, section_title, show, synthetic_notice
from components.risk_badges import risk_badge, status_badge
from core import analytics, data_store, fleet_ops

page_header("Hazardous Cargo Monitoring", "Review declared cargo, documentation fields and outstanding items for hazardous trips.",
            "images/hazard.jpg", "Illustration of hazard diamonds and drums")
synthetic_notice()
notice("warn", "A complete checklist does not show legal compliance. Documents, permits, certificates and inspections must be verified "
               "by qualified people against the applicable dangerous-goods requirements. No real records are held here.", "Compliance.")

trips = data_store.load("trips")
haz = trips[trips["is_hazardous"]]
if haz.empty:
    notice("info", "No hazardous cargo trips in the current data.")
    footer()
    st.stop()

drivers = analytics.driver_assessments()
fleet = data_store.load("trucks")
labels = {r.trip_id: f"{r.trip_id} \u2013 {r.cargo_type} ({r.truck_id})" for r in haz.itertuples()}
default_index = list(labels).index("TRP-1001") if "TRP-1001" in labels else 0
trip_id = st.selectbox("Select a demonstration cargo trip", list(labels), index=default_index, format_func=labels.get, key="hz_trip")
t = haz[haz["trip_id"] == trip_id].iloc[0]
driver = drivers[drivers["driver_id"] == t["driver_id"]]
truck = fleet[fleet["truck_id"] == t["truck_id"]]
driver_name = driver["name"].iloc[0] if not driver.empty else "Unassigned"
risk_cat = driver["risk_category"].iloc[0] if not driver.empty else "Not assessed"
insp = truck["inspection_status"].iloc[0] if not truck.empty else "Unknown"

checks = data_store.load("cargo_checks")
checks = checks[checks["trip_id"] == trip_id]
outstanding = checks[checks["status"] != "Complete"]
missing = checks[checks["status"] == "Missing"]

a, b, c = st.columns(3)
with a:
    card("Cargo", [("Type", esc(t["cargo_type"])), ("Class", esc(t["cargo_class"])), ("Load", f'{int(t["cargo_load_kg"]):,} kg'),
                   ("Declared risk", esc(t["declared_risk"]))], feature=True)
with b:
    card("Trip", [("Trip", esc(t["trip_id"])), ("Origin", esc(t["origin"])), ("Destination", esc(t["destination"])),
                  ("Route reference", esc(t["route_ref"])), ("Status", status_badge(t["status"]))])
with c:
    card("People and vehicle", [("Truck", esc(t["truck_id"])), ("Driver (fictional)", esc(driver_name)),
                                ("Assessed driver risk", risk_badge(risk_cat)), ("Inspection status", status_badge(insp))])

if checks.empty:
    notice("warn", "No checklist information is recorded for this trip. Required information is missing.")
if not missing.empty:
    notice("danger", f"{len(missing)} required demonstration field(s) are MISSING: " + "; ".join(missing["item"]) +
           ". Resolve these before relying on this record.", "Missing information.")
if risk_cat in ("Elevated", "High"):
    notice("warn", f"The assigned driver's model assessment is {risk_cat}. A qualified person should review the assignment. "
                   "The model does not decide who may drive.", "Review recommended.")
if insp in ("Due", "Overdue", "Failed", "Incomplete"):
    notice("warn", f"The vehicle's inspection status is {insp}.", "Inspection.")

section_title("Safety checklist and documentation (demonstration fields)")
if not checks.empty:
    done, total = int((checks["status"] == "Complete").sum()), len(checks)
    st.progress(done / total, text=f"{done} of {total} items marked complete")
    rows = "".join(
        f'<tr><td style="padding:6px 8px">{esc(r.item)}</td><td style="padding:6px 8px">{status_badge(r.status)}</td>'
        f'<td style="padding:6px 8px;color:#53617A">{esc(r.note)}</td></tr>' for r in checks.itertuples())
    show(f'<div class="card"><table style="width:100%;border-collapse:collapse;color:#0F1B33">'
         f'<tr style="text-align:left;border-bottom:1px solid #DDE3EE"><th style="padding:6px 8px">Item</th><th style="padding:6px 8px">Status</th><th style="padding:6px 8px">Note</th></tr>{rows}</table></div>')
    section_title("Outstanding review items")
    if outstanding.empty:
        notice("ok", "All demonstration checklist items are marked complete. This is not a statement of legal compliance.")
    else:
        st.dataframe(outstanding[["item", "status", "note"]].rename(columns=str.title), hide_index=True)

    with st.expander("Update a checklist item (demonstration)"):
        with st.form("hz_update"):
            item = st.selectbox("Item", checks["item"].tolist())
            new_status = st.selectbox("New status", ["Complete", "Pending", "Missing", "Not applicable"])
            note = st.text_input("Note")
            go = st.form_submit_button("Save update")
        if go:
            errs = fleet_ops.update_cargo_check(trip_id, item, new_status, note)
            if errs:
                st.error("; ".join(errs))
            else:
                st.success("Checklist item updated (saved locally as a user-entered change).")
                st.rerun()

section_title("Hazard information")
cargo = str(t["cargo_type"]).lower()
if "hydrochloric" in cargo:
    show('''<div class="card"><h4>Hydrochloric acid: general hazard information</h4>
    <p>Hydrochloric acid is a corrosive liquid, and corrosives are commonly transported under dangerous-goods Class 8. The product's Safety Data Sheet (SDS) and transport document are the authoritative sources for classification and handling.</p>
    <ul>
    <li><b>Health:</b> corrosive to skin, eyes and airways; the fumes irritate the respiratory tract.</li>
    <li><b>Reactivity:</b> reacts with many metals to release flammable hydrogen gas, and can release toxic gas if mixed with some other chemicals such as bleach.</li>
    <li><b>Containment:</b> only suitably rated and compatible containment should be used, and it should be checked for condition and leaks.</li>
    <li><b>People:</b> trained handlers, suitable protective equipment and emergency information available in the cab.</li>
    <li><b>Procedures:</b> follow the SDS, your company's emergency procedure and the applicable dangerous-goods requirements. In an emergency, contact the emergency services.</li>
    </ul></div>''')
elif "diesel" in cargo or "flammable" in str(t["cargo_class"]).lower():
    show('''<div class="card"><h4>Flammable liquid: general hazard information</h4>
    <p>Diesel and similar fuels are flammable liquids. Check the SDS and transport document for the exact classification.</p>
    <ul><li><b>Fire:</b> vapour can ignite; keep ignition sources away during loading, unloading and any stop.</li>
    <li><b>Environment:</b> spills can contaminate soil and water; containment and spill-response arrangements matter.</li>
    <li><b>Procedures:</b> follow the SDS, your emergency procedure and the applicable dangerous-goods requirements.</li></ul></div>''')
else:
    notice("info", "No cargo-specific hazard panel is available for this cargo. Refer to the product's Safety Data Sheet.")
human_review_notice()
footer()
