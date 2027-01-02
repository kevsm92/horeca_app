"""Pure employee profile-correction policy; persistence/auth belong to service layer.

Only low-risk display/station preference fields are eligible. Never accept arbitrary
patches or infer actor/venue from caller-supplied payloads.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


ALLOWED_FIELDS = frozenset({"display_name", "station_preference"})
REJECTION_CATEGORIES = frozenset({"NOT_APPROPRIATE", "INSUFFICIENT_CONTEXT", "DUPLICATE"})


class CorrectionStatus(str, Enum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


@dataclass(frozen=True)
class ProfileCorrection:
    request_id: str
    venue_id: str
    staff_id: str
    field_name: str
    proposed_value: str
    explanation: str
    expected_profile_revision: int
    created_at: datetime
    status: CorrectionStatus = CorrectionStatus.SUBMITTED
    decision_at: datetime | None = None
    decision_actor_id: str | None = None
    decision_category: str | None = None


def _required(value: object, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")


def submit_correction(*, request_id: str, venue_id: str, staff_id: str,
                      field_name: str, proposed_value: str, explanation: str,
                      expected_profile_revision: int, created_at: datetime) -> ProfileCorrection:
    for value, field in ((request_id, "request_id"), (venue_id, "venue_id"),
                         (staff_id, "staff_id"), (proposed_value, "proposed_value"),
                         (explanation, "explanation")):
        _required(value, field)
    if field_name not in ALLOWED_FIELDS:
        raise ValueError("field is not eligible for employee correction")
    if len(proposed_value.strip()) > 120 or len(explanation.strip()) > 500:
        raise ValueError("correction text exceeds allowed length")
    if not isinstance(expected_profile_revision, int) or isinstance(expected_profile_revision, bool) or expected_profile_revision < 1:
        raise ValueError("expected profile revision must be positive")
    if not isinstance(created_at, datetime) or created_at.tzinfo is None or created_at.utcoffset() is None:
        raise ValueError("created_at must be timezone-aware")
    return ProfileCorrection(request_id, venue_id, staff_id, field_name,
                              proposed_value.strip(), explanation.strip(),
                              expected_profile_revision, created_at)


def decide_correction(request: ProfileCorrection, *, actor_id: str, venue_id: str,
                      decision: CorrectionStatus, decision_category: str | None,
                      decided_at: datetime, current_profile_revision: int,
                      actor_has_review_capability: bool, is_self_review: bool) -> ProfileCorrection:
    _required(actor_id, "actor_id")
    _required(venue_id, "venue_id")
    if venue_id != request.venue_id:
        raise PermissionError("correction is not available in this venue")
    if not actor_has_review_capability or is_self_review:
        raise PermissionError("independent venue review capability required")
    if request.status is not CorrectionStatus.SUBMITTED:
        raise ValueError("only submitted corrections can be decided")
    if decision not in {CorrectionStatus.APPROVED, CorrectionStatus.REJECTED}:
        raise ValueError("decision must be approved or rejected")
    if decision is CorrectionStatus.REJECTED and decision_category not in REJECTION_CATEGORIES:
        raise ValueError("a neutral rejection category is required")
    if decision is CorrectionStatus.APPROVED and current_profile_revision != request.expected_profile_revision:
        raise ValueError("profile revision conflict")
    if not isinstance(decided_at, datetime) or decided_at.tzinfo is None or decided_at.utcoffset() is None:
        raise ValueError("decided_at must be timezone-aware")
    return ProfileCorrection(**{
        **request.__dict__, "status": decision, "decision_at": decided_at,
        "decision_actor_id": actor_id,
        "decision_category": decision_category if decision is CorrectionStatus.REJECTED else None,
    })


def withdraw_correction(request: ProfileCorrection, *, actor_staff_id: str,
                        actor_venue_id: str) -> ProfileCorrection:
    if actor_staff_id != request.staff_id or actor_venue_id != request.venue_id:
        raise PermissionError("only the requesting employee may withdraw")
    if request.status is not CorrectionStatus.SUBMITTED:
        raise ValueError("only submitted corrections can be withdrawn")
    return ProfileCorrection(**{**request.__dict__, "status": CorrectionStatus.WITHDRAWN})
