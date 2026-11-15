"""Sidebar: brand, status and data controls (navigation itself is provided by st.navigation)."""
import streamlit as st

import config
from components.images import img_tag
from components.layout import show
from core import data_store
from core.session import current_user, logout


def render() -> None:
    with st.sidebar:
        user = current_user()
        if user is not None:
            with st.container(border=True):
                st.caption(f'Signed in as {user.get("display_name", "")} ({user.get("role", "")})')
                if st.button("Sign out", key="sign_out", width="stretch"):
                    logout()

        show(f'''
        <div style="display:flex;align-items:center;gap:10px;margin:2px 0 4px 0">
        {img_tag("icons/logo.png", "TruckGuard AI logo", style="width:42px;height:42px")}
        <div><div style="font-weight:800;letter-spacing:.12em;font-size:1.0rem">TRUCKGUARD <span style="color:{config.ORANGE}">AI</span></div>
        <div style="font-size:.78rem;opacity:.8">{config.TAGLINE}</div></div></div>
        ''')
        st.caption("AI-assisted safety decision-support prototype. Demonstration data only.")
        st.divider()
        modified = data_store.any_modified()
        st.caption("Data: your edits are saved locally." if modified else "Data: original demonstration set.")
        confirm = st.checkbox("Confirm reset", key="reset_confirm", help="Restores the original demonstration data.")
        if st.button("Reset demo data", disabled=not confirm, key="reset_button"):
            data_store.reset_all()
            st.session_state["reset_confirm"] = False
            st.toast("Demonstration data restored.")
            st.rerun()
