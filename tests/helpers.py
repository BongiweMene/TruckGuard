"""Shared test helpers: run data edits in a throw-away folder so the real user_data is never touched."""
import shutil
import tempfile
import unittest
from pathlib import Path

import config


class IsolatedUserData(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="truckguard_test_"))
        self._orig = config.USER_DATA_DIR
        config.USER_DATA_DIR = self._tmp / "user_data"

    def tearDown(self):
        config.USER_DATA_DIR = self._orig
        shutil.rmtree(self._tmp, ignore_errors=True)
