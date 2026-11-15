import unittest
from unittest.mock import patch

from core import session


class SessionTests(unittest.TestCase):
    def test_current_user_returns_authenticated_user(self):
        user = {"user_id": "USR-001", "role": "fleet_manager"}
        with patch("core.session.st.session_state", {"auth": user}):
            self.assertIs(session.current_user(), user)

    def test_current_user_returns_none_when_unauthenticated(self):
        with patch("core.session.st.session_state", {}):
            self.assertIsNone(session.current_user())

    def test_require_role_returns_user_when_role_is_allowed(self):
        user = {"username": "manager", "role": "fleet_manager"}
        with patch("core.session.st.session_state", {"auth": user}):
            self.assertIs(session.require_role("fleet_manager"), user)

    def test_require_role_stops_when_role_is_not_allowed(self):
        state = {"auth": {"username": "driver", "role": "driver"}}
        with (
            patch("core.session.st.session_state", state),
            patch("core.session.st.error") as show_error,
            patch("core.session.st.stop", side_effect=RuntimeError("stopped")),
        ):
            with self.assertRaisesRegex(RuntimeError, "stopped"):
                session.require_role("fleet_manager")
        show_error.assert_called_once_with("You do not have permission to access this page.")

    def test_logout_clears_session_and_reruns(self):
        state = {"auth": {"username": "manager"}, "temporary": "value"}
        with (
            patch("core.session.st.session_state", state),
            patch("core.session.st.rerun") as rerun,
        ):
            session.logout()

        self.assertEqual(state, {})
        rerun.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
