import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from roster_station_peak import scheduled_station_peaks

T = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)
MANAGER = SimpleNamespace(authenticated=True, role="manager", venue_id="a")


def shift(identifier, start, end, venue="a"):
    return {"id": identifier, "venue_id": venue, "station": "bar", "start_utc": start, "end_utc": end}


class PeakTests(unittest.TestCase):
    def call(self, shifts, principal=MANAGER):
        return scheduled_station_peaks(principal=principal, shifts=shifts, window_start=T,
                                       window_end=T + timedelta(hours=4))

    def test_overlap_and_boundary(self):
        rows = [shift("1", T, T + timedelta(hours=2)),
                shift("2", T + timedelta(hours=1), T + timedelta(hours=3)),
                shift("3", T + timedelta(hours=3), T + timedelta(hours=4))]
        result = self.call(rows)
        self.assertEqual(result["stations"], [{"station": "bar", "peak_scheduled_shifts": 2}])
        self.assertEqual(result["actual_presence"], "unknown")

    def test_tenant_isolation(self):
        self.assertEqual(self.call([shift("x", T, T + timedelta(hours=1), "b")])["stations"], [])

    def test_manager_required(self):
        with self.assertRaises(PermissionError):
            self.call([], SimpleNamespace(authenticated=True, role="staff", venue_id="a"))

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            self.call([shift("x", T, T + timedelta(hours=1))] * 2)

    def test_naive_rejected(self):
        with self.assertRaises(ValueError):
            self.call([shift("x", T.replace(tzinfo=None), T + timedelta(hours=1))])


if __name__ == "__main__":
    unittest.main()
