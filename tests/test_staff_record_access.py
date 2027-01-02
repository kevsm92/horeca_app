from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.staff_access import CapabilityGrant, StaffPrincipal, can_read_staff_record

NOW = datetime(2027, 1, 2, 10, tzinfo=timezone.utc)
SELF = StaffPrincipal("staff-1", "venue-a", "ACTIVE")


def access(target="staff-1", principal=SELF, grant=None, venue="venue-a"):
    return can_read_staff_record(
        principal=principal,
        target_staff_id=target,
        grant=grant,
        server_venue_id=venue,
        at=NOW,
    )


def test_active_employee_can_read_own_ordinary_record_without_manager_grant():
    assert access() is True


def test_employee_cannot_read_colleagues_without_exact_manager_grant():
    assert access(target="staff-2") is False
    grant = CapabilityGrant("staff-1", "venue-a", "staff.records.read:any", NOW - timedelta(minutes=1))
    assert access(target="staff-2", grant=grant) is True


def test_other_record_grant_is_exact_actor_venue_and_capability_scoped():
    wrong_actor = CapabilityGrant("staff-2", "venue-a", "staff.records.read:any", NOW - timedelta(minutes=1))
    wrong_venue = CapabilityGrant("staff-1", "venue-b", "staff.records.read:any", NOW - timedelta(minutes=1))
    wrong_cap = CapabilityGrant("staff-1", "venue-a", "staff.records.read", NOW - timedelta(minutes=1))
    assert access(target="staff-2", grant=wrong_actor) is False
    assert access(target="staff-2", grant=wrong_venue) is False
    assert access(target="staff-2", grant=wrong_cap) is False


def test_inactive_staff_and_server_venue_mismatch_are_denied_even_for_self():
    assert access(principal=StaffPrincipal("staff-1", "venue-a", "OFFBOARDED")) is False
    assert access(venue="venue-b") is False


def test_expired_or_revoked_manager_grant_cannot_read_other_staff_record():
    expired = CapabilityGrant("staff-1", "venue-a", "staff.records.read:any", NOW - timedelta(hours=2), NOW)
    revoked = CapabilityGrant("staff-1", "venue-a", "staff.records.read:any", NOW - timedelta(hours=2), revoked_at=NOW)
    assert access(target="staff-2", grant=expired) is False
    assert access(target="staff-2", grant=revoked) is False


def test_empty_target_and_naive_time_fail_closed():
    assert access(target=" ") is False
    with pytest.raises(ValueError, match="at must be timezone-aware"):
        can_read_staff_record(
            principal=SELF,
            target_staff_id="staff-1",
            grant=None,
            server_venue_id="venue-a",
            at=datetime(2027, 1, 2, 10),
        )
