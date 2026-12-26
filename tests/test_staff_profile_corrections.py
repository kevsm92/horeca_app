from datetime import datetime, timezone

import pytest

from horeca_ops.staff_profile_corrections import (
    CorrectionStatus, decide_correction, submit_correction, withdraw_correction,
)

NOW = datetime(2026, 12, 16, 12, tzinfo=timezone.utc)


def request(**overrides):
    values = dict(request_id="req-1", venue_id="venue-a", staff_id="staff-a",
                  field_name="display_name", proposed_value="Morgan",
                  explanation="Preferred display name", expected_profile_revision=3,
                  created_at=NOW)
    values.update(overrides)
    return submit_correction(**values)


@pytest.mark.parametrize("field", ["role", "pay_rate", "email", "venue_id", "credentials", "health_status", "legal_name"])
def test_sensitive_and_unapproved_fields_are_not_correctable(field):
    with pytest.raises(ValueError, match="not eligible"):
        request(field_name=field)


def test_submission_requires_revision_and_aware_timestamp():
    with pytest.raises(ValueError, match="positive"):
        request(expected_profile_revision=True)
    with pytest.raises(ValueError, match="timezone-aware"):
        request(created_at=datetime(2026, 12, 16))


def test_approval_requires_independent_same_venue_reviewer_and_current_revision():
    pending = request()
    with pytest.raises(PermissionError):
        decide_correction(pending, actor_id="manager", venue_id="venue-a",
                          decision=CorrectionStatus.APPROVED, decision_category=None,
                          decided_at=NOW, current_profile_revision=3,
                          actor_has_review_capability=False, is_self_review=False)
    with pytest.raises(PermissionError):
        decide_correction(pending, actor_id="staff-a", venue_id="venue-a",
                          decision=CorrectionStatus.APPROVED, decision_category=None,
                          decided_at=NOW, current_profile_revision=3,
                          actor_has_review_capability=True, is_self_review=True)
    with pytest.raises(PermissionError):
        decide_correction(pending, actor_id="manager", venue_id="venue-b",
                          decision=CorrectionStatus.APPROVED, decision_category=None,
                          decided_at=NOW, current_profile_revision=3,
                          actor_has_review_capability=True, is_self_review=False)
    with pytest.raises(ValueError, match="revision conflict"):
        decide_correction(pending, actor_id="manager", venue_id="venue-a",
                          decision=CorrectionStatus.APPROVED, decision_category=None,
                          decided_at=NOW, current_profile_revision=4,
                          actor_has_review_capability=True, is_self_review=False)


def test_approval_is_immutable_and_advances_only_request_state():
    pending = request()
    approved = decide_correction(pending, actor_id="manager-a", venue_id="venue-a",
                                 decision=CorrectionStatus.APPROVED, decision_category=None,
                                 decided_at=NOW, current_profile_revision=3,
                                 actor_has_review_capability=True, is_self_review=False)
    assert pending.status is CorrectionStatus.SUBMITTED
    assert approved.status is CorrectionStatus.APPROVED
    assert approved.decision_actor_id == "manager-a"
    assert approved.decision_category is None


def test_rejection_requires_neutral_category_and_does_not_apply_value():
    pending = request()
    with pytest.raises(ValueError, match="neutral"):
        decide_correction(pending, actor_id="manager-a", venue_id="venue-a",
                          decision=CorrectionStatus.REJECTED, decision_category="bad_employee",
                          decided_at=NOW, current_profile_revision=3,
                          actor_has_review_capability=True, is_self_review=False)
    rejected = decide_correction(pending, actor_id="manager-a", venue_id="venue-a",
                                  decision=CorrectionStatus.REJECTED, decision_category="DUPLICATE",
                                  decided_at=NOW, current_profile_revision=3,
                                  actor_has_review_capability=True, is_self_review=False)
    assert rejected.status is CorrectionStatus.REJECTED
    assert rejected.decision_category == "DUPLICATE"


def test_withdrawal_is_owner_only_and_terminal():
    pending = request()
    with pytest.raises(PermissionError):
        withdraw_correction(pending, actor_staff_id="other", actor_venue_id="venue-a")
    withdrawn = withdraw_correction(pending, actor_staff_id="staff-a", actor_venue_id="venue-a")
    assert withdrawn.status is CorrectionStatus.WITHDRAWN
    with pytest.raises(ValueError, match="only submitted"):
        withdraw_correction(withdrawn, actor_staff_id="staff-a", actor_venue_id="venue-a")
