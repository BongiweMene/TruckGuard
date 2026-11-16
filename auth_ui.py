"""Login and registration screens for TruckGuard AI (driver and fleet manager)."""
from pathlib import Path
import streamlit as st

from core import auth
from core.supabase_client import is_configured, demo_enabled

LOGIN_IMAGE = Path(__file__).resolve().parent / "assets" / "truckguard_login.png"

LICENCE_CATEGORIES = ["EC (Articulated)", "EC1", "C (Heavy rigid)", "C1", "Other"]


def _setup_help():
    st.error("TruckGuard is not connected to Supabase yet.")
    st.markdown(
        "Add your project details to `.streamlit/secrets.toml` "
        "(see `.streamlit/secrets.toml.example`) and run "
        "`supabase/migrations/001_auth_roles.sql` in the Supabase SQL editor. "
        "Full steps are in `SETUP_AUTH.md`."
    )


def _show_error(exc):
    st.error(str(exc))


def _login_form(role):
    with st.form(f"login_{role}"):
        email = st.text_input("Email address", key=f"{role}_login_email")
        password = st.text_input("Password", type="password", key=f"{role}_login_pw")
        st.checkbox("Remember me", key=f"{role}_remember",
                    help="Staying signed in after closing the browser is added in a later phase.")
        go = st.form_submit_button("Log in", type="primary", use_container_width=True)
    if go:
        try:
            auth.sign_in(email, password, role)
            st.rerun()
        except auth.AuthError as exc:
            _show_error(exc)


def _reset_form(role):
    with st.form(f"reset_{role}"):
        email = st.text_input("Account email", key=f"{role}_reset_email")
        go = st.form_submit_button("Send reset link", use_container_width=True)
    if go:
        try:
            auth.send_password_reset(email)
            st.success("If an account exists for that address, a reset link is on its way.")
        except auth.AuthError as exc:
            _show_error(exc)


def _driver_register():
    with st.form("register_driver"):
        c1, c2 = st.columns(2)
        full_name = c1.text_input("Full name")
        phone = c2.text_input("Phone number")
        email = c1.text_input("Email address", key="drv_reg_email")
        driver_code = c2.text_input("Driver ID")
        password = c1.text_input("Password (min. 8 characters)", type="password", key="drv_reg_pw")
        confirm = c2.text_input("Confirm password", type="password", key="drv_reg_pw2")
        licence_number = c1.text_input("Driver's licence number")
        licence_expiry = c2.date_input("Licence expiry date", value=None)
        licence_category = c1.selectbox("Licence category", LICENCE_CATEGORIES)
        vehicle = c2.text_input("Assigned vehicle (registration or truck ID)",
                                help="Your fleet manager confirms the final assignment.")
        ec_name = c1.text_input("Emergency contact name")
        ec_phone = c2.text_input("Emergency contact phone")
        go = st.form_submit_button("Create driver account", type="primary", use_container_width=True)
    if go:
        try:
            auth.sign_up_driver(email, password, confirm, {
                "full_name": full_name, "phone": phone, "driver_code": driver_code,
                "licence_number": licence_number, "licence_expiry": licence_expiry,
                "licence_category": licence_category, "requested_vehicle": vehicle,
                "emergency_contact_name": ec_name, "emergency_contact_phone": ec_phone,
            })
            st.success("Account created. Check your email and click the verification link, then log in.")
        except auth.AuthError as exc:
            _show_error(exc)


def _manager_register():
    st.info("Fleet manager accounts are admin-authorised. Register with the email address "
            "your administrator invited.")
    with st.form("register_manager"):
        c1, c2 = st.columns(2)
        full_name = c1.text_input("Full name", key="mgr_name")
        contact = c2.text_input("Contact number", key="mgr_contact")
        email = c1.text_input("Company email (the invited address)", key="mgr_reg_email")
        password = c1.text_input("Password (min. 8 characters)", type="password", key="mgr_reg_pw")
        confirm = c2.text_input("Confirm password", type="password", key="mgr_reg_pw2")
        go = st.form_submit_button("Create fleet manager account", type="primary",
                                   use_container_width=True)
    if go:
        try:
            auth.sign_up_manager(email, password, confirm,
                                 {"full_name": full_name, "contact_number": contact})
            st.success("Account created. Check your email and click the verification link, then log in.")
        except auth.AuthError as exc:
            _show_error(exc)


def _role_panel(role):
    tabs = st.tabs(["Log in", "Create account", "Forgot password"])
    with tabs[0]:
        _login_form(role)
    with tabs[1]:
        _driver_register() if role == "driver" else _manager_register()
    with tabs[2]:
        _reset_form(role)


def render_auth_page():
    st.markdown(
        "<h1 style='text-align:center;margin-bottom:0'>🚛 TruckGuard "
        "<span style='color:#1687ff'>AI</span></h1>"
        "<p style='text-align:center;color:#8198ac'>Fleet safety &amp; hazardous cargo monitoring</p>",
        unsafe_allow_html=True,
    )
    left, right = st.columns([1, 1.2], gap="large")
    with left:
        if LOGIN_IMAGE.exists():
            st.image(str(LOGIN_IMAGE), use_container_width=True)
    with right:
        if not is_configured():
            if not demo_enabled():
                _setup_help()
                return
            st.warning("DEMO MODE — Supabase is not configured. No real authentication, "
                       "and all data on screen is simulated.")
        if is_configured():
            driver_tab, manager_tab = st.tabs(["🚛 Driver", "👨‍💼 Fleet Manager"])
            with driver_tab:
                _role_panel("driver")
            with manager_tab:
                _role_panel("manager")
        if demo_enabled():
            st.markdown("---")
            st.caption("Demo access (simulated data, no account needed)")
            d1, d2 = st.columns(2)
            if d1.button("Enter demo as Driver", use_container_width=True):
                auth.demo_sign_in("driver"); st.rerun()
            if d2.button("Enter demo as Fleet Manager", use_container_width=True):
                auth.demo_sign_in("manager"); st.rerun()
