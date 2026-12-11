"""Общий запуск CLI приложения из автотестов."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class EquipmentCliTestCase(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.database = Path(directory) / "test.sqlite3"

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "src.equipment", "--db", str(self.database), *args],
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
