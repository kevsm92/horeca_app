"""SQLite regression for a seat-vs-capacity-shrink race using checked-in reference DDL.

Both operations use independent connections and BEGIN IMMEDIATE. Loading the same
schema and guards as the other offline seating regressions avoids a second,
drifting copy of the invariant definitions. Synthetic data only.
Run: python -m unittest backend.test_sqlite_seat_capacity_race
"""
import os
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DDL_FILES = (
    ROOT / "reference" / "tables" / "sqlite_seating_schema.sql",
    ROOT / "reference" / "tables" / "sqlite_capacity_guards.sql",
)


class SeatCapacityRaceTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        with sqlite3.connect(self.path) as db:
            for ddl_file in DDL_FILES:
                db.executescript(ddl_file.read_text(encoding="utf-8"))
            db.execute("INSERT INTO physical_tables VALUES ('v','t',4,1)")

    def tearDown(self):
        os.unlink(self.path)

    def test_seat_vs_shrink_is_serializable(self):
        barrier = threading.Barrier(2)
        outcomes = []
        errors = []
        lock = threading.Lock()

        def run(operation):
            db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            try:
                barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                if operation == "seat":
                    db.execute("INSERT INTO seating_sessions VALUES ('v','s','t',3,'active')")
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
            except Exception as exc:
                db.rollback()
                with lock:
                    errors.append(repr(exc))
                outcome = "error"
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
        self.assertEqual(errors, [])
        self.assertEqual(sorted(outcomes), ["committed", "conflict"])
        with sqlite3.connect(self.path) as db:
            capacity = db.execute(
                "SELECT capacity_seats FROM physical_tables "
                "WHERE venue_id='v' AND table_id='t'"
            ).fetchone()[0]
            guests = db.execute(
                "SELECT COALESCE(MAX(guest_count),0) FROM seating_sessions "
                "WHERE venue_id='v' AND table_id='t' AND state='active'"
            ).fetchone()[0]
            active_count = db.execute(
                "SELECT COUNT(*) FROM seating_sessions "
                "WHERE venue_id='v' AND table_id='t' AND state='active'"
            ).fetchone()[0]

        self.assertGreaterEqual(capacity, guests)
        self.assertLessEqual(active_count, 1)


if __name__ == "__main__":
    unittest.main()
