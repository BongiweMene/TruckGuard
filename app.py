"""TruckGuard AI - entry point and navigation.

Run with:  python -m streamlit run app.py
"""
import streamlit as st

import config
from components import sidebar, styles
from components.images import page_icon

st.set_page_config(page_title=f"{config.APP_NAME} | Fleet safety decision support", page_icon=page_icon(), layout="wide",
                   initial_sidebar_state="expanded")
styles.inject()

# Train/load the model once (a few seconds on the very first run, instant afterwards).
with st.spinner("Preparing the model (first run only)..."):
    from models import predict

    predict.load_model()

pages = [
    st.Page("app_pages/1_Overview.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("app_pages/2_Fleet_Management.py", title="Fleet Management", icon=":material/local_shipping:"),
    st.Page("app_pages/3_Driver_Risk.py", title="Driver Risk Assessment", icon=":material/person_check:"),
    st.Page("app_pages/4_Hazardous_Cargo.py", title="Hazardous Cargo", icon=":material/warning:"),
    st.Page("app_pages/5_Route_Intelligence.py", title="Route Intelligence", icon=":material/route:"),
    st.Page("app_pages/6_Safety_Inspections.py", title="Safety Inspections", icon=":material/fact_check:"),
    st.Page("app_pages/7_Alerts_Incidents.py", title="Alerts and Incidents", icon=":material/notifications_active:"),
    st.Page("app_pages/8_Model_Insights.py", title="AI Model Insights", icon=":material/psychology:"),
    st.Page("app_pages/9_Reports.py", title="Reports", icon=":material/download:"),
    st.Page("app_pages/10_About.py", title="About TruckGuard AI", icon=":material/info:"),
]
navigation = st.navigation(pages)
sidebar.render()
navigation.run()
