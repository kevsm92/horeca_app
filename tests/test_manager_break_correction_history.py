import sqlite3
from types import SimpleNamespace

import pytest

from backend.manager_break_correction_history import manager_break_correction_history


def setup_db():
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE break_correction_decisions (
        venue_id TEXT NOT NULL, request_id TEXT NOT NULL, revision INTEGER NOT NULL,
        actor_id TEXT NOT NULL, action TEXT NOT NULL, decided_at TEXT NOT NULL,
        note TEXT NOT NULL, event_id TEXT NOT NULL, payload TEXT NOT NULL,
        PRIMARY KEY (venue_id, request_id, revision)
    )""")
    rows = [
        ("v1", "r1", 2, "m1", "APPROVED", "2026-12-30T09:00:00+00:00", "", "e1", "{}"),
        ("v1", "r2", 2, "m2", "REJECTED", "2026-12-31T09:00:00+00:00", "", "e2", "{}"),
        ("v1", "r3", 2, "m1", "APPROVED", "2026-12-31T09:00:00+00:00", "", "e3", "{}"),
        ("v2", "secret", 2, "m9", "APPROVED", "2026-12-31T10:00:00+00:00", "private", "e9", "{}"),
    ]
    db.executemany("INSERT INTO break_correction_decisions VALUES (?,?,?,?,?,?,?,?,?)", rows)
    return db


def principal(**kwargs):
    values = dict(authenticated=True, role="manager", venue_id="v1")
    values.update(kwargs)
    return SimpleNamespace(**values)


def test_history_is_venue_scoped_and_omits_free_text():
    result = manager_break_correction_history(principal=principal(), db=setup_db())
    assert [row["request_id"] for row in result["decisions"]] == ["r3", "r2", "r1"]
    assert all("note" not in row and "payload" not in row for row in result["decisions"])
    assert result["source_attendance_mutated"] is False


def test_history_paginates_without_duplicates():
    db = setup_db()
    first = manager_break_correction_history(principal=principal(), db=db, limit=2)
    second = manager_break_correction_history(
        principal=principal(), db=db, limit=2, before=first["next_cursor"]
    )
    assert [x["request_id"] for x in first["decisions"]] == ["r3", "r2"]
    assert [x["request_id"] for x in second["decisions"]] == ["r1"]
    assert second["next_cursor"] is None


@pytest.mark.parametrize("p", [
    principal(authenticated=False),
    principal(role="staff"),
    principal(venue_id=""),
])
def test_requires_authenticated_manager_with_trusted_venue(p):
    with pytest.raises(PermissionError):
        manager_break_correction_history(principal=p, db=setup_db())


def test_rejects_invalid_limit_and_cursor():
    db = setup_db()
    with pytest.raises(ValueError):
        manager_break_correction_history(principal=principal(), db=db, limit=True)
    with pytest.raises(ValueError):
        manager_break_correction_history(principal=principal(), db=db, before={"venue_id": "v2"})


def test_rejects_naive_cursor_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        manager_break_correction_history(
            principal=principal(), db=setup_db(),
            before={"decided_at": "2026-12-31T09:00:00", "request_id": "r3", "revision": 2},
        )
