"""SQLite invariants for the venue-scoped availability-request persistence slice."""
import sqlite3
import unittest
from pathlib import Path

MIGRATION = Path(__file__).with_name("migrations") / "2026-12-22_staff_availability_requests.sql"


class StaffAvailabilityRequestSchemaTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript((Path(__file__).with_name("migrations") / "2026-12-10_staff_identity.sql").read_text())
        self.db.executescript(MIGRATION.read_text())
        self.db.execute(
            "INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            ("staff-a", "venue-a", "Fictional Staff A", "active",
             "2026-12-22T10:00:00Z", "2026-12-22T10:00:00Z"),
        )

    def tearDown(self):
        self.db.close()

    def insert_request(self):
        self.db.execute(
            """INSERT INTO staff_availability_request
            (request_id,venue_id,staff_member_id,kind,effective_from,effective_until,
             weekday,local_start,local_end,timezone,status,revision,created_at_utc,updated_at_utc)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("request-a","venue-a","staff-a","unavailable","2027-01-04","2027-01-10",
             1,"09:00","17:00","Europe/Brussels","pending",1,
             "2026-12-22T10:00:00Z","2026-12-22T10:00:00Z"),
        )

    def test_request_is_venue_bound_and_pending_by_default_contract(self):
        self.insert_request()
        row = self.db.execute(
            "SELECT status,revision FROM staff_availability_request WHERE request_id='request-a'"
        ).fetchone()
        self.assertEqual(row, ("pending", 1))

    def test_cross_venue_staff_reference_is_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO staff_availability_request
                (request_id,venue_id,staff_member_id,kind,effective_from,effective_until,
                 timezone,created_at_utc,updated_at_utc)
                VALUES ('x','venue-b','staff-a','available','2027-01-01','2027-01-02',
                        'Europe/Brussels','now','now')"""
            )

    def test_date_range_and_interval_pair_constraints(self):
        for start,end in (("2027-01-03","2027-01-02"),):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(
                    """INSERT INTO staff_availability_request
                    (request_id,venue_id,staff_member_id,kind,effective_from,effective_until,
                     timezone,created_at_utc,updated_at_utc)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                    ("bad","venue-a","staff-a","available",start,end,
                     "Europe/Brussels","now","now"),
                )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO staff_availability_request
                (request_id,venue_id,staff_member_id,kind,effective_from,effective_until,
                 timezone,local_start,created_at_utc,updated_at_utc)
                VALUES ('partial','venue-a','staff-a','available','2027-01-01','2027-01-02',
                        'Europe/Brussels','09:00','now','now')"""
            )

    def test_one_terminal_decision_advances_revision_and_audits(self):
        self.insert_request()
        self.db.execute(
            """UPDATE staff_availability_request
               SET status='accepted',revision=2,updated_at_utc=?
               WHERE request_id=? AND venue_id=? AND status='pending' AND revision=1""",
            ("2026-12-22T10:05:00Z","request-a","venue-a"),
        )
        self.assertEqual(self.db.total_changes > 0, True)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE staff_availability_request SET status='declined',revision=3
                   WHERE request_id='request-a'"""
            )
        self.db.execute(
            """INSERT INTO staff_availability_audit
            VALUES (?,?,?,?,?,?,?,?,?)""",
            ("event-a","request-a","venue-a","manager-a","accepted","pending",
             "accepted",2,"2026-12-22T10:05:00Z"),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO staff_availability_audit
                VALUES ('event-b','request-a','venue-b','manager-b','accepted',
                        'pending','accepted',2,'2026-12-22T10:05:00Z')"""
            )

    def test_audit_is_append_only(self):
        self.insert_request()
        self.db.execute(
            "INSERT INTO staff_availability_audit VALUES (?,?,?,?,?,?,?,?,?)",
            ("event-a","request-a","venue-a","staff-a","submitted",None,
             "pending",1,"2026-12-22T10:00:00Z"),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM staff_availability_audit WHERE event_id='event-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE staff_availability_audit SET actor_id='other' WHERE event_id='event-a'")


if __name__ == "__main__":
    unittest.main()
