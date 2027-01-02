import sqlite3
import unittest
from pathlib import Path
from backend.availability_request_store import submit_request, transition_request

ROOT = Path(__file__).parent

class AvailabilityStoreTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript((ROOT / "migrations/2026-12-10_staff_identity.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-22_staff_availability_requests.sql").read_text())
        self.db.executescript((ROOT / "migrations/2026-12-22b_availability_exact_intervals.sql").read_text())
        self.db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)", ("s1","v1","Fictional","active","2026-12-22T00:00:00Z","2026-12-22T00:00:00Z"))
        self.db.commit()
        self.request = dict(request_id="r1",venue_id="v1",staff_id="s1",kind="unavailable",starts_at="2027-01-04T08:00:00+00:00",ends_at="2027-01-04T16:00:00+00:00",status="pending",revision=1)
        self.event = dict(event_id="e1",request_id="r1",venue_id="v1",staff_id="s1",actor_id="actor1",action="submitted",occurred_at="2026-12-22T10:00:00+00:00")
    def tearDown(self):
        self.db.close()
    def submitted(self):
        self.assertTrue(submit_request(self.db,request=self.request,event=self.event))
    def test_submit_writes_request_and_audit_atomically(self):
        self.submitted()
        self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(),("pending",1))
        self.assertEqual(self.db.execute("select action,to_status from staff_availability_audit").fetchone(),("submitted","pending"))
        self.assertEqual(self.db.execute("select starts_at_utc,ends_at_utc from staff_availability_request").fetchone(),("2027-01-04T08:00:00+00:00","2027-01-04T16:00:00+00:00"))
    def test_duplicate_event_replay_does_not_duplicate_request(self):
        self.submitted()
        self.assertFalse(submit_request(self.db,request=self.request,event=self.event))
        self.assertEqual(self.db.execute("select count(*) from staff_availability_request").fetchone()[0],1)
    def test_mismatched_event_scope_rejected_before_write(self):
        with self.assertRaises(ValueError):
            submit_request(self.db,request=self.request,event=self.event | {"venue_id":"v2"})
        self.assertEqual(self.db.execute("select count(*) from staff_availability_request").fetchone()[0],0)
    def test_foreign_key_failure_rolls_back_request(self):
        with self.assertRaises(sqlite3.IntegrityError):
            submit_request(self.db,request=self.request | {"staff_id":"missing"},event=self.event | {"staff_id":"missing"})
        self.assertEqual(self.db.execute("select count(*) from staff_availability_request").fetchone()[0],0)
    def transition(self, action="accepted", expected_revision=1, **changes):
        event = dict(event_id="e2",request_id="r1",venue_id="v1",staff_id="s1",actor_id="manager1",action=action,occurred_at="2026-12-23T03:00:00+00:00")
        event.update(changes)
        return transition_request(self.db,event=event,expected_revision=expected_revision)
    def test_manager_decision_updates_revision_and_appends_audit_atomically(self):
        self.submitted()
        self.assertTrue(self.transition("accepted"))
        self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(),("accepted",2))
        self.assertEqual(self.db.execute("select action,from_status,to_status,request_revision from staff_availability_audit where event_id='e2'").fetchone(),("accepted","pending","accepted",2))
    def test_employee_withdrawal_uses_same_atomic_transition_gate(self):
        self.submitted()
        self.assertTrue(self.transition("withdrawn",actor_id="employee1"))
        self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(),("withdrawn",2))
    def test_request_owner_cannot_accept_or_decline_and_state_is_unchanged(self):
        self.submitted()
        for action in ("accepted", "declined"):
            with self.assertRaises(PermissionError):
                self.transition(action, actor_id="s1")
            self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(), ("pending",1))
            self.assertEqual(self.db.execute("select count(*) from staff_availability_audit").fetchone()[0], 1)

    def test_declined_transition_supported(self):
        self.submitted()
        self.assertTrue(self.transition("declined"))
        self.assertEqual(self.db.execute("select status from staff_availability_request").fetchone()[0],"declined")
    def test_stale_revision_and_second_transition_fail_without_audit(self):
        self.submitted()
        with self.assertRaises(ValueError): self.transition(expected_revision=0)
        self.assertTrue(self.transition())
        with self.assertRaises(RuntimeError): self.transition(event_id="e3",expected_revision=1)
        self.assertEqual(self.db.execute("select count(*) from staff_availability_audit").fetchone()[0],2)
    def test_exact_replay_is_idempotent_but_event_id_collision_is_rejected(self):
        self.submitted()
        event = dict(event_id="e2",request_id="r1",venue_id="v1",staff_id="s1",actor_id="manager1",action="accepted",occurred_at="2026-12-23T03:00:00+00:00")
        self.assertTrue(transition_request(self.db,event=event,expected_revision=1))
        self.assertFalse(transition_request(self.db,event=event,expected_revision=1))
        with self.assertRaises(ValueError):
            transition_request(self.db,event=event | {"action":"declined"},expected_revision=1)
    def test_foreign_request_scope_cannot_be_transitioned(self):
        self.submitted()
        with self.assertRaises(PermissionError):
            self.transition(venue_id="v2")
        self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(),("pending",1))
    def test_audit_failure_rolls_back_status_change(self):
        self.submitted()
        self.db.execute("CREATE TRIGGER reject_test_audit BEFORE INSERT ON staff_availability_audit WHEN NEW.event_id='e2' BEGIN SELECT RAISE(ABORT,'test audit failure'); END")
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError): self.transition()
        self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(),("pending",1))
        self.assertEqual(self.db.execute("select count(*) from staff_availability_audit").fetchone()[0],1)


    def test_invalid_kind_timezone_and_interval_are_rejected_before_write(self):
        invalid_requests = (
            self.request | {"kind": "maybe"},
            self.request | {"timezone": "Mars/Olympus"},
            self.request | {"starts_at": "2027-01-04T08:00:00"},
            self.request | {"ends_at": "2027-01-04T07:00:00+00:00"},
            self.request | {"starts_at": "not-a-date"},
        )
        for request in invalid_requests:
            with self.subTest(request=request):
                with self.assertRaises(ValueError):
                    submit_request(self.db, request=request, event=self.event)
                self.assertEqual(
                    self.db.execute("select count(*) from staff_availability_request").fetchone()[0],
                    0,
                )
                self.assertEqual(
                    self.db.execute("select count(*) from staff_availability_audit").fetchone()[0],
                    0,
                )

    def test_valid_available_request_kind_is_preserved(self):
        request = self.request | {"kind": "available"}
        self.assertTrue(submit_request(self.db, request=request, event=self.event))
        self.assertEqual(
            self.db.execute("select kind from staff_availability_request").fetchone()[0],
            "available",
        )

if __name__ == "__main__":
    unittest.main()
