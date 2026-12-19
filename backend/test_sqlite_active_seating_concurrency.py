"""Two-connection SQLite race test for active table/booking uniqueness.

Run: python -m unittest backend.test_sqlite_active_seating_concurrency
Uses a temporary on-disk database so both connections contend on the same
SQLite locking domain; no application/API or production schema is implied.
"""
import os
import sqlite3
import tempfile
import threading
import unittest

SCHEMA = """
CREATE TABLE seating_sessions (
    id TEXT PRIMARY KEY,
    venue_id TEXT NOT NULL,
    table_id TEXT NOT NULL,
    booking_id TEXT NOT NULL,
    guest_count INTEGER NOT NULL CHECK(typeof(guest_count)='integer' AND guest_count>0),
    active INTEGER NOT NULL CHECK(active IN (0,1))
);
CREATE UNIQUE INDEX one_active_session_per_table
    ON seating_sessions(venue_id, table_id) WHERE active=1;
CREATE UNIQUE INDEX one_active_session_per_booking
    ON seating_sessions(venue_id, booking_id) WHERE active=1;
"""


class ActiveSeatingRaceTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        with sqlite3.connect(self.path) as db:
            db.executescript(SCHEMA)

    def tearDown(self):
        os.unlink(self.path)

    def race(self, rows):
        barrier = threading.Barrier(len(rows))
        outcomes = []
        lock = threading.Lock()

        def worker(row):
            db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            try:
                barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                db.execute(
                    "INSERT INTO seating_sessions VALUES (?, ?, ?, ?, ?, 1)", row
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

        threads = [threading.Thread(target=worker, args=(row,)) for row in rows]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(len(outcomes), len(rows))
        return sorted(outcomes)

    def test_two_connections_cannot_double_seat_one_physical_table(self):
        outcomes = self.race([
            ("s1", "v1", "t1", "b1", 2),
            ("s2", "v1", "t1", "b2", 2),
        ])
        self.assertEqual(outcomes, ["committed", "conflict"])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM seating_sessions WHERE active=1 AND venue_id='v1' AND table_id='t1'"
            ).fetchone()[0], 1)

    def test_two_connections_cannot_seat_one_booking_twice(self):
        outcomes = self.race([
            ("s1", "v1", "t1", "b1", 2),
            ("s2", "v1", "t2", "b1", 2),
        ])
        self.assertEqual(outcomes, ["committed", "conflict"])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute(
                "SELECT COUNT(*) FROM seating_sessions WHERE active=1 AND venue_id='v1' AND booking_id='b1'"
            ).fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
