"""Tests for the authenticated kiosk attendance command boundary."""
import sqlite3
from datetime import datetime, timezone

import pytest

from backend.kiosk_attendance_command import record_authenticated_kiosk_event
from backend.kiosk_attendance_events import init_schema
from backend.kiosk_device_registry import (
    init_kiosk_device_schema, enroll_kiosk, rotate_kiosk_credential,
)

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)
ACTIVE = lambda venue, staff: venue == "venue-a" and staff == "fictional-staff-a"
ALLOW = lambda actor, venue: actor == "manager-a" and venue == "venue-a"


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    init_schema(conn)
    init_kiosk_device_schema(conn)
    yield conn
    conn.close()


def enrolled(db):
    return enroll_kiosk(
        db, manager_id="manager-a", venue_id="venue-a",
        can_manage_kiosk=ALLOW, now=NOW,
    )


def command(db, device, key="punch-1"):
    return record_authenticated_kiosk_event(
        db, device_id=device.device_id, credential=device.credential,
        staff_id="fictional-staff-a", event_type="clock_in",
        idempotency_key=key, server_now=NOW, staff_active=ACTIVE,
    )


def test_authenticated_command_derives_venue_and_is_idempotent(db):
    device = enrolled(db)
    first = command(db, device)
    replay = command(db, device)
    assert replay == first
    assert first[1:4] == ("venue-a", device.device_id, "fictional-staff-a")
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 1


def test_invalid_credential_is_denied_without_event(db):
    device = enrolled(db)
    with pytest.raises(PermissionError, match="invalid kiosk credentials"):
        record_authenticated_kiosk_event(
            db, device_id=device.device_id, credential="not-the-secret",
            staff_id="fictional-staff-a", event_type="clock_in",
            idempotency_key="bad", server_now=NOW, staff_active=ACTIVE,
        )
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 0


def test_rotation_invalidates_authenticated_command_using_old_credential(db):
    device = enrolled(db)
    rotate_kiosk_credential(
        db, manager_id="manager-a", venue_id="venue-a",
        device_id=device.device_id, can_manage_kiosk=ALLOW, now=NOW,
    )
    with pytest.raises(PermissionError, match="invalid kiosk credentials"):
        command(db, device, "stale")
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 0


def test_replay_does_not_bypass_device_authentication(db):
    device = enrolled(db)
    first = command(db, device)
    rotate_kiosk_credential(
        db, manager_id="manager-a", venue_id="venue-a",
        device_id=device.device_id, can_manage_kiosk=ALLOW, now=NOW,
    )
    with pytest.raises(PermissionError):
        command(db, device)
    assert db.execute("SELECT count(*) FROM kiosk_attendance_events").fetchone()[0] == 1
    assert first[1] == "venue-a"
