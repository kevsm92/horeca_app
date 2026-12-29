from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.staff_access import CapabilityGrant, StaffPrincipal, has_capability

NOW = datetime(2026, 12, 29, 4, 0, tzinfo=timezone.utc)
PRINCIPAL = StaffPrincipal("staff-1", "venue-a", "ACTIVE")
GRANT = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW - timedelta(hours=1))


def allowed(**overrides):
    values = {
        "principal": PRINCIPAL,
        "grant": GRANT,
        "server_venue_id": "venue-a",
        "capability": "roster.read",
        "at": NOW,
    }
    values.update(overrides)
    return has_capability(**values)


def test_exact_active_venue_capability_is_allowed():
    assert allowed() is True


@pytest.mark.parametrize("status", ["SUSPENDED", "OFFBOARDED"])
def test_inactive_identity_is_denied(status):
    assert allowed(principal=StaffPrincipal("staff-1", "venue-a", status)) is False


def test_foreign_venue_cannot_expand_scope():
    assert allowed(server_venue_id="venue-b") is False
    foreign_grant = CapabilityGrant("staff-1", "venue-b", "roster.read", NOW - timedelta(hours=1))
    assert allowed(grant=foreign_grant) is False


def test_grant_must_match_actor_and_exact_capability():
    other_actor = CapabilityGrant("staff-2", "venue-a", "roster.read", NOW - timedelta(hours=1))
    assert allowed(grant=other_actor) is False
    assert allowed(capability="roster.write") is False


def test_grant_effective_window_is_half_open():
    starts_now = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW)
    expires_now = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW - timedelta(hours=1), NOW)
    future = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW + timedelta(seconds=1))
    assert allowed(grant=starts_now) is True
    assert allowed(grant=expires_now) is False
    assert allowed(grant=future) is False


def test_revocation_is_effective_at_and_after_revocation_time():
    revoked_now = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW - timedelta(hours=1), revoked_at=NOW)
    revoked_later = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW - timedelta(hours=1), revoked_at=NOW + timedelta(seconds=1))
    assert allowed(grant=revoked_now) is False
    assert allowed(grant=revoked_later) is True


def test_invalid_or_naive_grant_time_fails_closed():
    naive = CapabilityGrant("staff-1", "venue-a", "roster.read", datetime(2026, 12, 1))
    assert allowed(grant=naive) is False
    with pytest.raises(ValueError, match="at must be timezone-aware"):
        allowed(at=datetime(2026, 12, 29, 4))


def test_invalid_expiry_interval_is_denied():
    invalid = CapabilityGrant("staff-1", "venue-a", "roster.read", NOW, NOW)
    assert allowed(grant=invalid) is False


@pytest.mark.parametrize("grant", [None, object()])
def test_missing_or_unrecognized_grant_is_denied(grant):
    assert allowed(grant=grant) is False
