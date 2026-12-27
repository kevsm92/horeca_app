import sqlite3, unittest
from pathlib import Path
from types import SimpleNamespace
from backend.employee_recurring_availability_withdrawal import withdraw_availability_correction, correction_withdrawal_status
from backend.employee_recurring_availability_correction import review_availability_correction
ROOT=Path(__file__).parent
class AvailabilityCorrectionWithdrawalTests(unittest.TestCase):
 def setUp(self):
  self.db=sqlite3.connect(":memory:"); self.db.execute("PRAGMA foreign_keys=ON")
  for name in ("2026-12-10_staff_identity.sql","2026-12-24_recurring_weekly_availability.sql","2026-12-25_availability_correction_requests.sql","2026-12-25_availability_correction_request_guards.sql"):
   self.db.executescript((ROOT/"migrations"/name).read_text())
  self.db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)",("s1","v1","Synthetic","active","2026-12-27T00:00:00Z","2026-12-27T00:00:00Z"))
  self.db.execute("""INSERT INTO staff_weekly_availability_preference(venue_id,preference_id,employee_id,weekday,local_start,local_end,timezone_name,starts_on,ends_on,label,status,revision,created_at_utc,updated_at_utc) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",("v1","p1","s1",0,"09:00","17:00","Europe/Brussels","2027-01-04",None,"Synthetic","active",1,"2026-12-27T00:00:00Z","2026-12-27T00:00:00Z"))
  self.db.execute("""INSERT INTO staff_weekly_availability_correction_request(venue_id,request_id,preference_id,employee_id,requested_by,base_revision,requested_local_start,requested_local_end,reason,status,created_at_utc) VALUES(?,?,?,?,?,?,?,?,?,'pending',?)""",("v1","r1","p1","s1","s1",1,"10:00","18:00","Synthetic","2026-12-27T01:00:00Z"))
  self.db.execute("""INSERT INTO staff_weekly_availability_correction_event(event_id,venue_id,request_id,actor_id,action,recorded_at_utc) VALUES('submit:r1','v1','r1','s1','submitted','2026-12-27T01:00:00Z')""")
  self.db.executescript((ROOT/"migrations"/"2026-12-27_availability_correction_withdrawal.sql").read_text()); self.db.commit()
  self.employee=SimpleNamespace(authenticated=True,venue_id="v1",staff_id="s1")
  self.foreign=SimpleNamespace(authenticated=True,venue_id="v2",staff_id="s1")
 def tearDown(self): self.db.close()
 def withdraw(self,**kw):
  args=dict(db=self.db,principal=self.employee,request_id="r1",event_id="withdraw:r1",withdrawn_at_utc="2026-12-27T02:00:00Z"); args.update(kw)
  return withdraw_availability_correction(**args)
 def test_owner_withdrawal_preserves_original_request(self):
  self.assertTrue(self.withdraw()); self.assertEqual(self.db.execute("SELECT status,reason FROM staff_weekly_availability_correction_request").fetchone(),("pending","Synthetic"))
  self.assertTrue(correction_withdrawal_status(db=self.db,principal=self.employee,request_id="r1")["withdrawn"])
 def test_exact_replay_and_event_collision(self):
  self.withdraw(); self.assertFalse(self.withdraw())
  with self.assertRaises(ValueError): self.withdraw(withdrawn_at_utc="2026-12-27T03:00:00Z")
 def test_employee_and_venue_scope(self):
  with self.assertRaises(PermissionError): self.withdraw(principal=self.foreign)
  with self.assertRaises(PermissionError): correction_withdrawal_status(db=self.db,principal=self.foreign,request_id="r1")
 def test_reviewed_request_cannot_be_withdrawn(self):
  self.db.execute("UPDATE staff_weekly_availability_correction_request SET status='rejected',reviewed_by='m1',reviewed_at_utc='2026-12-27T02:00:00Z'"); self.db.commit()
  with self.assertRaises(RuntimeError): self.withdraw()
 def test_manager_cannot_review_after_withdrawal(self):
  self.withdraw(); manager=SimpleNamespace(authenticated=True,venue_id="v1",staff_id="m1",can_manage_staff=True)
  with self.assertRaisesRegex(RuntimeError,"withdrawn"):
   review_availability_correction(db=self.db,principal=manager,request_id="r1",decision="approved",event_id="review1",reviewed_at_utc="2026-12-27T03:00:00Z")
 def test_withdrawal_is_append_only(self):
  self.withdraw()
  with self.assertRaisesRegex(sqlite3.IntegrityError,"append-only"): self.db.execute("UPDATE staff_weekly_availability_correction_withdrawal SET withdrawn_at_utc='x'")
  with self.assertRaisesRegex(sqlite3.IntegrityError,"retained for audit"): self.db.execute("DELETE FROM staff_weekly_availability_correction_withdrawal")
 def test_auth_and_timestamp_fail_closed(self):
  with self.assertRaises(PermissionError): self.withdraw(principal=SimpleNamespace(authenticated=False,venue_id="v1",staff_id="s1"))
  with self.assertRaises(ValueError): self.withdraw(withdrawn_at_utc="yesterday")
if __name__=="__main__": unittest.main()
