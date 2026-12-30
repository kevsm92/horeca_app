import sqlite3
import unittest
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from staff_handover import create_handover
from staff_handover_store import initialize, create_handover_record, acknowledge_handover_record, read_handover_record

CREATED = datetime(2026, 12, 30, 17, tzinfo=timezone.utc)
MANAGER = SimpleNamespace(authenticated=True, status="ACTIVE", role="manager", venue_id="venue-a", staff_id="manager-a")
INCOMING = SimpleNamespace(authenticated=True, status="ACTIVE", role="staff", venue_id="venue-a", staff_id="staff-in")


class StaffHandoverStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        initialize(self.db)
        self.handover = create_handover(
            principal=MANAGER, handover_id="handover-1", station_id="bar",
            outgoing_staff_id="staff-out", incoming_staff_id="staff-in",
            outgoing_shift_id="shift-out", incoming_shift_id="shift-in",
            pending_task_ids=["task-clean", "task-restock"], created_at=CREATED)
        create_handover_record(self.db, principal=MANAGER, handover=self.handover)

    def tearDown(self):
        self.db.close()

    def test_create_read_and_minimal_payload(self):
        row = read_handover_record(self.db, principal=MANAGER, venue_id="venue-a", handover_id="handover-1")
        self.assertEqual(row["pending_task_ids"], ("task-clean", "task-restock"))
        self.assertEqual(row["created_by_staff_id"], "manager-a")
        self.assertEqual(row["status"], "pending")
        self.assertNotIn("employee_note", row)

    def test_foreign_venue_and_wrong_recipient_are_denied(self):
        foreign = SimpleNamespace(**{**vars(MANAGER), "venue_id": "venue-b"})
        with self.assertRaises(PermissionError):
            read_handover_record(self.db, principal=foreign, venue_id="venue-a", handover_id="handover-1")
        other = SimpleNamespace(**{**vars(INCOMING), "staff_id": "staff-other"})
        with self.assertRaises(PermissionError):
            acknowledge_handover_record(self.db, principal=other, venue_id="venue-a",
                handover_id="handover-1", acknowledged_at=CREATED + timedelta(minutes=1), event_id="ack-1")

    def test_unrelated_staff_in_same_venue_cannot_read(self):
        outsider = SimpleNamespace(**{**vars(INCOMING), "staff_id": "staff-other"})
        with self.assertRaises(PermissionError):
            read_handover_record(self.db, principal=outsider, venue_id="venue-a", handover_id="handover-1")

    def test_manager_only_and_duplicate_creation_rejected(self):
        staff = SimpleNamespace(**{**vars(MANAGER), "role": "staff"})
        with self.assertRaises(PermissionError):
            create_handover_record(self.db, principal=staff, handover=self.handover)
        with self.assertRaises(ValueError):
            create_handover_record(self.db, principal=MANAGER, handover=self.handover)

    def test_same_station_shift_pair_cannot_be_handed_over_twice(self):
        duplicate = create_handover(
            principal=MANAGER, handover_id="handover-2", station_id="bar",
            outgoing_staff_id="staff-out", incoming_staff_id="staff-in",
            outgoing_shift_id="shift-out", incoming_shift_id="shift-in",
            pending_task_ids=["task-other"], created_at=CREATED + timedelta(minutes=5))
        with self.assertRaises(ValueError):
            create_handover_record(self.db, principal=MANAGER, handover=duplicate)
        count = self.db.execute("SELECT COUNT(*) FROM staff_handovers").fetchone()[0]
        self.assertEqual(count, 1)

    def test_different_station_shift_pair_remains_independent(self):
        other_station = create_handover(
            principal=MANAGER, handover_id="handover-kitchen", station_id="kitchen",
            outgoing_staff_id="staff-out", incoming_staff_id="staff-in",
            outgoing_shift_id="shift-out", incoming_shift_id="shift-in",
            pending_task_ids=["task-prep"], created_at=CREATED + timedelta(minutes=5))
        create_handover_record(self.db, principal=MANAGER, handover=other_station)
        count = self.db.execute("SELECT COUNT(*) FROM staff_handovers").fetchone()[0]
        self.assertEqual(count, 2)

    def test_acknowledgement_is_one_time_and_not_backdated(self):
        with self.assertRaises(ValueError):
            acknowledge_handover_record(self.db, principal=INCOMING, venue_id="venue-a",
                handover_id="handover-1", acknowledged_at=CREATED - timedelta(seconds=1), event_id="early")
        acknowledge_handover_record(self.db, principal=INCOMING, venue_id="venue-a",
            handover_id="handover-1", acknowledged_at=CREATED + timedelta(minutes=2), event_id="ack-1")
        with self.assertRaises(ValueError):
            acknowledge_handover_record(self.db, principal=INCOMING, venue_id="venue-a",
                handover_id="handover-1", acknowledged_at=CREATED + timedelta(minutes=3), event_id="ack-2")
        row = read_handover_record(self.db, principal=INCOMING, venue_id="venue-a", handover_id="handover-1")
        self.assertEqual(row["status"], "acknowledged")

    def test_both_ledgers_are_append_only(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE staff_handovers SET station_id='kitchen'")
        acknowledge_handover_record(self.db, principal=INCOMING, venue_id="venue-a",
            handover_id="handover-1", acknowledged_at=CREATED + timedelta(minutes=1), event_id="ack-1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM staff_handover_acknowledgements")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE staff_handover_acknowledgements SET incoming_staff_id='x'")

    def test_inactive_principal_and_missing_handover_fail_closed(self):
        inactive = SimpleNamespace(**{**vars(INCOMING), "status": "OFFBOARDED"})
        with self.assertRaises(PermissionError):
            acknowledge_handover_record(self.db, principal=inactive, venue_id="venue-a",
                handover_id="handover-1", acknowledged_at=CREATED + timedelta(minutes=1), event_id="ack-1")
        with self.assertRaises(LookupError):
            read_handover_record(self.db, principal=MANAGER, venue_id="venue-a", handover_id="missing")


if __name__ == "__main__":
    unittest.main()
