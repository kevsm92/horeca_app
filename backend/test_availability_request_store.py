import sqlite3
import unittest
from pathlib import Path
from backend.availability_request_store import submit_request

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
    def test_submit_writes_request_and_audit_atomically(self):
        self.assertTrue(submit_request(self.db,request=self.request,event=self.event))
        self.assertEqual(self.db.execute("select status,revision from staff_availability_request").fetchone(),("pending",1))
        self.assertEqual(self.db.execute("select action,to_status from staff_availability_audit").fetchone(),("submitted","pending"))
        self.assertEqual(self.db.execute("select starts_at_utc,ends_at_utc from staff_availability_request").fetchone(),("2027-01-04T08:00:00+00:00","2027-01-04T16:00:00+00:00"))
    def test_duplicate_event_replay_does_not_duplicate_request(self):
        self.assertTrue(submit_request(self.db,request=self.request,event=self.event))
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

if __name__ == "__main__":
    unittest.main()
