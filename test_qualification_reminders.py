from datetime import datetime, timedelta, timezone
import pytest
from qualification_reminders import QualificationSnapshot, project_qualification_reminders

NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)

def record(record_id="q1", *, status="verified", expiry=NOW + timedelta(days=10),
           revision="p1", offsets=(30, 14, 7), source_revision=1):
    return QualificationSnapshot("membership-a", record_id, "FOOD-HYGIENE",
        "Food hygiene training", status, expiry, source_revision, revision, offsets)

def project(rows):
    return project_qualification_reminders(rows, as_of=NOW, venue_timezone="Europe/Brussels")

def test_upcoming_uses_configured_window_and_local_display():
    row = project([record()])[0]
    assert (row.status, row.reminder_window_days) == ("UPCOMING", 14)
    assert row.expires_at_local.endswith("+01:00")

def test_expired_is_distinct_from_upcoming():
    row = project([record(expiry=NOW - timedelta(seconds=1))])[0]
    assert row.status == "EXPIRED" and row.reminder_window_days is None

def test_unverified_unknown_policy_and_no_expiry_are_distinct():
    rows = project([record("u", status="unverified"), record("x", revision=None),
                    record("n", expiry=None)])
    assert {r.qualification_record_id: r.status for r in rows} == {
        "u": "UNVERIFIED", "x": "POLICY_UNKNOWN", "n": "NO_EXPIRY"}

def test_revoked_and_superseded_records_are_omitted():
    assert project([record("r", status="revoked"), record("s", status="superseded")]) == ()

def test_outside_window_is_not_queued():
    assert project([record(expiry=NOW + timedelta(days=31))]) == ()

def test_duplicate_snapshot_identity_with_same_revision_is_idempotent():
    assert len(project([record(), record()])) == 1

def test_conflicting_source_revisions_fail_closed():
    with pytest.raises(ValueError, match="conflicting source revisions"):
        project([record(source_revision=1), record(source_revision=2)])

@pytest.mark.parametrize("as_of", ["2026-12-23T12:00:00", None])
def test_as_of_must_be_aware(as_of):
    with pytest.raises(ValueError, match="timezone-aware"):
        project_qualification_reminders([record()], as_of=as_of, venue_timezone="Europe/Brussels")

def test_invalid_timezone_and_policy_offsets_fail_closed():
    with pytest.raises(ValueError, match="IANA timezone"):
        project_qualification_reminders([record()], as_of=NOW, venue_timezone="Not/AZone")
    with pytest.raises(ValueError, match="reminder_days"):
        project([record(offsets=(7, 14))])
