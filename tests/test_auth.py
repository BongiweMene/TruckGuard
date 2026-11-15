import csv

import config
from core import auth
from tests.helpers import IsolatedUserData


class AuthenticationTests(IsolatedUserData):
    def setUp(self):
        super().setUp()
        self._original_data_dir = config.DATA_DIR
        self._data_dir = self._tmp / "data"
        config.DATA_DIR = self._data_dir
        self._data_dir.mkdir()
        self._write_user()

    def tearDown(self):
        config.DATA_DIR = self._original_data_dir
        super().tearDown()

    def _write_user(self, *, username="sam", password="correct horse", active="true"):
        with (self._data_dir / "users.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "user_id", "username", "display_name", "role", "driver_id",
                    "password_hash", "is_active", "created_at",
                ],
            )
            writer.writeheader()
            writer.writerow(
                {
                    "user_id": "USR-001",
                    "username": username,
                    "display_name": "Sam Driver",
                    "role": "driver",
                    "driver_id": "DRV-001",
                    "password_hash": auth.hash_password(password),
                    "is_active": active,
                    "created_at": "2026-01-01T00:00:00+00:00",
                }
            )

    def test_correct_login_returns_user_without_hash(self):
        user = auth.authenticate("sam", "correct horse")

        self.assertEqual(user["username"], "sam")
        self.assertEqual(user["driver_id"], "DRV-001")
        self.assertNotIn("password_hash", user)

    def test_user_lookup_helpers_do_not_expose_hashes(self):
        self.assertEqual(auth.load_users()[0]["username"], "sam")
        self.assertNotIn("password_hash", auth.get_user("SAM"))

    def test_wrong_password_is_rejected(self):
        self.assertIsNone(auth.authenticate("sam", "wrong"))

    def test_unknown_user_is_rejected(self):
        self.assertIsNone(auth.authenticate("unknown", "correct horse"))

    def test_inactive_user_is_rejected(self):
        self._write_user(active="false")

        self.assertIsNone(auth.authenticate("sam", "correct horse"))

    def test_five_failures_lock_account(self):
        for _ in range(5):
            self.assertIsNone(auth.authenticate("sam", "wrong"))

        self.assertIsNone(auth.authenticate("sam", "correct horse"))
        with (self._tmp / "user_data" / "login_attempts.csv").open(
            "r", newline="", encoding="utf-8"
        ) as file:
            attempt = next(csv.DictReader(file))
        self.assertEqual(attempt["failed_attempts"], "5")
        self.assertTrue(attempt["locked_until"])

    def test_hash_uses_expected_format(self):
        encoded = auth.hash_password("correct horse")
        algorithm, n, r, p, salt, digest = encoded.split("$")

        self.assertEqual(algorithm, "scrypt")
        self.assertTrue(all(int(value) > 0 for value in (n, r, p)))
        self.assertTrue(bytes.fromhex(salt))
        self.assertTrue(bytes.fromhex(digest))

    def test_same_password_gets_different_hashes(self):
        self.assertNotEqual(auth.hash_password("same"), auth.hash_password("same"))


if __name__ == "__main__":
    import unittest

    unittest.main()
