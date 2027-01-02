"""Focused idempotency, state-machine and venue-boundary tests."""
import sqlite3
from datetime import datetime, timedelta, timezone
import pytest
from backend.kiosk_attendance_events import (
    AttendanceConflict, KioskPrincipal, init_schema,
    read_attendance_state, record_kiosk_event,
)
from backend.kiosk_device_registry import (
    authenticate_kiosk, enroll_kiosk, init_kiosk_device_schema,
    revoke_kiosk, rotate_kiosk_credential,
)

NOW = datetime(2026, 12, 24, 6, 0, tzinfo=timezone.utc)
KIOSK = KioskPrincipal("venue-a", "kiosk-a", True)
ACTIVE = lambda venue, staff: venue == "venue-a" and staff == "fictional-staff-a"

@pytest.fixture
def db():
    conn=sqlite3.connect(":memory:")
    init_schema(conn)
    yield conn
    conn.close()

def record(db, kind, key, **kwargs):
    return record_kiosk_event(db,kiosk=KIOSK,staff_id="fictional-staff-a",
        event_type=kind,idempotency_key=key,server_now=NOW,
        staff_active=ACTIVE,**kwargs)

def test_clock_in_exact_replay_returns_original_without_duplicate(db):
    first=record(db,"clock_in","key-1")
    replay=record(db,"clock_in","key-1")
    assert replay == first
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 1
    assert read_attendance_state(db,kiosk=KIOSK,staff_id="fictional-staff-a",
        staff_active=ACTIVE)=={"work_open":True,"break_open":False,"revision":1}

def test_reused_key_with_changed_payload_conflicts(db):
    record(db,"clock_in","key-1")
    with pytest.raises(AttendanceConflict,match="different payload"):
        record(db,"clock_out","key-1")
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 1

def test_full_clock_and_break_state_machine(db):
    record(db,"clock_in","in-1")
    record(db,"break_start","break-1")
    with pytest.raises(AttendanceConflict):
        record(db,"clock_out","out-too-early")
    record(db,"break_end","break-2")
    record(db,"clock_out","out-1")
    state=read_attendance_state(db,kiosk=KIOSK,staff_id="fictional-staff-a",
        staff_active=ACTIVE)
    assert state == {"work_open":False,"break_open":False,"revision":4}

def test_invalid_transitions_do_not_persist(db):
    with pytest.raises(AttendanceConflict):
        record(db,"clock_out","orphan-out")
    with pytest.raises(AttendanceConflict):
        record(db,"break_end","orphan-break")
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 0

def test_disabled_or_wrong_venue_kiosk_and_inactive_staff_denied(db):
    for kiosk in (KioskPrincipal("venue-a","kiosk-a",True,False),
                  KioskPrincipal("venue-b","kiosk-b",True)):
        with pytest.raises(PermissionError):
            record_kiosk_event(db,kiosk=kiosk,staff_id="fictional-staff-a",
                event_type="clock_in",idempotency_key="k",server_now=NOW,
                staff_active=ACTIVE)
    with pytest.raises(PermissionError):
        record_kiosk_event(db,kiosk=KIOSK,staff_id="fictional-staff-b",
            event_type="clock_in",idempotency_key="k",server_now=NOW,
            staff_active=ACTIVE)

def test_device_timestamp_is_diagnostic_and_server_time_is_authoritative(db):
    observed=NOW-timedelta(days=2)
    row=record(db,"clock_in","key-1",device_observed_at=observed)
    assert row[5] == NOW.isoformat()
    assert row[6] == observed.isoformat()

def test_naive_server_or_device_timestamp_rejected(db):
    with pytest.raises(ValueError,match="timezone-aware"):
        record_kiosk_event(db,kiosk=KIOSK,staff_id="fictional-staff-a",
            event_type="clock_in",idempotency_key="key-1",
            server_now=datetime(2026,12,24,6),staff_active=ACTIVE)
    with pytest.raises(ValueError,match="timezone-aware"):
        record(db,"clock_in","key-1",device_observed_at=datetime(2026,12,24,6))

def test_attendance_events_are_immutable(db):
    record(db,"clock_in","key-1")
    with pytest.raises(sqlite3.IntegrityError,match="immutable"):
        db.execute("DELETE FROM kiosk_attendance_events")

def test_event_identity_is_scoped_by_venue_even_when_device_and_key_repeat(db):
    first = record(db, "clock_in", "shared-key")
    other_venue = KioskPrincipal("venue-b", "kiosk-a", True)
    second = record_kiosk_event(
        db, kiosk=other_venue, staff_id="fictional-staff-a",
        event_type="clock_in", idempotency_key="shared-key",
        server_now=NOW, staff_active=lambda venue, staff: venue == "venue-b",
    )
    assert first[0] != second[0]
    assert first[1] == "venue-a"
    assert second[1] == "venue-b"
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 2


def test_schedule_is_not_used_to_create_presence(db):
    state=read_attendance_state(db,kiosk=KIOSK,staff_id="fictional-staff-a",
        staff_active=ACTIVE)
    assert state["work_open"] is False
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 0


def test_registry_revalidation_blocks_revoked_or_rotated_device_inside_write(db):
    init_kiosk_device_schema(db)
    allow = lambda actor, venue: actor == "manager-a" and venue == "venue-a"
    enrolled = enroll_kiosk(db, manager_id="manager-a", venue_id="venue-a",
                            can_manage_kiosk=allow, now=NOW)
    def principal():
        authenticated = authenticate_kiosk(
            db, device_id=enrolled.device_id, credential=enrolled.credential)
        return KioskPrincipal(authenticated.venue_id, authenticated.device_id, True)
    def current_registry_check(conn, kiosk):
        row = conn.execute(
            "SELECT venue_id,credential_digest,enabled,generation "
            "FROM kiosk_devices WHERE device_id=?", (kiosk.device_id,)
        ).fetchone()
        if row is None or row[0] != kiosk.venue_id or not row[2]:
            return False
        import hashlib
        # The authenticated principal generation is bound to the registry
        # snapshot; callers cannot manufacture a current generation.
        return kiosk.generation == row[3]
    auth = authenticate_kiosk(db, device_id=enrolled.device_id,
                              credential=enrolled.credential)
    current = KioskPrincipal(auth.venue_id, auth.device_id, True, True, auth.generation)
    row = record_kiosk_event(
        db, kiosk=current, staff_id="fictional-staff-a", event_type="clock_in",
        idempotency_key="registry-valid", server_now=NOW, staff_active=ACTIVE,
        principal_revalidator=current_registry_check,
    )
    assert row[1:4] == ("venue-a", enrolled.device_id, "fictional-staff-a")
    revoke_kiosk(db, manager_id="manager-a", venue_id="venue-a",
                 device_id=enrolled.device_id, can_manage_kiosk=allow, now=NOW)
    with pytest.raises(PermissionError, match="active kiosk device"):
        record_kiosk_event(
            db, kiosk=current, staff_id="fictional-staff-a", event_type="clock_out",
            idempotency_key="registry-revoked", server_now=NOW, staff_active=ACTIVE,
            principal_revalidator=current_registry_check,
        )
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 1

def test_registry_rotation_blocks_previously_authenticated_principal(db):
    init_kiosk_device_schema(db)
    allow = lambda actor, venue: actor == "manager-a" and venue == "venue-a"
    enrolled = enroll_kiosk(
        db, manager_id="manager-a", venue_id="venue-a",
        can_manage_kiosk=allow, now=NOW,
    )
    auth = authenticate_kiosk(
        db, device_id=enrolled.device_id, credential=enrolled.credential,
    )
    previously_authenticated = KioskPrincipal(
        auth.venue_id, auth.device_id, True, True, auth.generation,
    )

    def current_registry_check(conn, kiosk):
        row = conn.execute(
            "SELECT venue_id,enabled,generation FROM kiosk_devices WHERE device_id=?",
            (kiosk.device_id,),
        ).fetchone()
        return bool(
            row and row[0] == kiosk.venue_id and row[1]
            and row[2] == kiosk.generation
        )

    rotated = rotate_kiosk_credential(
        db, manager_id="manager-a", venue_id="venue-a",
        device_id=enrolled.device_id, can_manage_kiosk=allow, now=NOW,
    )
    assert rotated.generation == previously_authenticated.generation + 1
    with pytest.raises(PermissionError, match="active kiosk device"):
        record_kiosk_event(
            db, kiosk=previously_authenticated, staff_id="fictional-staff-a",
            event_type="clock_in", idempotency_key="stale-after-rotation",
            server_now=NOW, staff_active=ACTIVE,
            principal_revalidator=current_registry_check,
        )
    assert db.execute(
        "SELECT count(*) FROM kiosk_attendance_events"
    ).fetchone()[0] == 0


def test_staff_membership_is_checked_inside_write_transaction(db):
    calls = []
    def active_membership(venue, staff):
        calls.append((venue, staff, db.in_transaction))
        return venue == "venue-a" and staff == "fictional-staff-a"
    record_kiosk_event(
        db, kiosk=KIOSK, staff_id="fictional-staff-a",
        event_type="clock_in", idempotency_key="membership-atomic",
        server_now=NOW, staff_active=active_membership,
    )
    assert calls == [("venue-a", "fictional-staff-a", True)]


def test_inactive_membership_denies_even_an_exact_replay(db):
    record(db, "clock_in", "membership-replay")
    with pytest.raises(PermissionError, match="active staff membership"):
        record_kiosk_event(
            db, kiosk=KIOSK, staff_id="fictional-staff-a",
            event_type="clock_in", idempotency_key="membership-replay",
            server_now=NOW, staff_active=lambda venue, staff: False,
        )
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 1
