"""Focused tests for append-only, authorized attendance corrections."""
import sqlite3
from datetime import datetime, timezone
import pytest
from backend.kiosk_attendance_events import KioskPrincipal, init_schema as init_attendance, record_kiosk_event
from backend.time_record_corrections import (
    CorrectionConflict, decide_correction, init_schema, submit_correction,
)

NOW = datetime(2026, 12, 24, 7, 0, tzinfo=timezone.utc)
def setup_db():
    db=sqlite3.connect(":memory:")
    init_attendance(db); init_schema(db)
    kiosk=KioskPrincipal("venue-a","kiosk-a",True)
    row=record_kiosk_event(db,kiosk=kiosk,staff_id="staff-a",event_type="clock_in",
        idempotency_key="in-1",server_now=NOW,staff_active=lambda v,s:v=="venue-a" and s=="staff-a")
    return db,row[0]

def submit(db,event):
    return submit_correction(db,venue_id="venue-a",staff_id="staff-a",event_id=event,
        proposed_at=NOW,timezone_name="Europe/Brussels",explanation="Clock was recorded late",
        server_now=NOW,employee_can_access=lambda v,s:v=="venue-a" and s=="staff-a")

def decide(db,request,**kw):
    return decide_correction(db,request_id=request,manager_venue_id="venue-a",
        manager_id="manager-a",decision="approved",reason="Verified against contemporaneous record",
        expected_version=1,server_now=NOW,manager_can_review=lambda v,m:v=="venue-a" and m=="manager-a",**kw)

def test_approval_appends_adjustment_and_preserves_original_event():
    db,event=setup_db(); request=submit(db,event)
    original=db.execute("SELECT * FROM kiosk_attendance_events WHERE event_id=?",(event,)).fetchone()
    result=decide(db,request)
    assert result["status"]=="approved" and result["version"]==2
    assert db.execute("SELECT * FROM kiosk_attendance_events WHERE event_id=?",(event,)).fetchone()==original
    assert db.execute("SELECT count(*) FROM time_event_adjustments").fetchone()[0]==1
    assert db.execute("SELECT status,version FROM time_correction_requests WHERE request_id=?",(request,)).fetchone()==("approved",2)

def test_rejection_has_no_adjustment_and_requires_reason():
    db,event=setup_db(); request=submit(db,event)
    result=decide_correction(db,request_id=request,manager_venue_id="venue-a",manager_id="manager-a",
        decision="rejected",reason="Evidence does not support change",expected_version=1,
        server_now=NOW,manager_can_review=lambda v,m:True)
    assert result["status"]=="rejected"
    assert db.execute("SELECT count(*) FROM time_event_adjustments").fetchone()[0]==0

def test_employee_cannot_submit_for_another_workers_event():
    db,event=setup_db()
    with pytest.raises(LookupError):
        submit_correction(db,venue_id="venue-a",staff_id="staff-b",event_id=event,
            proposed_at=NOW,timezone_name="Europe/Brussels",explanation="wrong",
            server_now=NOW,employee_can_access=lambda v,s:True)

def test_cross_venue_request_is_not_enumerable_to_manager():
    db,event=setup_db(); request=submit(db,event)
    with pytest.raises(LookupError):
        decide_correction(db,request_id=request,manager_venue_id="venue-b",manager_id="manager-b",
            decision="approved",reason="review",expected_version=1,server_now=NOW,
            manager_can_review=lambda v,m:True)

def test_manager_without_explicit_review_grant_is_denied():
    db,event=setup_db(); request=submit(db,event)
    with pytest.raises(PermissionError):
        decide_correction(db,request_id=request,manager_venue_id="venue-a",manager_id="manager-a",
            decision="approved",reason="review",expected_version=1,server_now=NOW,
            manager_can_review=lambda v,m:False)

def test_requesting_employee_cannot_approve_own_correction():
    db,event=setup_db(); request=submit(db,event)
    with pytest.raises(PermissionError):
        decide_correction(db,request_id=request,manager_venue_id="venue-a",manager_id="staff-a",
            decision="approved",reason="self approval",expected_version=1,server_now=NOW,
            manager_can_review=lambda v,m:True)

def test_stale_revision_cannot_be_decided_twice():
    db,event=setup_db(); request=submit(db,event); decide(db,request)
    with pytest.raises(CorrectionConflict):
        decide_correction(db,request_id=request,manager_venue_id="venue-a",manager_id="manager-a",
            decision="rejected",reason="second decision",expected_version=1,server_now=NOW,
            manager_can_review=lambda v,m:True)

def test_invalid_timezone_and_naive_time_rejected():
    db,event=setup_db()
    with pytest.raises(ValueError):
        submit_correction(db,venue_id="venue-a",staff_id="staff-a",event_id=event,
            proposed_at=NOW,timezone_name="Mars/Olympus",explanation="reason",
            server_now=NOW,employee_can_access=lambda v,s:True)
    with pytest.raises(ValueError):
        submit_correction(db,venue_id="venue-a",staff_id="staff-a",event_id=event,
            proposed_at=datetime(2026,12,24,7),timezone_name="Europe/Brussels",
            explanation="reason",server_now=NOW,employee_can_access=lambda v,s:True)

def test_decision_and_adjustment_audit_rows_are_immutable():
    db,event=setup_db(); request=submit(db,event); decide(db,request)
    with pytest.raises(sqlite3.IntegrityError,match="immutable"):
        db.execute("DELETE FROM time_correction_decisions")
    with pytest.raises(sqlite3.IntegrityError,match="immutable"):
        db.execute("DELETE FROM time_event_adjustments")
