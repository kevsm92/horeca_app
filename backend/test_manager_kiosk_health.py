import sqlite3
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from manager_kiosk_health import manager_kiosk_health

NOW = datetime(2026, 12, 27, 16, tzinfo=timezone.utc)


class ManagerKioskHealthTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript('''
          CREATE TABLE kiosk_devices(device_id TEXT, venue_id TEXT, enabled INTEGER);
          CREATE TABLE kiosk_device_heartbeat(device_id TEXT, venue_id TEXT, received_at_utc TEXT, client_version TEXT, health_state TEXT, diagnostic_code TEXT);
          INSERT INTO kiosk_devices VALUES ('a','venue-a',1),('b','venue-a',1),('c','venue-a',0),('foreign','venue-b',1);
          INSERT INTO kiosk_device_heartbeat VALUES ('a','venue-a','2026-12-27T15:59:00+00:00','1.2','healthy',NULL),('b','venue-a','2026-12-27T15:54:00+00:00','1.0','degraded','clock_skew'),('foreign','venue-b','2026-12-27T16:00:00+00:00','1.0','healthy',NULL);
        ''')
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a", capabilities=frozenset({"kiosk.health.read"}))

    def tearDown(self):
        self.db.close()

    def read(self, **kwargs):
        values = {"now": NOW, **kwargs}
        return manager_kiosk_health(db=self.db, principal=self.manager, **values)

    def test_scoped_counts_and_statuses_without_employee_data(self):
        result = self.read()
        self.assertEqual(len(result["devices"]), 3)
        self.assertEqual(result["counts"], {"healthy": 1, "degraded": 0, "stale": 1, "never_reported": 0, "disabled": 1})
        self.assertFalse(result["employee_attendance_included"])
        self.assertNotIn("foreign", {x["device_id"] for x in result["devices"]})
        self.assertNotIn("staff_id", result["devices"][0])

    def test_stale_threshold_is_configurable_and_bool_is_not_integer(self):
        result = self.read(stale_after_seconds=120)
        self.assertEqual(result["counts"]["stale"], 1)
        with self.assertRaises(ValueError):
            self.read(stale_after_seconds=True)

    def test_requires_auth_manager_capability_and_trusted_venue(self):
        principals = (
            SimpleNamespace(authenticated=False, role="manager", venue_id="venue-a", capabilities={"kiosk.health.read"}),
            SimpleNamespace(authenticated=True, role="staff", venue_id="venue-a", capabilities={"kiosk.health.read"}),
            SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a", capabilities=set()),
            SimpleNamespace(authenticated=True, role="manager", venue_id="", capabilities={"kiosk.health.read"}),
        )
        for principal in principals:
            with self.assertRaises(PermissionError):
                manager_kiosk_health(db=self.db, principal=principal, now=NOW)

    def test_rejects_naive_clock_and_invalid_threshold(self):
        with self.assertRaises(ValueError):
            self.read(now=datetime(2026, 12, 27, 16))
        with self.assertRaises(ValueError):
            self.read(stale_after_seconds=0)


if __name__ == "__main__":
    unittest.main()
