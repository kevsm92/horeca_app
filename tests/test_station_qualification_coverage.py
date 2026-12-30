from datetime import datetime, timedelta, timezone

import pytest

from horeca_ops.station_coverage import ShiftCoverageRecord
from horeca_ops.station_qualification_coverage import aggregate_qualified_station_coverage
from qualification_station_eligibility import QualificationRecord, QualificationRequirement

NOW = datetime(2026, 12, 30, 9, tzinfo=timezone.utc)
REQ = (QualificationRequirement("FOOD-HYGIENE", "v2"),)
VALID = (QualificationRecord("FOOD-HYGIENE", "v2", "verified"),)


def shift(staff="s1", venue="v1", station="kitchen", present=True):
    return ShiftCoverageRecord(
        staff_id=staff, venue_id=venue, station_id=station,
        starts_at=NOW - timedelta(hours=1), ends_at=NOW + timedelta(hours=2),
        clocked_in_at=NOW - timedelta(minutes=10) if present else None,
        clocked_out_at=None, shift_id=f"shift-{staff}",
    )


def aggregate(records, evidence=None, policies=None):
    return aggregate_qualified_station_coverage(
        records=records,
        qualification_records_by_staff={"s1": VALID} if evidence is None else evidence,
        required_qualifications_by_station=policies if policies is not None else {"kitchen": REQ},
        server_venue_id="v1",
        at=NOW,
    )


def test_only_verified_exact_version_counts_as_eligible_and_present():
    rows = aggregate([shift()])
    row = rows[0]
    assert (row.scheduled_staff, row.actually_present_staff) == (1, 1)
    assert (row.eligible_scheduled_staff, row.eligible_present_staff) == (1, 1)
    assert row.ineligible_scheduled_staff == 0


def test_scheduled_shift_never_implies_presence():
    row = aggregate([shift(present=False)])[0]
    assert row.scheduled_staff == 1
    assert row.actually_present_staff == 0
    assert row.eligible_scheduled_staff == 1
    assert row.eligible_present_staff == 0


def test_missing_wrong_version_or_unverified_evidence_is_not_eligible():
    wrong = (QualificationRecord("FOOD-HYGIENE", "v1", "verified"),)
    unverified = (QualificationRecord("FOOD-HYGIENE", "v2", "unverified"),)
    assert aggregate([shift()], evidence={"s1": wrong})[0].ineligible_scheduled_staff == 1
    assert aggregate([shift()], evidence={"s1": unverified})[0].ineligible_scheduled_staff == 1
    assert aggregate([shift()], evidence={})[0].ineligible_scheduled_staff == 1


def test_explicit_no_requirements_differs_from_missing_policy():
    no_requirements = aggregate([shift()], policies={"kitchen": ()})[0]
    unknown = aggregate([shift()], policies={})[0]
    assert no_requirements.eligible_scheduled_staff == 1
    assert unknown.eligible_scheduled_staff == 0
    assert unknown.unknown_policy_scheduled_staff == 1


def test_foreign_venue_is_excluded_before_qualification_lookup():
    assert aggregate([shift(venue="v2")]) == ()


def test_expiry_before_shift_end_is_not_eligible():
    evidence = (QualificationRecord("FOOD-HYGIENE", "v2", "verified",
                                    valid_until=NOW + timedelta(hours=1)),)
    row = aggregate([shift()], evidence={"s1": evidence})[0]
    assert row.ineligible_scheduled_staff == 1
    assert row.eligible_scheduled_staff == 0


def test_conflicting_active_assignments_fail_closed():
    with pytest.raises(ValueError, match="conflicting active station assignments"):
        aggregate([shift(), shift(station="kitchen", present=False)])


def test_invalid_or_naive_aggregation_time_is_rejected():
    with pytest.raises(ValueError, match="timezone-aware"):
        aggregate_qualified_station_coverage(
            records=[], qualification_records_by_staff={},
            required_qualifications_by_station={}, server_venue_id="v1",
            at=datetime(2026, 12, 30),
        )


def test_clock_out_without_clock_in_is_rejected():
    invalid = ShiftCoverageRecord(
        staff_id="s1", venue_id="v1", station_id="kitchen",
        starts_at=NOW - timedelta(hours=1), ends_at=NOW + timedelta(hours=2),
        clocked_in_at=None, clocked_out_at=NOW, shift_id="shift-s1",
    )
    with pytest.raises(ValueError, match="clock-out requires a clock-in"):
        aggregate([invalid])
