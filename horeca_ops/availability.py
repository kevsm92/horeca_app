"""Pure, fail-closed manager review policy for staff availability requests.

This domain slice does not persist requests or expose an HTTP endpoint. Callers
must supply authenticated, server-resolved reviewer context and persist the
returned review as an append-only event in a later storage/API layer.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class AvailabilityStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    DECLINED = "DECLINED"


@dataclass(frozen=True)
class AvailabilityRequest:
    request_id: str
    venue_id: str
    staff_id: str
    starts_at: datetime
    ends_at: datetime
    created_at: datetime
    status: AvailabilityStatus = AvailabilityStatus.PENDING


@dataclass(frozen=True)
class AvailabilityReview:
    request_id: str
    venue_id: str
    reviewer_id: str
    decision: AvailabilityStatus
    reviewed_at: datetime
    reason: str | None = None


def _aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def validate_availability_request(
    request: AvailabilityRequest, *, server_venue_id: str
) -> None:
    if not isinstance(request, AvailabilityRequest):
        raise ValueError("request must be an AvailabilityRequest")
    for value, field in (
        (request.request_id, "request_id"),
        (request.venue_id, "venue_id"),
        (request.staff_id, "staff_id"),
        (server_venue_id, "server_venue_id"),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    if request.venue_id != server_venue_id:
        raise PermissionError("availability request belongs to another venue")
    _aware(request.starts_at, "starts_at")
    _aware(request.ends_at, "ends_at")
    _aware(request.created_at, "created_at")
    if request.ends_at <= request.starts_at:
        raise ValueError("availability window end must follow start")
    if request.status is not AvailabilityStatus.PENDING:
        raise ValueError("only pending availability requests can be reviewed")


def review_availability_request(
    request: AvailabilityRequest,
    *,
    server_venue_id: str,
    reviewer_id: str,
    reviewer_venue_id: str,
    reviewer_active: bool,
    has_review_capability: bool,
    decision: AvailabilityStatus,
    reviewed_at: datetime,
    reason: str | None = None,
) -> AvailabilityReview:
    """Validate a single manager decision; never mutate the submitted request."""
    validate_availability_request(request, server_venue_id=server_venue_id)
    if not reviewer_active:
        raise PermissionError("inactive reviewer")
    if reviewer_venue_id != server_venue_id:
        raise PermissionError("reviewer belongs to another venue")
    if not has_review_capability:
        raise PermissionError("availability review capability required")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        raise ValueError("reviewer_id must be a non-empty string")
    if decision not in (AvailabilityStatus.APPROVED, AvailabilityStatus.DECLINED):
        raise ValueError("decision must be APPROVED or DECLINED")
    _aware(reviewed_at, "reviewed_at")
    if reviewed_at < request.created_at:
        raise ValueError("review cannot precede request creation")
    if reason is not None and not isinstance(reason, str):
        raise ValueError("reason must be text or None")
    return AvailabilityReview(
        request_id=request.request_id,
        venue_id=server_venue_id,
        reviewer_id=reviewer_id,
        decision=decision,
        reviewed_at=reviewed_at,
        reason=reason,
    )
