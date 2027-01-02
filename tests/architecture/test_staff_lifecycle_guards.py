"""Focused SQLite tests for staff-lifecycle-guards-v1.sql.

Run from repository root:
    python -m unittest tests.architecture.test_staff_lifecycle_guards -v

These tests use an isolated schema fixture, not the application database.
"""
from pathlib import Path
import sqlite3
import unittest


ROOT = Path(__file__).resolve().parents[2]
GUARDS = ROOT / "docs" / "architecture" / "staff-lifecycle-guards-v1.sql"

BASE_SCHEMA = """
CREATE TABLE staff_employment_episodes (
    business_id TEXT NOT NULL,
    venue_id TEXT NOT NULL,
    episode_id TEXT NOT NULL,
    staff_id TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL
      CHECK (lifecycle_state IN ('INVITED','ACTIVE','SUSPENDED','OFFBOARDED')),
    started_at_utc TEXT,
    ended_at_utc TEXT,
    created_at_utc TEXT NOT NULL,
    PRIMARY KEY (business_id, venue_id, episode_id),
    CHECK (ended_at_utc IS NULL OR started_at_utc IS NULL OR ended_at_utc >= started_at_utc),
    CHECK ((lifecycle_state = 'OFFBOARDED' AND ended_at_utc IS NOT NULL)
        OR lifecycle_state <> 'OFFBOARDED')
);
"""


def database():
    connection = sqlite3.connect(":memory:")
    connection.executescript(BASE_SCHEMA)
    connection.executescript(GUARDS.read_text(encoding="utf-8"))
    return connection


def insert_episode(connection, episode, venue="venue-a", state="ACTIVE", ended=None):
    connection.execute(
        """INSERT INTO staff_employment_episodes
           (business_id, venue_id, episode_id, staff_id, lifecycle_state,
            started_at_utc, ended_at_utc, created_at_utc)
           VALUES ('business-a', ?, ?, 'staff-1', ?, NULL, ?, '2026-12-25T00:00:00Z')""",
        (venue, episode, state, ended),
    )


class StaffLifecycleGuardTests(unittest.TestCase):
    def test_only_one_open_episode_per_venue(self):
        db = database()
        insert_episode(db, "episode-1")
        with self.assertRaises(sqlite3.IntegrityError):
            insert_episode(db, "episode-2", state="INVITED")
        insert_episode(db, "episode-other-venue", venue="venue-b")

    def test_suspend_reactivate_and_rehire(self):
        db = database()
        insert_episode(db, "episode-1")
        db.execute("UPDATE staff_employment_episodes SET lifecycle_state='SUSPENDED' WHERE episode_id='episode-1'")
        db.execute("UPDATE staff_employment_episodes SET lifecycle_state='ACTIVE' WHERE episode_id='episode-1'")
        db.execute(
            """UPDATE staff_employment_episodes
               SET lifecycle_state='OFFBOARDED', ended_at_utc='2026-12-25T16:00:00Z'
               WHERE episode_id='episode-1'"""
        )
        insert_episode(db, "episode-2", state="INVITED")

    def test_invalid_transition_is_rejected(self):
        db = database()
        insert_episode(db, "episode-1")
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE staff_employment_episodes SET lifecycle_state='INVITED' WHERE episode_id='episode-1'")

    def test_offboarded_is_terminal(self):
        db = database()
        insert_episode(db, "episode-1", state="OFFBOARDED", ended="2026-12-25T16:00:00Z")
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute(
                """UPDATE staff_employment_episodes
                   SET lifecycle_state='ACTIVE', ended_at_utc=NULL WHERE episode_id='episode-1'"""
            )

    def test_offboarding_requires_end_timestamp(self):
        db = database()
        insert_episode(db, "episode-1")
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE staff_employment_episodes SET lifecycle_state='OFFBOARDED' WHERE episode_id='episode-1'")


if __name__ == "__main__":
    unittest.main()
