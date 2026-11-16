"""Supabase connection for TruckGuard AI.

Credentials come from .streamlit/secrets.toml or environment variables.
Only the public *anon* key is ever used here. The service-role key must
never be placed in this application.

IMPORTANT: the client is stored per browser session (st.session_state),
NOT in st.cache_resource. A cached client would be shared by every user
of the app and would mix up their logins.
"""
import os
import streamlit as st

_CLIENT_KEY = "_sb_client"


def _setting(name, default=None):
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name.upper(), default)


def is_configured() -> bool:
    return bool(_setting("supabase_url") and _setting("supabase_anon_key"))


def demo_enabled() -> bool:
    return str(_setting("truckguard_demo", "")).strip().lower() in ("1", "true", "yes")


def get_client():
    """Return this browser session's Supabase client (created on first use)."""
    if not is_configured():
        raise RuntimeError("Supabase is not configured.")
    if _CLIENT_KEY not in st.session_state:
        from supabase import create_client
        st.session_state[_CLIENT_KEY] = create_client(
            _setting("supabase_url"), _setting("supabase_anon_key")
        )
    return st.session_state[_CLIENT_KEY]
