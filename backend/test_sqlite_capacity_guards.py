"""SQLite regression tests for capacity changes against active seating.

Exercises the repository's offline reference schema and guards. This is not a
production migration or API integration.
Run: python -m unittest backend.test_sqlite_capacity_guards
"""
import sqlite3
import unittest

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE physical_tables (
 venue_id TEXT NOT NULL, table_id TEXT NOT NULL,
 capacity_seats INTEGER NOT NULL CHECK(capacity_seats >= 1),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 PRIMARY KEY(venue_id, table_id)
);
CREATE TABLE seating_sessions (
 venue_id TEXT NOT NULL, session_id TEXT NOT NULL, table_id TEXT NOT NULL,
 guest_count INTEGER NOT NULL CHECK(guest_count >= 1),
 state TEXT NOT NULL CHECK(state IN ('active','closed')),
 PRIMARY KEY(venue_id, session_id),
 FOREIGN KEY(venue_id,table_id) REFERENCES physical_tables(venue_id,table_id)
);
CREATE UNIQUE INDEX one_active_session_per_table
 ON seating_sessions(venue_id,table_id) WHERE state='active';
CREATE TRIGGER seating_insert_guard
BEFORE INSERT ON seating_sessions WHEN NEW.state='active'
BEGIN
 SELECT RAISE(ABORT, 'table inactive or capacity exceeded')
 WHERE NOT EXISTS (
  SELECT 1 FROM physical_tables t
  WHERE t.venue_id=NEW.venue_id AND t.table_id=NEW.table_id
    AND t.active=1 AND NEW.guest_count<=t.capacity_seats
 );
END;
CREATE TRIGGER seating_update_guard
BEFORE UPDATE OF venue_id,table_id,guest_count,state ON seating_sessions
WHEN NEW.state='active'
BEGIN
 SELECT RAISE(ABORT, 'table inactive or capacity exceeded')
 WHERE NOT EXISTS (
  SELECT 1 FROM physical_tables t
  WHERE t.venue_id=NEW.venue_id AND t.table_id=NEW.table_id
    AND t.active=1 AND NEW.guest_count<=t.capacity_seats
 );
END;
CREATE TRIGGER table_capacity_guard
BEFORE UPDATE OF capacity_seats,active ON physical_tables
BEGIN
 SELECT RAISE(ABORT, 'active seating exceeds new table capacity or table deactivated')
 WHERE EXISTS (
  SELECT 1 FROM seating_sessions s
  WHERE s.venue_id=NEW.venue_id AND s.table_id=NEW.table_id
    AND s.state='active' AND (NEW.active=0 OR s.guest_count>NEW.capacity_seats)
 );
END;
"""


class ActiveSeatingCapacityGuardTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(SCHEMA)
        self.db.execute(
            "INSERT INTO physical_tables VALUES ('v1','t1',4,1)"
        )
        self.db.execute(
            "INSERT INTO seating_sessions VALUES ('v1','s1','t1',3,'active')"
        )

    def tearDown(self):
        self.db.close()

    def test_reject_capacity_below_active_guest_count_without_mutation(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE physical_tables SET capacity_seats=2 "
                "WHERE venue_id='v1' AND table_id='t1'"
            )
        self.assertEqual(
            self.db.execute("SELECT capacity_seats FROM physical_tables").fetchone()[0],
            4,
        )
        self.assertEqual(
            self.db.execute("SELECT guest_count FROM seating_sessions").fetchone()[0],
            3,
        )

    def test_reject_deactivation_while_occupied(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE physical_tables SET active=0 "
                "WHERE venue_id='v1' AND table_id='t1'"
            )
        self.assertEqual(
            self.db.execute("SELECT active FROM physical_tables").fetchone()[0], 1
        )

    def test_allow_capacity_reduction_to_exact_active_occupancy(self):
        self.db.execute(
            "UPDATE physical_tables SET capacity_seats=3 "
            "WHERE venue_id='v1' AND table_id='t1'"
        )
        self.assertEqual(
            self.db.execute("SELECT capacity_seats FROM physical_tables").fetchone()[0],
            3,
        )

    def test_allow_deactivation_after_session_is_closed(self):
        self.db.execute(
            "UPDATE seating_sessions SET state='closed' "
            "WHERE venue_id='v1' AND session_id='s1'"
        )
        self.db.execute(
            "UPDATE physical_tables SET active=0 "
            "WHERE venue_id='v1' AND table_id='t1'"
        )
        self.assertEqual(
            self.db.execute("SELECT active FROM physical_tables").fetchone()[0], 0
        )


if __name__ == "__main__":
    unittest.main()
