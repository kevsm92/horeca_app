"""SQLite invariant tests for the kiosk registry design migration.

These tests exercise schema-level trust boundaries only. The migration is not
wired to a runtime enrollment endpoint or attendance punch handler.
"""
import sqlite3
import unittest
from pathlib import Path


SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "architecture"
    / "2026-12-18-kiosk-device-registry.sql"
)


class KioskDeviceRegistrySchemaTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    def tearDown(self):
        self.db.close()

    def add_pending(self):
        self.db.execute(
            """INSERT INTO kiosk_devices
               (device_id, venue_id, purpose, label, state, created_at_utc, created_by)
               VALUES ('dev-1','venue-a','attendance_kiosk','Front desk',
                       'PENDING_ACTIVATION','2026-12-18T10:00:00Z','manager-a')"""
        )

    def test_pending_device_has_no_credential_material(self):
        self.add_pending()
        row = self.db.execute(
            "SELECT state, credential_verifier, credential_version FROM kiosk_devices"
        ).fetchone()
        self.assertEqual(row, ("PENDING_ACTIVATION", None, 0))

    def test_active_state_requires_verifier_and_activation_time(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO kiosk_devices
                   (device_id,venue_id,purpose,label,state,created_at_utc,created_by,
                    activated_at_utc)
                   VALUES ('dev-1','venue-a','attendance_kiosk','Desk','ACTIVE',
                           '2026-12-18T10:00:00Z','manager-a','2026-12-18T10:01:00Z')"""
            )

    def test_challenge_requires_existing_device_and_unique_hash(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO kiosk_activation_challenges
                   VALUES ('challenge-1','missing-device','hash-1',
                           '2026-12-18T10:00:00Z','2026-12-18T10:05:00Z',NULL)"""
            )
        self.add_pending()
        row = (
            "challenge-1", "dev-1", "hash-1", "2026-12-18T10:00:00Z",
            "2026-12-18T10:05:00Z", None,
        )
        self.db.execute(
            "INSERT INTO kiosk_activation_challenges VALUES (?,?,?,?,?,?)", row
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO kiosk_activation_challenges VALUES (?,?,?,?,?,?)",
                ("challenge-2", "dev-1", "hash-1", "2026-12-18T10:00:00Z",
                 "2026-12-18T10:05:00Z", None),
            )

    def test_device_identity_and_invalid_transition_are_rejected(self):
        self.add_pending()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE kiosk_devices SET venue_id='venue-b' WHERE device_id='dev-1'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE kiosk_devices SET state='ACTIVE' WHERE device_id='dev-1'"
            )

    def test_activation_then_revocation_cannot_be_reversed(self):
        self.add_pending()
        self.db.execute(
            """UPDATE kiosk_devices SET state='ACTIVE',
               credential_verifier='kdf:verifier', credential_version=1,
               activated_at_utc='2026-12-18T10:01:00Z' WHERE device_id='dev-1'"""
        )
        self.db.execute(
            """UPDATE kiosk_devices SET state='REVOKED', credential_verifier=NULL,
               revoked_at_utc='2026-12-18T11:00:00Z', revoked_by='manager-a'
               WHERE device_id='dev-1'"""
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE kiosk_devices SET state='ACTIVE' WHERE device_id='dev-1'"
            )

    def test_consumed_challenge_cannot_be_reopened(self):
        self.add_pending()
        self.db.execute(
            """INSERT INTO kiosk_activation_challenges
               VALUES ('challenge-1','dev-1','hash-1','2026-12-18T10:00:00Z',
                       '2026-12-18T10:05:00Z','2026-12-18T10:02:00Z')"""
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE kiosk_activation_challenges SET consumed_at_utc=NULL
                   WHERE challenge_id='challenge-1'"""
            )

    def test_audit_is_append_only(self):
        self.db.execute(
            """INSERT INTO kiosk_device_audit VALUES
               ('audit-1','venue-a','dev-1','manager-a','ENROLL_REQUESTED',
                '2026-12-18T10:00:00Z','SUCCESS','ok')"""
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE kiosk_device_audit SET outcome='FAILED' WHERE audit_id='audit-1'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "DELETE FROM kiosk_device_audit WHERE audit_id='audit-1'"
            )


if __name__ == "__main__":
    unittest.main()
