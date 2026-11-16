"""Authentication, role checks and session handling for TruckGuard AI.

The user's role is read from the database (public.profiles), which only the
signup trigger can write. It is never taken from anything the browser sends.
"""
import re
import streamlit as st

from core.supabase_client import get_client, demo_enabled

ROLE_LABEL = {"driver": "Driver", "manager": "Fleet Manager"}
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(Exception):
    """An error that is safe to show to the user."""


# ------------------------------------------------------------------
# Session state helpers
# ------------------------------------------------------------------

def _set_session(user_id, email, role, profile, demo=False):
    st.session_state.auth_user = {
        "id": user_id, "email": email, "role": role,
        "profile": profile, "demo": demo,
    }
    # Keep the keys the original app.py already uses.
    st.session_state.logged_in = True
    st.session_state.user_role = role


def _clear_session():
    for key in ("auth_user", "_sb_client"):
        st.session_state.pop(key, None)
    st.session_state.logged_in = False
    st.session_state.user_role = None


def current_user():
    return st.session_state.get("auth_user")


def is_authenticated() -> bool:
    return current_user() is not None


def display_name() -> str:
    user = current_user() or {}
    return (user.get("profile") or {}).get("full_name") or user.get("email") or "User"


# ------------------------------------------------------------------
# Validation
# ------------------------------------------------------------------

def _check_email(email):
    email = (email or "").strip().lower()
    if not _EMAIL_RE.match(email):
        raise AuthError("Please enter a valid email address.")
    return email


def _check_password(password):
    if len(password or "") < 8:
        raise AuthError("Password must be at least 8 characters long.")
    return password


def _require(values: dict):
    missing = [label for label, v in values.items() if not str(v or "").strip()]
    if missing:
        raise AuthError("Please complete: " + ", ".join(missing) + ".")


# ------------------------------------------------------------------
# Sign in / out
# ------------------------------------------------------------------

def _friendly(exc: Exception) -> str:
    text = str(exc).lower()
    if "email not confirmed" in text:
        return "Your email address is not verified yet. Please open the verification link we emailed you."
    if "invalid login" in text or "invalid credentials" in text:
        return "Incorrect email or password."
    if "already registered" in text or "already been registered" in text:
        return "An account with this email already exists."
    if "invitation" in text:
        return "Fleet manager registration requires an invitation from an administrator."
    if "rate limit" in text:
        return "Too many attempts. Please wait a few minutes and try again."
    return "Something went wrong. Please try again."


def sign_in(email, password, expected_role):
    """Sign in and enforce that the account matches the login page used."""
    email = _check_email(email)
    _require({"Password": password})
    client = get_client()
    try:
        result = client.auth.sign_in_with_password({"email": email, "password": password})
    except Exception as exc:
        raise AuthError(_friendly(exc))

    user = result.user
    try:
        rows = client.table("profiles").select("*").eq("id", user.id).limit(1).execute().data
    except Exception:
        rows = []
    if not rows:
        client.auth.sign_out()
        _clear_session()
        raise AuthError("This account has no TruckGuard profile. Please contact your administrator.")

    profile = rows[0]
    if profile["role"] != expected_role:
        client.auth.sign_out()
        _clear_session()
        other = ROLE_LABEL[profile["role"]]
        raise AuthError(f"This is a {other} account. Please use the {other} login.")

    _set_session(user.id, user.email, profile["role"], profile)


def sign_out():
    if st.session_state.get("_sb_client") is not None:
        try:
            st.session_state["_sb_client"].auth.sign_out()
        except Exception:
            pass
    _clear_session()


def restore_session():
    """Called on every rerun. Drops the user if their Supabase session expired."""
    user = current_user()
    if not user or user.get("demo"):
        return
    try:
        session = get_client().auth.get_session()   # refreshes the token if needed
    except Exception:
        session = None
    if session is None:
        _clear_session()


def require_role(*roles):
    """Stop the page unless the signed-in user has one of the roles."""
    user = current_user()
    if not user or user["role"] not in roles:
        st.error("You do not have permission to view this page.")
        st.stop()


# ------------------------------------------------------------------
# Registration and password reset
# ------------------------------------------------------------------

def sign_up_driver(email, password, confirm, data: dict):
    email = _check_email(email)
    _check_password(password)
    if password != confirm:
        raise AuthError("Passwords do not match.")
    _require({
        "Full name": data.get("full_name"), "Phone number": data.get("phone"),
        "Driver ID": data.get("driver_code"),
        "Licence number": data.get("licence_number"),
        "Licence category": data.get("licence_category"),
        "Emergency contact name": data.get("emergency_contact_name"),
        "Emergency contact phone": data.get("emergency_contact_phone"),
    })
    if not data.get("licence_expiry"):
        raise AuthError("Please enter the licence expiry date.")
    meta = {k: (v.isoformat() if hasattr(v, "isoformat") else (v or "")) for k, v in data.items()}
    meta["role"] = "driver"
    _sign_up(email, password, meta)


def sign_up_manager(email, password, confirm, data: dict):
    email = _check_email(email)
    _check_password(password)
    if password != confirm:
        raise AuthError("Passwords do not match.")
    _require({"Full name": data.get("full_name"), "Contact number": data.get("contact_number")})
    meta = {"role": "manager", **{k: v or "" for k, v in data.items()}}
    _sign_up(email, password, meta)


def _sign_up(email, password, meta):
    client = get_client()
    try:
        client.auth.sign_up({"email": email, "password": password, "options": {"data": meta}})
    except Exception as exc:
        # Supabase hides trigger messages behind "Database error saving new user".
        if meta.get("role") == "manager" and "database error" in str(exc).lower():
            raise AuthError("Fleet manager registration requires an invitation from an administrator "
                            "for this email address.")
        raise AuthError(_friendly(exc))
    try:  # if email confirmation is off, sign_up opens a session: close it
        client.auth.sign_out()
    except Exception:
        pass


def send_password_reset(email):
    email = _check_email(email)
    try:
        get_client().auth.reset_password_for_email(email)
    except Exception:
        pass  # never reveal whether an address has an account


# ------------------------------------------------------------------
# Demo mode (off unless truckguard_demo is enabled; clearly labelled)
# ------------------------------------------------------------------

def demo_sign_in(role):
    if not demo_enabled():
        raise AuthError("Demo mode is not enabled.")
    name = "Lerato Maseko" if role == "driver" else "Demo Fleet Manager"
    _set_session("demo-" + role, f"demo-{role}@example.invalid", role,
                 {"full_name": name, "role": role}, demo=True)
