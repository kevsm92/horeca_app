import sqlite3
import unittest
from datetime import datetime, timezone
from backend.kiosk_device_registry import (
    authenticate_kiosk, enroll_kiosk, init_kiosk_device_schema,
    revoke_kiosk, rotate_kiosk_credential,
)

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=timezone.utc)
ALLOW = lambda actor, venue: actor == "manager-a" and venue == "venue-a"


class KioskDeviceRegistryTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        init_kiosk_device_schema(self.db)

    def tearDown(self):
        self.db.close()

    def enroll(self):
        return enroll_kiosk(self.db, manager_id="manager-a", venue_id="venue-a",
                            can_manage_kiosk=ALLOW, now=NOW)

    def test_enrollment_returns_one_time_secret_and_stores_only_digest(self):
        result = self.enroll()
        stored = self.db.execute(
            "SELECT credential_digest,venue_id,enabled,generation FROM kiosk_devices"
        ).fetchone()
        self.assertNotEqual(stored[0], result.credential)
        self.assertEqual(stored[1:], ("venue-a", 1, 1))
        self.assertEqual(authenticate_kiosk(
            self.db, device_id=result.device_id, credential=result.credential
        ).venue_id, "venue-a")

    def test_wrong_secret_and_unknown_device_fail_closed(self):
        result = self.enroll()
        for device, secret in ((result.device_id, "wrong"), ("missing", "secret")):
            with self.assertRaises(PermissionError):
                authenticate_kiosk(self.db, device_id=device, credential=secret)

    def test_manager_authorization_is_required_before_enrollment(self):
        with self.assertRaises(PermissionError):
            enroll_kiosk(self.db, manager_id="outsider", venue_id="venue-a",
                         can_manage_kiosk=ALLOW, now=NOW)
        self.assertEqual(self.db.execute("SELECT count(*) FROM kiosk_devices").fetchone()[0], 0)

    def test_rotation_invalidates_old_credential_and_increments_generation(self):
        first = self.enroll()
        second = rotate_kiosk_credential(
            self.db, manager_id="manager-a", venue_id="venue-a",
            device_id=first.device_id, can_manage_kiosk=ALLOW, now=NOW
        )
        self.assertEqual(second.generation, 2)
        with self.assertRaises(PermissionError):
            authenticate_kiosk(self.db, device_id=first.device_id, credential=first.credential)
        self.assertEqual(authenticate_kiosk(
            self.db, device_id=second.device_id, credential=second.credential
        ).generation, 2)

    def test_revoke_invalidates_current_credential(self):
        result = self.enroll()
        generation = revoke_kiosk(
            self.db, manager_id="manager-a", venue_id="venue-a",
            device_id=result.device_id, can_manage_kiosk=ALLOW, now=NOW
        )
        self.assertEqual(generation, 2)
        with self.assertRaises(PermissionError):
            authenticate_kiosk(self.db, device_id=result.device_id, credential=result.credential)

    def test_cross_venue_manager_cannot_rotate_or_revoke(self):
        result = self.enroll()
        for operation in (rotate_kiosk_credential, revoke_kiosk):
            with self.assertRaises(PermissionError):
                operation(self.db, manager_id="manager-a", venue_id="venue-b",
                          device_id=result.device_id, can_manage_kiosk=ALLOW, now=NOW)
        self.assertEqual(authenticate_kiosk(
            self.db, device_id=result.device_id, credential=result.credential
        ).venue_id, "venue-a")

    def test_audit_is_append_only_and_records_lifecycle(self):
        result = self.enroll()
        rotate_kiosk_credential(
            self.db, manager_id="manager-a", venue_id="venue-a",
            device_id=result.device_id, can_manage_kiosk=ALLOW, now=NOW
        )
        revoke_kiosk(self.db, manager_id="manager-a", venue_id="venue-a",
                     device_id=result.device_id, can_manage_kiosk=ALLOW, now=NOW)
        rows = self.db.execute(
            "SELECT action,generation FROM kiosk_device_audit ORDER BY rowid"
        ).fetchall()
        self.assertEqual(rows, [("enrolled", 1), ("rotated", 2), ("revoked", 3)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM kiosk_device_audit")

    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            enroll_kiosk(self.db, manager_id="manager-a", venue_id="venue-a",
                         can_manage_kiosk=ALLOW, now=datetime(2026, 12, 25, 6))


if __name__ == "__main__":
    unittest.main()
