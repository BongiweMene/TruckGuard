"""Phase 2 tests: auth logic with a fake Supabase client (no network needed).

Run:  python -m pytest tests/test_auth_phase2.py -q
"""
import sys, types, datetime
from types import SimpleNamespace

try:
    import streamlit  # noqa: F401
except ImportError:  # sandbox without Streamlit: provide a minimal stand-in
    fake = types.ModuleType("streamlit")
    fake.session_state = {}
    fake.secrets = {}
    sys.modules["streamlit"] = fake

import pytest
from core import auth


class State(dict):
    __getattr__ = dict.get
    def __setattr__(self, k, v): self[k] = v


class FakeAuth:
    def __init__(self, users): self.users, self.signed_out, self.session = users, 0, True
    def sign_in_with_password(self, creds):
        u = self.users.get(creds["email"])
        if not u or u["password"] != creds["password"]:
            raise Exception("Invalid login credentials")
        if not u.get("confirmed", True):
            raise Exception("Email not confirmed")
        return SimpleNamespace(user=SimpleNamespace(id=u["id"], email=creds["email"]))
    def sign_out(self): self.signed_out += 1
    def sign_up(self, payload):
        self.last_signup = payload
        if payload["email"] == "taken@x.co": raise Exception("User already registered")
        if payload["options"]["data"]["role"] == "manager" and payload["email"] != "invited@x.co":
            raise Exception("Database error saving new user")
    def reset_password_for_email(self, email): raise Exception("no such user")
    def get_session(self): return object() if self.session else None


class FakeClient:
    def __init__(self, users, profiles):
        self.auth, self._p = FakeAuth(users), profiles
    def table(self, _): return self
    def select(self, *_): return self
    def eq(self, _, v): self._id = v; return self
    def limit(self, _): return self
    def execute(self):
        row = self._p.get(self._id)
        return SimpleNamespace(data=[row] if row else [])


@pytest.fixture
def env(monkeypatch):
    users = {
        "d@x.co": {"id": "u1", "password": "pass1234"},
        "m@x.co": {"id": "u2", "password": "pass1234"},
        "n@x.co": {"id": "u3", "password": "pass1234", "confirmed": False},
        "ghost@x.co": {"id": "u4", "password": "pass1234"},
    }
    profiles = {"u1": {"id": "u1", "role": "driver", "full_name": "Lerato"},
                "u2": {"id": "u2", "role": "manager", "full_name": "Boss"}}
    client = FakeClient(users, profiles)
    state = State()
    monkeypatch.setattr(auth, "get_client", lambda: client)
    monkeypatch.setattr(auth.st, "session_state", state, raising=False)
    return client, state


def test_driver_login_ok(env):
    _, st = env
    auth.sign_in("D@X.co ", "pass1234", "driver")
    assert st.logged_in and st.user_role == "driver"
    assert auth.current_user()["profile"]["full_name"] == "Lerato"

def test_driver_cannot_use_manager_login(env):
    client, st = env
    with pytest.raises(auth.AuthError, match="Driver account"):
        auth.sign_in("d@x.co", "pass1234", "manager")
    assert not auth.is_authenticated() and client.auth.signed_out >= 1

def test_manager_cannot_use_driver_login(env):
    with pytest.raises(auth.AuthError, match="Fleet Manager account"):
        auth.sign_in("m@x.co", "pass1234", "driver")
    assert not auth.is_authenticated()

def test_wrong_password_message_is_generic(env):
    with pytest.raises(auth.AuthError, match="Incorrect email or password"):
        auth.sign_in("d@x.co", "wrongpass", "driver")

def test_unverified_email(env):
    with pytest.raises(auth.AuthError, match="not verified"):
        auth.sign_in("n@x.co", "pass1234", "driver")

def test_account_without_profile_is_rejected(env):
    with pytest.raises(auth.AuthError, match="no TruckGuard profile"):
        auth.sign_in("ghost@x.co", "pass1234", "driver")
    assert not auth.is_authenticated()

def test_logout_clears_everything(env):
    _, st = env
    auth.sign_in("d@x.co", "pass1234", "driver")
    st["_sb_client"] = env[0]
    auth.sign_out()
    assert not auth.is_authenticated() and st.user_role is None and "_sb_client" not in st

def test_expired_session_logs_out(env):
    client, _ = env
    auth.sign_in("d@x.co", "pass1234", "driver")
    client.auth.session = False
    auth.restore_session()
    assert not auth.is_authenticated()

def test_require_role_blocks_wrong_role(env, monkeypatch):
    stopped = []
    monkeypatch.setattr(auth.st, "error", lambda *_: None, raising=False)
    monkeypatch.setattr(auth.st, "stop", lambda: stopped.append(1), raising=False)
    auth.sign_in("d@x.co", "pass1234", "driver")
    auth.require_role("manager")
    assert stopped
    stopped.clear(); auth.require_role("driver"); assert not stopped

DRIVER = dict(full_name="A B", phone="0821234567", driver_code="DRV-9", licence_number="L1",
              licence_expiry=datetime.date(2030, 1, 1), licence_category="EC1",
              emergency_contact_name="C", emergency_contact_phone="0831234567",
              requested_vehicle="")

def test_driver_signup_sends_role_and_fields(env):
    client, _ = env
    auth.sign_up_driver("new@x.co", "pass1234", "pass1234", DRIVER)
    sent = client.auth.last_signup["options"]["data"]
    assert sent["role"] == "driver" and sent["licence_expiry"] == "2030-01-01"

def test_driver_signup_validation(env):
    with pytest.raises(auth.AuthError, match="do not match"):
        auth.sign_up_driver("new@x.co", "pass1234", "other123", DRIVER)
    with pytest.raises(auth.AuthError, match="8 characters"):
        auth.sign_up_driver("new@x.co", "short", "short", DRIVER)
    with pytest.raises(auth.AuthError, match="valid email"):
        auth.sign_up_driver("nope", "pass1234", "pass1234", DRIVER)
    with pytest.raises(auth.AuthError, match="Driver ID"):
        auth.sign_up_driver("new@x.co", "pass1234", "pass1234", {**DRIVER, "driver_code": ""})
    with pytest.raises(auth.AuthError, match="expiry"):
        auth.sign_up_driver("new@x.co", "pass1234", "pass1234", {**DRIVER, "licence_expiry": None})

def test_duplicate_email(env):
    with pytest.raises(auth.AuthError, match="already exists"):
        auth.sign_up_driver("taken@x.co", "pass1234", "pass1234", DRIVER)

def test_uninvited_manager_signup_is_refused(env):
    with pytest.raises(auth.AuthError, match="invitation"):
        auth.sign_up_manager("rando@x.co", "pass1234", "pass1234",
                             {"full_name": "R", "contact_number": "1"})
    auth.sign_up_manager("invited@x.co", "pass1234", "pass1234",
                         {"full_name": "R", "contact_number": "1"})

def test_password_reset_never_reveals_account(env):
    auth.send_password_reset("anyone@x.co")  # fake client raises; must not propagate

def test_demo_mode_is_off_by_default(env):
    with pytest.raises(auth.AuthError, match="not enabled"):
        auth.demo_sign_in("manager")
