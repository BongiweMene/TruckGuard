"""TruckGuard AI - entry point and role-based navigation.

Run with:  python -m streamlit run app.py
"""
import streamlit as st

import config
from components import sidebar, styles
from components.images import page_icon
from core.session import require_role

st.set_page_config(
    page_title=f"{config.APP_NAME} | Fleet safety decision support",
    page_icon=page_icon(),
    layout="wide",
    initial_sidebar_state="expanded",
)
styles.inject()

if "auth" not in st.session_state:
    navigation = st.navigation(
        [st.Page("app_pages/login.py", title="Sign in", icon=":material/login:")]
    )
    navigation.run()
    st.stop()

user = require_role(*config.ROLES)

if user["role"] == config.ROLE_FLEET_MANAGER:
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
else:
    pages = [
        st.Page("app_pages/10_About.py", title="About TruckGuard AI", icon=":material/info:")
    ]

with st.spinner("Preparing the model (first run only)..."):
    from models import predict

    predict.load_model()

navigation = st.navigation(pages)
sidebar.render()
navigation.run()
