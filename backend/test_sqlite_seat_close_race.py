"""SQLite regression for seating a replacement while the prior session closes.

Independent connections race a new Seat command against closing the current
session. The only valid outcomes are: the new seat loses before close, or it
commits after close. More than one active session is never permitted.
Synthetic data only. Run: python -m unittest backend.test_sqlite_seat_close_race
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


class SeatCloseRaceTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        with sqlite3.connect(self.path) as db:
            for ddl_file in DDL_FILES:
                db.executescript(ddl_file.read_text(encoding="utf-8"))
            db.execute("INSERT INTO physical_tables VALUES ('v','t',4,1)")
            db.execute(
                "INSERT INTO seating_sessions VALUES ('v','old','t',2,'active')"
            )

    def tearDown(self):
        os.unlink(self.path)

    def test_replacement_seat_racing_close_never_overlaps_sessions(self):
        barrier = threading.Barrier(2)
        outcomes = []
        errors = []
        lock = threading.Lock()

        def run(operation):
            db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            try:
                barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                if operation == "close":
                    result = db.execute(
                        "UPDATE seating_sessions SET state='closed' "
                        "WHERE venue_id='v' AND session_id='old' AND state='active'"
                    )
                    if result.rowcount != 1:
                        raise AssertionError("prior active session disappeared")
                else:
                    db.execute(
                        "INSERT INTO seating_sessions "
                        "VALUES ('v','replacement','t',2,'active')"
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
                outcomes.append((operation, outcome))

        threads = [
            threading.Thread(target=run, args=(operation,))
            for operation in ("close", "seat")
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=8)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        self.assertEqual(len(outcomes), 2)
        self.assertNotIn(("seat", "error"), outcomes)
        self.assertNotIn(("close", "error"), outcomes)

        with sqlite3.connect(self.path) as db:
            prior_state = db.execute(
                "SELECT state FROM seating_sessions "
                "WHERE venue_id='v' AND session_id='old'"
            ).fetchone()[0]
            active = db.execute(
                "SELECT COUNT(*) FROM seating_sessions "
                "WHERE venue_id='v' AND table_id='t' AND state='active'"
            ).fetchone()[0]
            replacement = db.execute(
                "SELECT COUNT(*) FROM seating_sessions "
                "WHERE venue_id='v' AND session_id='replacement'"
            ).fetchone()[0]

        self.assertEqual(prior_state, "closed")
        self.assertLessEqual(active, 1)
        if ("seat", "committed") in outcomes:
            self.assertEqual(replacement, 1)
            self.assertEqual(active, 1)
        else:
            self.assertEqual(replacement, 0)
            self.assertEqual(active, 0)


if __name__ == "__main__":
    unittest.main()
