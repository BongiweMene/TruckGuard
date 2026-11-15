"""Reports and exports."""
from datetime import datetime

import streamlit as st

import config
from components.layout import footer, notice, page_header, section_title, synthetic_notice
from core import data_store, reports

page_header("Reports and Documentation", "Download CSV reports and a one-page summary. Every report states when it was generated and where its data came from.")
synthetic_notice()
origin = config.ORIGIN_USER if data_store.any_modified() else config.ORIGIN_DEMO
notice("info", f"Current data origin: {origin}. Edited records are marked '{config.ORIGIN_USER}' inside each file.")

stamp = datetime.now().strftime("%Y%m%d_%H%M")
items = [
    ("Fleet summary", "fleet_summary", reports.fleet_summary_frame),
    ("Driver risk assessment", "driver_risk_assessment", reports.driver_risk_frame),
    ("Hazardous cargo trip summary", "hazardous_cargo_trips", reports.hazardous_trip_frame),
    ("Safety inspection summary", "safety_inspections", reports.inspection_frame),
    ("Alert register", "alert_register", reports.alert_frame),
]
for title, slug, builder in items:
    df = builder()
    section_title(title)
    c1, c2 = st.columns([3, 1])
    with c1:
        with st.expander(f"Preview ({len(df)} rows)"):
            if df.empty:
                st.info("No records to show.")
            else:
                st.dataframe(df, hide_index=True)
    with c2:
        st.download_button("Download CSV", data=reports.to_csv_bytes(title, df), file_name=f"truckguard_{slug}_{stamp}.csv",
                           mime="text/csv", key=f"dl_{slug}")

section_title("One-page summary (PDF)")
pdf = reports.pdf_summary_bytes()
if pdf is None:
    notice("warn", "PDF export needs the 'reportlab' package. Run: pip install -r requirements.txt")
else:
    st.download_button("Download PDF summary", data=pdf, file_name=f"truckguard_summary_{stamp}.pdf", mime="application/pdf", key="dl_pdf")
st.caption("The driver risk report carries the reminder that assessments are decision support and need human review.")
footer()
