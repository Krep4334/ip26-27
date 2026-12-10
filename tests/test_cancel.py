import json
import sqlite3
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CancelTest(unittest.TestCase):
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

    def test_t3_cancel_keeps_history_and_frees_equipment(self):
        """T-3 / FR-4 / US-4: отмена до выдачи оставляет бронь и освобождает проектор."""
        booked = self.cli("book", "--student", "7", "--equipment", "1")
        self.assertEqual(booked.returncode, 0, booked.stderr)
        self.cli("book", "--student", "7", "--equipment", "2")
        cancelled = self.cli("cancel", "--student", "7", "--booking", "1")
        self.assertEqual(cancelled.returncode, 0, cancelled.stderr)
        self.assertEqual(cancelled.stderr, "")
        self.assertEqual(
            json.loads(cancelled.stdout),
            {"id": 1, "student_id": 7, "equipment_id": 1, "status": "cancelled"},
        )
        catalog = json.loads(self.cli("catalog").stdout)
        self.assertTrue(catalog[0]["available"])
        self.assertFalse(catalog[1]["available"])
        again = self.cli("book", "--student", "8", "--equipment", "1")
        self.assertEqual(again.returncode, 0, again.stderr)
        history = json.loads(self.cli("my-bookings", "--student", "7").stdout)
        self.assertEqual(history[0]["status"], "cancelled")
        self.assertEqual(history[1]["id"], 2)

    def test_t4_foreign_cancel_does_not_change_booking(self):
        """T-4 / FR-4 / US-4: чужая отмена отклоняется, бронь и занятость сохраняются."""
        self.cli("book", "--student", "7", "--equipment", "1")
        rejected = self.cli("cancel", "--student", "8", "--booking", "1")
        self.assertEqual(rejected.returncode, 6)
        self.assertEqual(rejected.stdout, "")
        self.assertEqual(json.loads(rejected.stderr), {"error": "booking_not_found"})
        own = json.loads(self.cli("my-bookings", "--student", "7").stdout)
        self.assertEqual(own[0]["status"], "reserved")
        catalog = json.loads(self.cli("catalog").stdout)
        self.assertFalse(catalog[0]["available"])
        missing = self.cli("cancel", "--student", "7", "--booking", "99")
        self.assertEqual(missing.returncode, 6)
        self.assertEqual(json.loads(missing.stderr), {"error": "booking_not_found"})

    def test_legacy_database_keeps_existing_reservation(self):
        """Старая база без статуса читается как reserved и по-прежнему занимает устройство."""
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE students (id INTEGER PRIMARY KEY CHECK (id > 0));
                CREATE TABLE equipment (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE bookings (
                    id INTEGER PRIMARY KEY,
                    student_id INTEGER NOT NULL,
                    equipment_id INTEGER NOT NULL UNIQUE
                );
                INSERT INTO equipment VALUES (1, 'Проектор'), (2, 'Микрофон'), (3, 'Ноутбук');
                INSERT INTO students VALUES (7);
                INSERT INTO bookings VALUES (1, 7, 1);
            """)
        listed = self.cli("my-bookings", "--student", "7")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(
            json.loads(listed.stdout),
            [{"id": 1, "student_id": 7, "equipment_id": 1, "status": "reserved"}],
        )
        second = self.cli("book", "--student", "8", "--equipment", "1")
        self.assertEqual(second.returncode, 4)
        self.assertEqual(json.loads(second.stderr), {"error": "equipment_unavailable"})
