"""Focused tests for venue-scoped staff lifecycle."""
import sqlite3
from datetime import datetime, timezone
import pytest
from staff_lifecycle import init_schema, onboard_staff, transition_staff, read_staff_lifecycle

NOW = datetime(2026, 12, 24, 9, tzinfo=timezone.utc)
M = type("Principal", (), {"staff_id":"manager-a","venue_id":"venue-a",
    "role":"manager","authenticated":True})()
OTHER = type("Principal", (), {"staff_id":"manager-b","venue_id":"venue-b",
    "role":"owner","authenticated":True})()
EMPLOYEE = type("Principal", (), {"staff_id":"staff-a","venue_id":"venue-a",
    "role":"staff","authenticated":True})()

@pytest.fixture
def db():
    conn=sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    init_schema(conn)
    yield conn
    conn.close()

def onboard(db):
    return onboard_staff(db, principal=M, staff_id="fictional-1",
        display_name="Synthetic Worker", occurred_at=NOW)

def test_onboarding_is_pending_and_audited(db):
    assert onboard(db)==1
    record=read_staff_lifecycle(db,principal=M,staff_id="fictional-1")
    assert record["status"]=="pending"
    assert record["events"][0]["actor_staff_id"]=="manager-a"

def test_activation_offboarding_and_terminal_state(db):
    onboard(db)
    assert transition_staff(db,principal=M,staff_id="fictional-1",
        target_status="active",expected_revision=1,occurred_at=NOW)==2
    assert transition_staff(db,principal=M,staff_id="fictional-1",
        target_status="offboarded",expected_revision=2,occurred_at=NOW)==3
    with pytest.raises(ValueError,match="invalid"):
        transition_staff(db,principal=M,staff_id="fictional-1",
            target_status="active",expected_revision=3,occurred_at=NOW)

def test_revision_conflict_rejected(db):
    onboard(db)
    with pytest.raises(ValueError,match="revision conflict"):
        transition_staff(db,principal=M,staff_id="fictional-1",
            target_status="active",expected_revision=2,occurred_at=NOW)

def test_cross_venue_isolation(db):
    onboard(db)
    with pytest.raises(LookupError):
        read_staff_lifecycle(db,principal=OTHER,staff_id="fictional-1")
    with pytest.raises(LookupError):
        transition_staff(db,principal=OTHER,staff_id="fictional-1",
            target_status="active",expected_revision=1,occurred_at=NOW)

def test_non_manager_and_unauthenticated_rejected(db):
    unauth=type("Principal",(),{"staff_id":"m","venue_id":"venue-a",
        "role":"manager","authenticated":False})()
    for principal in (EMPLOYEE,unauth):
        with pytest.raises(PermissionError):
            onboard_staff(db,principal=principal,staff_id="x",
                display_name="Synthetic",occurred_at=NOW)

def test_naive_timestamp_and_blank_name_rejected(db):
    with pytest.raises(ValueError,match="timezone-aware"):
        onboard_staff(db,principal=M,staff_id="x",display_name="Synthetic",
            occurred_at=datetime(2026,12,24,9))
    with pytest.raises(ValueError,match="display_name"):
        onboard_staff(db,principal=M,staff_id="x",display_name=" ",
            occurred_at=NOW)

def test_audit_events_cannot_be_updated_or_deleted(db):
    onboard(db)
    with pytest.raises(sqlite3.IntegrityError,match="append-only"):
        db.execute("DELETE FROM venue_staff_lifecycle_events")
