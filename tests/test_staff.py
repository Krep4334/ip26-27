import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class StaffTest(unittest.TestCase):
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

    def test_t5_lists_bookings_of_two_students(self):
        """T-5 / FR-5 / US-5: общий список показывает обоих студентов."""
        self.cli("book", "--student", "7", "--equipment", "1")
        self.cli("book", "--student", "8", "--equipment", "2")
        listed = self.cli("bookings")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(
            json.loads(listed.stdout),
            [
                {"id": 1, "student_id": 7, "equipment_id": 1, "status": "reserved"},
                {"id": 2, "student_id": 8, "equipment_id": 2, "status": "reserved"},
            ],
        )

    def test_t6_issue_and_return_change_availability(self):
        """T-6 / FR-6 / US-6: выдача занимает устройство, возврат освобождает его."""
        self.cli("book", "--student", "7", "--equipment", "1")
        issued = self.cli("issue", "--booking", "1")
        self.assertEqual(issued.returncode, 0, issued.stderr)
        self.assertEqual(json.loads(issued.stdout)["status"], "issued")
        blocked = self.cli("book", "--student", "8", "--equipment", "1")
        self.assertEqual(blocked.returncode, 4)
        denied = self.cli("cancel", "--student", "7", "--booking", "1")
        self.assertEqual(denied.returncode, 7)
        self.assertEqual(json.loads(denied.stderr), {"error": "invalid_booking_status"})
        returned = self.cli("return", "--booking", "1")
        self.assertEqual(returned.returncode, 0, returned.stderr)
        self.assertEqual(
            json.loads(returned.stdout),
            {"id": 1, "student_id": 7, "equipment_id": 1, "status": "returned"},
        )
        catalog = json.loads(self.cli("catalog").stdout)
        self.assertTrue(catalog[0]["available"])
        again = self.cli("book", "--student", "8", "--equipment", "1")
        self.assertEqual(again.returncode, 0, again.stderr)

    def test_t7_return_before_issue_is_rejected(self):
        """Возврат без выдачи не меняет бронь."""
        self.cli("book", "--student", "7", "--equipment", "1")
        rejected = self.cli("return", "--booking", "1")
        self.assertEqual(rejected.returncode, 7)
        self.assertEqual(rejected.stdout, "")
        self.assertEqual(json.loads(rejected.stderr), {"error": "invalid_booking_status"})
        own = json.loads(self.cli("my-bookings", "--student", "7").stdout)
        self.assertEqual(own[0]["status"], "reserved")
        missing = self.cli("issue", "--booking", "99")
        self.assertEqual(missing.returncode, 6)
        self.assertEqual(json.loads(missing.stderr), {"error": "booking_not_found"})
