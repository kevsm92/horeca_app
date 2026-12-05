"""SQLite-level active seating uniqueness contract.

This executable contract complements the pure domain checks in
contracts/test_table_seating.py. It demonstrates the database constraints
required for production atomicity; it is deliberately isolated until the
repository's canonical seating-session schema is verified.

Run: python -m unittest backend.test_sqlite_active_seating_constraints
"""
import sqlite3
import unittest


SCHEMA = """
CREATE TABLE seating_sessions (
    id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    table_id TEXT NOT NULL,
    booking_id TEXT NOT NULL,
    guest_count INTEGER NOT NULL
        CHECK(typeof(guest_count) = 'integer' AND guest_count > 0),
    active INTEGER NOT NULL CHECK(active IN (0, 1))
);
CREATE UNIQUE INDEX one_active_session_per_table
    ON seating_sessions(venue_id, table_id) WHERE active = 1;
CREATE UNIQUE INDEX one_active_session_per_booking
    ON seating_sessions(venue_id, booking_id) WHERE active = 1;
"""


class ActiveSeatingConstraintTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(SCHEMA)

    def tearDown(self):
        self.db.close()

    def add(self, session_id, venue, table, booking, guests=2, active=1):
        self.db.execute(
            "INSERT INTO seating_sessions VALUES (?, ?, ?, ?, ?, ?)",
            (session_id, venue, table, booking, guests, active),
        )

    def test_one_active_session_per_physical_table(self):
        self.add("s1", "v1", "t1", "b1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.add("s2", "v1", "t1", "b2")

    def test_one_active_table_per_booking(self):
        self.add("s1", "v1", "t1", "b1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.add("s2", "v1", "t2", "b1")

    def test_constraints_are_venue_scoped(self):
        self.add("s1", "v1", "t1", "b1")
        self.add("s2", "v2", "t1", "b1")
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM seating_sessions").fetchone()[0],
            2,
        )

    def test_closing_session_releases_table_and_booking(self):
        self.add("s1", "v1", "t1", "b1")
        self.db.execute(
            "UPDATE seating_sessions SET active = 0 WHERE id = 's1'"
        )
        self.add("s2", "v1", "t1", "b2")
        self.add("s3", "v1", "t2", "b1")

    def test_nonpositive_guest_count_is_rejected_by_storage(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add("s1", "v1", "t1", "b1", guests=0)

    def test_fractional_guest_count_is_rejected_by_storage(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add("s1", "v1", "t1", "b1", guests=1.5)

    def test_boolean_rejection_remains_a_domain_validation_duty(self):
        # SQLite binds bool as INTEGER 0/1; its storage layer cannot distinguish
        # True from 1. The application boundary must reject bool explicitly.
        self.add("s1", "v1", "t1", "b1", guests=True)
        self.assertEqual(
            self.db.execute("SELECT guest_count FROM seating_sessions").fetchone()[0],
            1,
        )


if __name__ == "__main__":
    unittest.main()
