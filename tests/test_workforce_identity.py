from datetime import datetime, timezone, timedelta
import pytest
from horeca_ops.workforce_identity import StaffIdentity

NOW = datetime(2026, 12, 16, 21, tzinfo=timezone.utc)


def identity(**kw):
    values = dict(venue_id="venue-demo", staff_id="worker-001", role="staff", status="active", created_at=NOW)
    values.update(kw)
    return StaffIdentity(**values)


def test_venue_scope_fails_closed():
    with pytest.raises(PermissionError):
        identity().assert_same_venue("other-venue")
    identity().assert_same_venue("venue-demo")


def test_offboarding_is_explicit_and_preserves_identity():
    ended = identity().offboard(at=NOW + timedelta(hours=8))
    assert ended.status == "offboarded"
    assert ended.ended_at == NOW + timedelta(hours=8)
    assert ended.staff_id == "worker-001" and ended.venue_id == "venue-demo"


def test_cannot_offboard_twice():
    ended = identity().offboard(at=NOW + timedelta(hours=8))
    with pytest.raises(ValueError, match="already offboarded"):
        ended.offboard(at=NOW + timedelta(hours=9))


def test_role_allowlist():
    with pytest.raises(ValueError, match="unsupported staff role"):
        identity(role="owner")


def test_lifecycle_requires_timezone_and_consistent_end_time():
    with pytest.raises(ValueError, match="timezone-aware"):
        identity(created_at=datetime(2026, 12, 16))
    with pytest.raises(ValueError, match="requires ended_at"):
        identity(status="offboarded")
    with pytest.raises(ValueError, match="cannot precede"):
        identity(ended_at=NOW - timedelta(seconds=1))


def test_active_identity_has_no_end_time():
    with pytest.raises(ValueError, match="forbids it"):
        identity(ended_at=NOW + timedelta(hours=1))
