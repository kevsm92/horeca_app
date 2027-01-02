"""SQLite regression for a Seat-vs-table-deactivation race.

Uses independent connections and the checked-in offline reference DDL.
Only serializable outcomes are accepted: either seating commits and deactivation
is rejected, or deactivation commits and seating is rejected. Synthetic data only.
Run: python -m unittest backend.test_sqlite_seat_deactivation_race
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


class SeatDeactivationRaceTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        with sqlite3.connect(self.path) as db:
            for ddl_file in DDL_FILES:
                db.executescript(ddl_file.read_text(encoding="utf-8"))
            db.execute("INSERT INTO physical_tables VALUES ('v','t',4,1)")

    def tearDown(self):
        os.unlink(self.path)

    def test_seat_vs_deactivate_is_serializable(self):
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
                    db.execute(
                        "INSERT INTO seating_sessions VALUES ('v','s','t',3,'active')"
                    )
                else:
                    db.execute(
                        "UPDATE physical_tables SET active=0 "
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
            for operation in ("seat", "deactivate")
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=8)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        self.assertEqual(sorted(outcomes), ["committed", "conflict"])

        with sqlite3.connect(self.path) as db:
            active = db.execute(
                "SELECT active FROM physical_tables "
                "WHERE venue_id='v' AND table_id='t'"
            ).fetchone()[0]
            sessions = db.execute(
                "SELECT COUNT(*) FROM seating_sessions "
                "WHERE venue_id='v' AND table_id='t' AND state='active'"
            ).fetchone()[0]
        self.assertFalse(active == 0 and sessions == 1)


if __name__ == "__main__":
    unittest.main()
