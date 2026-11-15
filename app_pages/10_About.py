"""About TruckGuard AI."""
import streamlit as st

import config
from components.images import img_tag
from components.layout import esc, footer, notice, page_header, section_title, show, synthetic_notice

page_header("About TruckGuard AI", "An AI-assisted fleet safety and hazardous cargo decision-support prototype.",
            "images/tanker.jpg", "Illustration of a road tanker with a hazard diamond")
notice("info", config.PROTOTYPE_NOTICE, "Prototype.")

section_title("Why this project exists")
st.markdown(
    "On 24 December 2022 an LPG road tanker caught beneath a low railway bridge in Boksburg, Gauteng, exploded close to a hospital and homes. "
    "Dozens of people died (reported as 41 in January 2023) and many more were injured. The loss was felt across South Africa.\n\n"
    "TruckGuard AI is a student-style exploration of how better information (about drivers, vehicles, cargo documentation and routes) could help "
    "people spot risks earlier and ask the right questions before a journey. It makes **no claim** that such a system would have prevented that "
    "event. Transport safety depends on trained people, sound procedures, inspections, regulation and emergency response."
)

section_title("What is implemented and what is demonstration")
st.markdown(
    "| Area | Status |\n|---|---|\n"
    "| Driver risk model (Random Forest, scikit-learn) | Implemented, trained on **synthetic** data |\n"
    "| Fleet, driver, trip, alert and inspection records | Implemented as **fictional demo data**, editable and saved locally |\n"
    "| Hazardous cargo checklist | Implemented as **demo fields**, not real compliance records |\n"
    "| Route map and corridor check | **Illustrative** schematic route and a simulation |\n"
    "| CSV and PDF reports | Implemented |\n"
    "| Live GPS, telematics, traffic, weather, road closures | **Not implemented** |\n"
    "| Local demo login and role-based page access | Implemented; no external identity provider |"
)

section_title("Technology")
st.markdown("Python, Streamlit, scikit-learn (Random Forest), Pandas, NumPy, Plotly, Folium and streamlit-folium, with reportlab for PDF export. "
            "All data are CSV files; no external services are needed to run the demonstration (map tiles need internet).")

section_title("Responsible use")
st.markdown(
    "- Scores are decision support and need human review. They must not be used to penalise, dismiss or block a driver.\n"
    "- No sensitive personal attributes are used. No real personal data is included.\n"
    "- Checklists and hazard notes are general information, not a legal compliance determination.\n"
    "- Illustrations are original artwork made for this project; the hero image is the project's own artwork."
)

section_title("Future improvements (not yet built)")
st.markdown("GPS and telematics integration, live tracking, weather and road conditions, structure-clearance and restriction data in route checks, driver training "
            "recommendations, maintenance forecasting, a database, deployment-grade identity management, and validation on legitimate real-world data.")

show(f'<div class="card"><h4>Credits</h4><div class="row"><span>Author</span><span>{esc(config.AUTHOR)}</span></div>'
     f'<div class="row"><span>Repository</span><span><a href="{config.REPO_URL}" target="_blank" rel="noopener noreferrer">{esc(config.REPO_URL)}</a></span></div></div>')
footer()
