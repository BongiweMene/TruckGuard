"""Session helpers for authentication and authorization."""
from __future__ import annotations

from typing import Any

import streamlit as st


def current_user() -> dict[str, Any] | None:
    user = st.session_state.get("auth")
    return user if isinstance(user, dict) else None


def require_role(*roles: str) -> dict[str, Any]:
    user = current_user()
    if user is None or user.get("role") not in roles:
        st.error("You do not have permission to access this page.")
        st.stop()
    return user


def logout() -> None:
    st.session_state.clear()
    st.rerun()
