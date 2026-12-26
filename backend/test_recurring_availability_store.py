import sqlite3
import unittest
from pathlib import Path

from backend.recurring_availability_store import create_preference, revise_preference, list_preferences

ROOT = Path(__file__).parent


class RecurringAvailabilityStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript((ROOT / "migrations/2026-12-10_staff_identity.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-24_recurring_weekly_availability.sql").read_text())
        self.db.execute(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            ("staff-a", "venue-a", "Fictional worker", "active",
             "2026-12-24T00:00:00Z", "2026-12-24T00:00:00Z"),
        )
        self.db.commit()
        self.template = {
            "preference_id": "pref-a", "venue_id": "venue-a",
            "employee_id": "staff-a", "weekday": 0, "local_start": "09:00",
            "local_end": "17:00", "timezone": "Europe/Brussels",
            "starts_on": "2027-01-04", "ends_on": None,
            "label": "Preferred hours", "status": "active", "revision": 1,
        }
        self.event = {
            "event_id": "event-1", "preference_id": "pref-a",
            "venue_id": "venue-a", "employee_id": "staff-a",
            "actor_id": "staff-a", "action": "created",
            "previous_revision": None, "revision": 1,
            "recorded_at_utc": "2026-12-24T12:00:00+00:00",
        }

    def tearDown(self):
        self.db.close()

    def create(self):
        return create_preference(self.db, template=self.template, event=self.event)

    def test_create_and_exact_replay_are_atomic_and_idempotent(self):
        self.assertTrue(self.create())
        self.assertFalse(self.create())
        self.assertEqual(len(list_preferences(self.db, venue_id="venue-a", employee_id="staff-a")), 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_weekly_availability_audit").fetchone()[0], 1)

    def test_event_id_collision_is_rejected(self):
        self.create()
        with self.assertRaisesRegex(ValueError, "different audit"):
            create_preference(self.db, template=self.template,
                              event=self.event | {"actor_id": "other-actor"})
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_weekly_availability_audit").fetchone()[0], 1)

    def test_foreign_staff_or_wrong_event_scope_cannot_write(self):
        with self.assertRaises(sqlite3.IntegrityError):
            create_preference(self.db, template=self.template | {"employee_id": "missing"},
                              event=self.event | {"employee_id": "missing"})
        with self.assertRaisesRegex(ValueError, "scope mismatch"):
            create_preference(self.db, template=self.template,
                              event=self.event | {"venue_id": "venue-b"})
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_weekly_availability_preference").fetchone()[0], 0)

    def test_audit_failure_rolls_back_preference(self):
        self.db.execute("""CREATE TRIGGER reject_audit BEFORE INSERT ON staff_weekly_availability_audit
                           BEGIN SELECT RAISE(ABORT,'audit failure'); END""")
        self.db.commit()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "audit failure"):
            self.create()
        self.assertEqual(self.db.execute("SELECT count(*) FROM staff_weekly_availability_preference").fetchone()[0], 0)

    def test_revision_requires_expected_version_and_appends_event(self):
        self.create()
        updated = self.template | {"local_start": "10:00", "revision": 2}
        event = self.event | {"event_id": "event-2", "action": "revised",
                              "previous_revision": 1, "revision": 2,
                              "recorded_at_utc": "2026-12-24T13:00:00+00:00"}
        self.assertTrue(revise_preference(self.db, template=updated, event=event, expected_revision=1))
        self.assertFalse(revise_preference(self.db, template=updated, event=event, expected_revision=1))
        self.assertEqual(list_preferences(self.db, venue_id="venue-a", employee_id="staff-a")[0][2], "10:00")
        with self.assertRaisesRegex(RuntimeError, "revision conflict"):
            revise_preference(self.db, template=updated, event=event | {"event_id": "event-3"},
                              expected_revision=1)

    def test_revocation_is_terminal_and_audited(self):
        self.create()
        revoked = self.template | {"status": "revoked", "revision": 2}
        event = self.event | {"event_id": "event-2", "action": "revoked",
                              "previous_revision": 1, "revision": 2,
                              "recorded_at_utc": "2026-12-24T13:00:00+00:00"}
        self.assertTrue(revise_preference(self.db, template=revoked, event=event, expected_revision=1))
        with self.assertRaisesRegex(RuntimeError, "revision conflict"):
            revise_preference(self.db, template=revoked | {"revision": 3},
                              event=event | {"event_id": "event-3", "previous_revision": 2, "revision": 3},
                              expected_revision=2)
        self.assertEqual(self.db.execute("SELECT action FROM staff_weekly_availability_audit ORDER BY revision DESC LIMIT 1").fetchone()[0], "revoked")

    def test_audit_is_append_only(self):
        self.create()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("UPDATE staff_weekly_availability_audit SET actor_id='x'")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("DELETE FROM staff_weekly_availability_audit")


if __name__ == "__main__":
    unittest.main()
