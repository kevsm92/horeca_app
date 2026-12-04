import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from manager_table_hourly_series import table_occupancy_hourly_series

class TableHourlyTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="fiction-a")
        self.start = datetime(2026, 11, 28, 8, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=2)

    def series(self, observations):
        return table_occupancy_hourly_series(principal=self.manager, observations=observations, start=self.start, end=self.end)

    def row(self):
        return dict(venue_id="fiction-a", table_id="t1", capacity=4, seated_guests=2, occupied=True, observed_at=self.start)

    def test_latest_and_unknown(self):
        first = self.row()
        later = {**first, "seated_guests": 0, "occupied": False, "observed_at": self.start + timedelta(minutes=20)}
        result = self.series([first, later])
        self.assertEqual(result["hours"][0]["occupied_tables"], 0)
        self.assertEqual(result["hours"][0]["observed_tables"], 1)
        self.assertIsNone(result["hours"][1]["occupied_tables"])
        self.assertFalse(result["is_live"])

    def test_tenant_and_unavailable(self):
        self.assertIsNone(self.series([{**self.row(), "venue_id": "fiction-b"}])["hours"][0]["occupied_tables"])
        self.assertEqual(self.series(None)["status"], "unavailable")

    def test_invalid_and_duplicates(self):
        row = self.row()
        for records in ([row, row], [{**row, "seated_guests": 5}], [{**row, "occupied": False}],
                        [{**row, "observed_at": self.start.replace(tzinfo=None)}]):
            with self.assertRaises(ValueError):
                self.series(records)

    def test_auth_and_range(self):
        with self.assertRaises(PermissionError):
            table_occupancy_hourly_series(principal=SimpleNamespace(authenticated=True, role="staff", venue_id="fiction-a"), observations=[], start=self.start, end=self.end)
        with self.assertRaises(ValueError):
            table_occupancy_hourly_series(principal=self.manager, observations=[], start=self.start, end=self.start + timedelta(hours=169))

if __name__ == "__main__":
    unittest.main()
