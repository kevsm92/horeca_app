"""SQLite regression for a seat-vs-capacity-shrink race on one physical table.

Both operations use independent connections and BEGIN IMMEDIATE. Only serializable
outcomes are accepted: seating wins and shrink is rejected, or shrink wins and
seating is rejected. Synthetic data and a temporary on-disk database only.

Run: python -m unittest backend.test_sqlite_seat_capacity_race
"""
import os
import sqlite3
import tempfile
import threading
import unittest

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE physical_tables (
 venue_id TEXT NOT NULL, table_id TEXT NOT NULL,
 capacity_seats INTEGER NOT NULL CHECK(capacity_seats>=1),
 active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1)),
 PRIMARY KEY(venue_id,table_id)
);
CREATE TABLE seating_sessions (
 venue_id TEXT NOT NULL, session_id TEXT NOT NULL, table_id TEXT NOT NULL,
 guest_count INTEGER NOT NULL CHECK(guest_count>=1),
 state TEXT NOT NULL CHECK(state IN ('active','closed')),
 PRIMARY KEY(venue_id,session_id),
 FOREIGN KEY(venue_id,table_id) REFERENCES physical_tables(venue_id,table_id)
);
CREATE UNIQUE INDEX one_active_session_per_table
 ON seating_sessions(venue_id,table_id) WHERE state='active';
CREATE TRIGGER seating_insert_guard
BEFORE INSERT ON seating_sessions WHEN NEW.state='active'
BEGIN
 SELECT RAISE(ABORT,'table inactive or capacity exceeded')
 WHERE NOT EXISTS (
  SELECT 1 FROM physical_tables t
  WHERE t.venue_id=NEW.venue_id AND t.table_id=NEW.table_id
   AND t.active=1 AND NEW.guest_count<=t.capacity_seats
 );
END;
CREATE TRIGGER table_capacity_guard
BEFORE UPDATE OF capacity_seats,active ON physical_tables
BEGIN
 SELECT RAISE(ABORT,'active seating exceeds new table capacity or table deactivated')
 WHERE EXISTS (
  SELECT 1 FROM seating_sessions s
  WHERE s.venue_id=NEW.venue_id AND s.table_id=NEW.table_id
   AND s.state='active' AND (NEW.active=0 OR s.guest_count>NEW.capacity_seats)
 );
END;
"""


class SeatCapacityRaceTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        with sqlite3.connect(self.path) as db:
            db.executescript(SCHEMA)
            db.execute("INSERT INTO physical_tables VALUES ('v','t',4,1)")

    def tearDown(self):
        os.unlink(self.path)

    def test_seat_vs_shrink_is_serializable(self):
        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def run(operation):
            db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            try:
                barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                if operation == "seat":
                    db.execute(
                        "INSERT INTO seating_sessions VALUES ('v','s','t',3,'active')"
                    )
                else:
                    db.execute(
                        "UPDATE physical_tables SET capacity_seats=2 "
                        "WHERE venue_id='v' AND table_id='t'"
                    )
                db.commit()
                outcome = "committed"
            except sqlite3.IntegrityError:
                db.rollback()
                outcome = "conflict"
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()
            with lock:
                outcomes.append(outcome)

        threads = [
            threading.Thread(target=run, args=(operation,))
            for operation in ("seat", "shrink")
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=8)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(outcomes), 2)
        with sqlite3.connect(self.path) as db:
            capacity = db.execute(
                "SELECT capacity_seats FROM physical_tables "
                "WHERE venue_id='v' AND table_id='t'"
            ).fetchone()[0]
            guests = db.execute(
                "SELECT COALESCE(MAX(guest_count),0) FROM seating_sessions "
                "WHERE venue_id='v' AND table_id='t' AND state='active'"
            ).fetchone()[0]

        self.assertGreaterEqual(capacity, guests)
        self.assertEqual(sorted(outcomes), ["committed", "conflict"])


if __name__ == "__main__":
    unittest.main()
