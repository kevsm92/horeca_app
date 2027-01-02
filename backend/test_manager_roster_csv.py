"""Focused synthetic tests for offline manager roster CSV export."""
import csv
import io
import sqlite3
import unittest
from types import SimpleNamespace

from manager_roster_csv import export_manager_roster_csv
from roster_revision_store import initialize, create_snapshot


class Tests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        initialize(self.db)
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
        self.shift = {"venue_id": "fictional-a", "shift_id": "s1", "staff_id": "fictional-1",
                      "station_id": "kitchen", "starts_at": "2026-11-30T22:00:00+01:00",
                      "ends_at": "2026-12-01T02:00:00+01:00"}
        self.save()

    def save(self):
        create_snapshot(self.db, venue_id="fictional-a", week_start="2026-11-30",
                        payload={"venue_id": "fictional-a", "status": "draft", "shifts": [self.shift]})

    def tearDown(self):
        self.db.close()

    def rows(self):
        return list(csv.DictReader(io.StringIO(export_manager_roster_csv(
            principal=self.manager, db=self.db, week_start="2026-11-30"))))

    def test_cross_midnight_and_metadata(self):
        row = self.rows()[0]
        self.assertEqual(row["revision"], "0")
        self.assertEqual(row["publication_status"], "draft")
        self.assertEqual(row["ends_at"], self.shift["ends_at"])
        self.assertNotIn("attendance", row)

    def test_unauthorized_and_other_venue(self):
        for principal in (SimpleNamespace(authenticated=False, role="manager", venue_id="fictional-a"),
                          SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a")):
            with self.assertRaises(PermissionError):
                export_manager_roster_csv(principal=principal, db=self.db, week_start="2026-11-30")
        with self.assertRaises(ValueError):
            export_manager_roster_csv(principal=SimpleNamespace(authenticated=True, role="manager",
                                      venue_id="fictional-b"), db=self.db, week_start="2026-11-30")

    def test_formula_escape(self):
        self.shift["staff_id"] = "=1+1"
        self.db.execute("DELETE FROM roster_snapshots")
        self.save()
        self.assertEqual(self.rows()[0]["staff_id"], "'=1+1")

    def test_reject_naive_timestamp(self):
        self.shift["starts_at"] = "2026-11-30T22:00:00"
        self.db.execute("DELETE FROM roster_snapshots")
        self.save()
        with self.assertRaises(ValueError):
            self.rows()


if __name__ == "__main__":
    unittest.main()
