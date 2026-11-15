"""Sign-in page."""
import streamlit as st

import config
from components.images import img_tag
from components.layout import prototype_notice, show
from core.auth import AUTH_ERROR_MESSAGE, authenticate

show(f'''
<div class="tg-hero">
<div class="copy">
<div class="brand">{img_tag("icons/logo.png", "TruckGuard AI logo")}<div class="wordmark">TRUCKGUARD <b>AI</b></div></div>
<h1>Welcome to TruckGuard AI</h1>
<div class="tagline">{config.TAGLINE}</div>
<p>Sign in to access fleet safety information and decision-support tools.</p>
</div>
<div class="pic">{img_tag("images/hero.jpg", "Heavy-duty truck on a highway at dusk")}</div>
</div>
''')

_, form_column, _ = st.columns([1, 1.25, 1])
with form_column:
    with st.container(border=True):
        st.subheader("Sign in")
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

        if submitted:
            user = authenticate(username, password)
            if user is None:
                st.error(AUTH_ERROR_MESSAGE)
            else:
                st.session_state["auth"] = {
                    field: user.get(field, "")
                    for field in ("user_id", "username", "display_name", "role", "driver_id")
                }
                st.rerun()

        prototype_notice()
