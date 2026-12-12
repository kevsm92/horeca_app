"""SQLite regression: closing an occupied session races table deactivation.

Both operations serialize on independent connections. Deactivation may only
commit after the active seating has closed; if it wins first, its occupancy
guard rejects it and the close may then commit. Synthetic data only.
Run: python -m unittest backend.test_sqlite_close_deactivation_race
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


class CloseDeactivationRaceTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite3")
        os.close(fd)
        with sqlite3.connect(self.path) as db:
            for ddl_file in DDL_FILES:
                db.executescript(ddl_file.read_text(encoding="utf-8"))
            db.execute("INSERT INTO physical_tables VALUES ('v','t',4,1)")
            db.execute(
                "INSERT INTO seating_sessions VALUES ('v','s','t',2,'active')"
            )

    def tearDown(self):
        os.unlink(self.path)

    def test_close_racing_deactivation_never_disables_occupied_table(self):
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
                        "WHERE venue_id='v' AND session_id='s' AND state='active'"
                    )
                    if result.rowcount != 1:
                        raise AssertionError("active session disappeared")
                else:
                    result = db.execute(
                        "UPDATE physical_tables SET active=0 "
                        "WHERE venue_id='v' AND table_id='t' AND active=1"
                    )
                    if result.rowcount != 1:
                        raise AssertionError("physical table disappeared")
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
            for operation in ("close", "deactivate")
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=8)

        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(errors, [])
        self.assertEqual(len(outcomes), 2)
        self.assertNotIn(("close", "error"), outcomes)
        self.assertNotIn(("deactivate", "error"), outcomes)

        with sqlite3.connect(self.path) as db:
            state = db.execute(
                "SELECT state FROM seating_sessions WHERE venue_id='v' AND session_id='s'"
            ).fetchone()[0]
            active = db.execute(
                "SELECT active FROM physical_tables WHERE venue_id='v' AND table_id='t'"
            ).fetchone()[0]
            open_sessions = db.execute(
                "SELECT COUNT(*) FROM seating_sessions "
                "WHERE venue_id='v' AND table_id='t' AND state='active'"
            ).fetchone()[0]

        self.assertEqual(state, "closed")
        self.assertEqual(open_sessions, 0)
        self.assertIn(("close", "committed"), outcomes)
        # If deactivation acquires the write lock first, the occupancy trigger
        # rejects it; the close then commits and the table remains active.
        self.assertIn(("deactivate", "committed"), outcomes) if active == 0 else self.assertIn(("deactivate", "conflict"), outcomes)
        self.assertIn(active, (0, 1))
        self.assertFalse(active == 0 and open_sessions != 0)


if __name__ == "__main__":
    unittest.main()
