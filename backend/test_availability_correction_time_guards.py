import sqlite3
import unittest
from pathlib import Path


MIGRATION = Path(__file__).parent / "migrations" / "2026-12-25b_availability_correction_time_guards.sql"


class AvailabilityCorrectionTimeGuardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("""
            CREATE TABLE staff_weekly_availability_correction_request (
                request_id TEXT PRIMARY KEY,
                requested_local_start TEXT NOT NULL,
                requested_local_end TEXT NOT NULL
            )
        """)
        self.db.executescript(MIGRATION.read_text())

    def tearDown(self):
        self.db.close()

    def insert(self, start, end):
        self.db.execute(
            "INSERT INTO staff_weekly_availability_correction_request VALUES (?,?,?)",
            ("request-1", start, end),
        )

    def test_valid_24_hour_times_are_accepted(self):
        self.insert("00:00", "23:59")
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_weekly_availability_correction_request").fetchone()[0], 1)

    def test_invalid_hour_minute_and_shape_are_rejected(self):
        for start, end in (("24:00", "25:00"), ("09:60", "10:00"),
                           ("9:00", "10:00"), ("09:00x", "10:00")):
            with self.subTest(start=start, end=end), self.assertRaises(sqlite3.IntegrityError):
                self.insert(start, end)

    def test_update_cannot_bypass_time_validation(self):
        self.insert("09:00", "17:00")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE staff_weekly_availability_correction_request SET requested_local_end='29:00' WHERE request_id='request-1'"
            )

    def test_non_time_updates_are_not_blocked(self):
        self.insert("09:00", "17:00")
        self.db.execute(
            "UPDATE staff_weekly_availability_correction_request SET request_id='request-renamed' WHERE request_id='request-1'"
        )
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM staff_weekly_availability_correction_request WHERE request_id='request-renamed'"
        ).fetchone())


if __name__ == "__main__":
    unittest.main()
