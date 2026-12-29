from datetime import datetime, timedelta, timezone

import pytest

from qualification_station_eligibility import (
    QualificationRecord, QualificationRequirement, evaluate_station_eligibility,
)

START = datetime(2026, 12, 29, 15, tzinfo=timezone.utc)
END = START + timedelta(hours=5)
REQ = (QualificationRequirement("FOOD-HYGIENE", "v2"),)
VALID = (QualificationRecord("FOOD-HYGIENE", "v2", "verified"),)


def evaluate(requirements=REQ, records=VALID, start=START, end=END):
    return evaluate_station_eligibility(
        required_qualifications=requirements, records=records,
        shift_start=start, shift_end=end,
    )


def test_exact_verified_version_is_eligible():
    assert evaluate().reason == "ELIGIBLE"


def test_unknown_policy_fails_closed_but_explicit_no_requirements_is_eligible():
    assert evaluate(requirements=None).reason == "POLICY_UNAVAILABLE"
    assert evaluate(requirements=()).reason == "ELIGIBLE"


def test_missing_or_wrong_version_is_not_eligible():
    assert evaluate(records=()).reason == "MISSING_QUALIFICATION"
    wrong = (QualificationRecord("FOOD-HYGIENE", "v1", "verified"),)
    assert evaluate(records=wrong).reason == "MISSING_QUALIFICATION"


def test_unverified_evidence_is_distinct():
    row = (QualificationRecord("FOOD-HYGIENE", "v2", "unverified"),)
    assert evaluate(records=row).reason == "UNVERIFIED_EVIDENCE"


def test_expiry_during_shift_is_rejected_but_expiry_at_end_is_valid():
    during = (QualificationRecord("FOOD-HYGIENE", "v2", "verified", valid_until=END-timedelta(seconds=1)),)
    at_end = (QualificationRecord("FOOD-HYGIENE", "v2", "verified", valid_until=END),)
    assert evaluate(records=during).reason == "EXPIRED"
    assert evaluate(records=at_end).reason == "ELIGIBLE"


def test_not_yet_effective_qualification_is_missing():
    row = (QualificationRecord("FOOD-HYGIENE", "v2", "verified", valid_from=START+timedelta(seconds=1)),)
    assert evaluate(records=row).reason == "MISSING_QUALIFICATION"


@pytest.mark.parametrize("status,expected", [("suspended", "SUSPENDED"), ("revoked", "REVOKED")])
def test_effective_suspension_or_revocation_blocks_assignment(status, expected):
    row = (QualificationRecord("FOOD-HYGIENE", "v2", status,
                               status_effective_at=START+timedelta(hours=1)),)
    assert evaluate(records=row).reason == expected


def test_future_status_change_after_shift_does_not_rewrite_past_eligibility():
    row = (QualificationRecord("FOOD-HYGIENE", "v2", "suspended",
                               status_effective_at=END+timedelta(seconds=1)),)
    assert evaluate(records=row).reason == "ELIGIBLE"


def test_compares_instants_across_timezone_offsets_and_dst_fold():
    # The two local 02:30 occurrences in Brussels' autumn fold are distinct instants.
    first = datetime.fromisoformat("2026-10-25T02:30:00+02:00")
    second = datetime.fromisoformat("2026-10-25T02:30:00+01:00")
    row = (QualificationRecord("FOOD-HYGIENE", "v2", "verified", valid_until=second),)
    assert evaluate(records=row, start=first, end=second).reason == "ELIGIBLE"
    assert evaluate(records=row, start=first, end=second+timedelta(seconds=1)).reason == "EXPIRED"


def test_naive_or_invalid_intervals_fail_closed():
    with pytest.raises(ValueError, match="timezone-aware"):
        evaluate(start=datetime(2026, 12, 29, 15), end=END)
    with pytest.raises(ValueError, match="positive"):
        evaluate(start=END, end=START)


def test_duplicate_requirements_or_records_are_rejected():
    with pytest.raises(ValueError, match="duplicate qualification requirement"):
        evaluate(requirements=REQ + REQ)
    with pytest.raises(ValueError, match="duplicate qualification record"):
        evaluate(records=VALID + VALID)
