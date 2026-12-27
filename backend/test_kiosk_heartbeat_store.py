import sqlite3
import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from backend.kiosk_device_registry import enroll_kiosk, init_kiosk_device_schema, authenticate_kiosk, rotate_kiosk_credential, revoke_kiosk
from backend.kiosk_heartbeat_store import init_kiosk_heartbeat_schema, record_kiosk_heartbeat

NOW = datetime(2026, 12, 27, 1, tzinfo=timezone.utc)
ALLOW = lambda actor, venue: actor == "manager-a" and venue == "venue-a"


class KioskHeartbeatStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        init_kiosk_device_schema(self.db)
        init_kiosk_heartbeat_schema(self.db)
        self.credential = enroll_kiosk(self.db, manager_id="manager-a",
            venue_id="venue-a", can_manage_kiosk=ALLOW, now=NOW)
        self.principal = authenticate_kiosk(self.db,
            device_id=self.credential.device_id, credential=self.credential.credential)

    def tearDown(self):
        self.db.close()

    def record(self, **overrides):
        args = dict(principal=self.principal, received_at=NOW,
            observed_at=NOW - timedelta(days=1), sequence=1,
            client_version="1.0.0", health_state="healthy")
        args.update(overrides)
        return record_kiosk_heartbeat(self.db, **args)

    def test_schema_is_idempotent(self):
        init_kiosk_heartbeat_schema(self.db)
        self.record()
        self.assertEqual(self.db.execute("SELECT count(*) FROM kiosk_device_heartbeat").fetchone()[0], 1)

    def test_venue_and_device_come_from_authenticated_registry_principal(self):
        self.record()
        row = self.db.execute("SELECT venue_id,device_id FROM kiosk_device_heartbeat").fetchone()
        self.assertEqual(row, ("venue-a", self.credential.device_id))
        forged = SimpleNamespace(device_id=self.credential.device_id, venue_id="venue-b",
            generation=self.principal.generation)
        with self.assertRaises(PermissionError):
            self.record(principal=forged, sequence=2)

    def test_duplicate_sequence_and_payload_is_idempotent(self):
        first = self.record()
        second = self.record(received_at=NOW + timedelta(minutes=1))
        self.assertEqual(first["outcome"], "accepted")
        self.assertEqual(second["outcome"], "duplicate")
        self.assertEqual(self.db.execute("SELECT count(*) FROM kiosk_heartbeat_receipts").fetchone()[0], 1)

    def test_same_sequence_different_payload_conflicts(self):
        self.record()
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.record(health_state="degraded")

    def test_lower_sequence_rejected_and_higher_sequence_accepted(self):
        self.record(sequence=4)
        with self.assertRaisesRegex(ValueError, "regression"):
            self.record(sequence=3)
        self.assertEqual(self.record(sequence=5)["outcome"], "accepted")

    def test_server_receipt_time_is_separate_from_device_clock(self):
        self.record(observed_at=NOW - timedelta(days=30))
        received, observed = self.db.execute(
            "SELECT received_at_utc,observed_at_utc FROM kiosk_device_heartbeat").fetchone()
        self.assertEqual(received, NOW.isoformat())
        self.assertEqual(observed, (NOW - timedelta(days=30)).isoformat())

    def test_revoked_or_rotated_generation_cannot_write(self):
        revoked = enroll_kiosk(self.db, manager_id="manager-a", venue_id="venue-a",
            can_manage_kiosk=ALLOW, now=NOW)
        old = authenticate_kiosk(self.db, device_id=revoked.device_id, credential=revoked.credential)
        revoke_kiosk(self.db, manager_id="manager-a", venue_id="venue-a",
            device_id=revoked.device_id, can_manage_kiosk=ALLOW, now=NOW)
        with self.assertRaises(PermissionError):
            self.record(principal=old, sequence=2)
        rotated = enroll_kiosk(self.db, manager_id="manager-a", venue_id="venue-a",
            can_manage_kiosk=ALLOW, now=NOW)
        stale = authenticate_kiosk(self.db, device_id=rotated.device_id, credential=rotated.credential)
        rotate_kiosk_credential(self.db, manager_id="manager-a", venue_id="venue-a",
            device_id=rotated.device_id, can_manage_kiosk=ALLOW, now=NOW)
        with self.assertRaises(PermissionError):
            self.record(principal=stale, sequence=2)

    def test_invalid_fields_and_naive_times_fail_closed(self):
        for kwargs in ({"sequence": True}, {"client_version": "x" * 41},
                       {"health_state": "offline"}, {"diagnostic_code": "raw log"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.record(**kwargs)
        with self.assertRaises(ValueError):
            self.record(received_at=datetime(2026, 12, 27, 1))
        with self.assertRaises(ValueError):
            self.record(observed_at=datetime(2026, 12, 27, 1))

    def test_no_employee_or_attendance_data_is_stored(self):
        self.record()
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(kiosk_device_heartbeat)")}
        self.assertNotIn("staff_id", columns)
        self.assertNotIn("attendance_event_id", columns)
        self.assertEqual(self.db.execute("SELECT count(*) FROM kiosk_device_audit").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
