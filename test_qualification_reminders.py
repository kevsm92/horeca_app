from datetime import datetime, timedelta, timezone
import pytest

from qualification_reminders import QualificationSnapshot, project_qualification_reminders

NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)


def record(record_id="q1", *, status="verified", expiry=NOW + timedelta(days=10),
           revision="p1", offsets=(30, 14, 7), source_revision=1):
    return QualificationSnapshot(
        "membership-a", record_id, "FOOD-HYGIENE", "Food hygiene training",
        status, expiry, source_revision, revision, offsets,
    )


def project(rows):
    return project_qualification_reminders(rows, as_of=NOW, venue_timezone="Europe/Brussels")


def test_upcoming_uses_configured_window_and_local_display():
    row = project([record()])[0]
    assert (row.status, row.reminder_window_days) == ("UPCOMING", 14)
    assert row.expires_at_local.endswith("+01:00")


def test_expired_is_distinct_from_upcoming():
    row = project([record(expiry=NOW - timedelta(seconds=1))])[0]
    assert row.status == "EXPIRED"
    assert row.reminder_window_days is None


def test_unverified_unknown_policy_and_no_expiry_are_distinct():
    rows = project([
        record("unverified", status="unverified"),
        record("unknown", revision=None),
        record("none", expiry=None),
    ])
    assert {row.qualification_record_id: row.status for row in rows} == {
        "unverified": "UNVERIFIED", "unknown": "POLICY_UNKNOWN", "none": "NO_EXPIRY"
    }


def test_revoked_and_superseded_records_are_omitted():
    assert project([record("r", status="revoked"), record("s", status="superseded")]) == ()


def test_outside_window_is_not_queued():
    assert project([record(expiry=NOW + timedelta(days=31))]) == ()


def test_duplicate_snapshot_uses_highest_source_revision():
    rows = project([record(source_revision=1), record(source_revision=2)])
    assert len(rows) == 1
    assert rows[0].source_revision == 2


def test_duplicate_identical_snapshots_are_idempotent():
    assert len(project([record(), record()])) == 1


@pytest.mark.parametrize("as_of", ["2026-12-23T12:00:00", None])
def test_as_of_must_be_aware(as_of):
    with pytest.raises(ValueError, match="timezone-aware"):
        project_qualification_reminders([record()], as_of=as_of, venue_timezone="Europe/Brussels")


def test_invalid_timezone_and_policy_offsets_fail_closed():
    with pytest.raises(ValueError, match="IANA timezone"):
        project_qualification_reminders([record()], as_of=NOW, venue_timezone="Not/AZone")
    with pytest.raises(ValueError, match="reminder_days"):
        project([record(offsets=(7, 14))])
