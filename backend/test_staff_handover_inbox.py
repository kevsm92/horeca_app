import sqlite3
import unittest
from datetime import timedelta
from types import SimpleNamespace
from staff_handover import create_handover
from staff_handover_store import initialize, create_handover_record
from staff_handover_inbox import list_handover_inbox
from test_staff_handover_store import CREATED, MANAGER, INCOMING


class StaffHandoverInboxTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        initialize(self.db)
        first = create_handover(
            principal=MANAGER, handover_id="h-1", station_id="bar",
            outgoing_staff_id="staff-out", incoming_staff_id="staff-in",
            outgoing_shift_id="shift-out-1", incoming_shift_id="shift-in-1",
            pending_task_ids=["task-a"], created_at=CREATED)
        second = create_handover(
            principal=MANAGER, handover_id="h-2", station_id="kitchen",
            outgoing_staff_id="staff-other", incoming_staff_id="staff-in",
            outgoing_shift_id="shift-out-2", incoming_shift_id="shift-in-2",
            pending_task_ids=["task-b"], created_at=CREATED + timedelta(minutes=1))
        create_handover_record(self.db, principal=MANAGER, handover=first)
        create_handover_record(self.db, principal=MANAGER, handover=second)

    def tearDown(self):
        self.db.close()

    def test_staff_inbox_contains_only_named_incoming_records_newest_first(self):
        rows = list_handover_inbox(self.db, principal=INCOMING)
        self.assertEqual([row["handover_id"] for row in rows], ["h-2", "h-1"])
        self.assertTrue(all(row["incoming_staff_id"] == "staff-in" for row in rows))
        self.assertEqual(rows[0]["status"], "pending")

    def test_manager_can_read_venue_inbox_but_foreign_venue_cannot(self):
        self.assertEqual(len(list_handover_inbox(self.db, principal=MANAGER)), 2)
        foreign = SimpleNamespace(**{**vars(MANAGER), "venue_id": "venue-b"})
        self.assertEqual(list_handover_inbox(self.db, principal=foreign), ())

    def test_unrelated_staff_gets_empty_inbox(self):
        outsider = SimpleNamespace(**{**vars(INCOMING), "staff_id": "staff-other"})
        self.assertEqual(list_handover_inbox(self.db, principal=outsider), ())

    def test_limit_is_bounded_and_boolean_is_not_integer_limit(self):
        with self.assertRaises(ValueError):
            list_handover_inbox(self.db, principal=INCOMING, limit=0)
        with self.assertRaises(ValueError):
            list_handover_inbox(self.db, principal=INCOMING, limit=True)
        self.assertEqual(len(list_handover_inbox(self.db, principal=INCOMING, limit=1)), 1)


if __name__ == "__main__":
    unittest.main()
