"""Explicit employee/manager transitions for one-off availability requests.

This module changes request state only. It never edits a roster, records leave,
changes attendance, or sends notifications. Callers must resolve authenticated
identity and venue membership from trusted server-side data in the same
transaction as persistence and audit-event creation.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from horeca_ops.dated_availability import (
    DatedAvailabilityException,
    ExceptionStatus,
)


def _aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def decide_availability_exception(
    request: DatedAvailabilityException,
    *,
    actor_id: str,
    server_venue_id: str,
    decision: ExceptionStatus,
    decision_code,
    decided_at: datetime,
    actor_has_manager_capability: bool,
    is_self_review: bool = False,
) -> DatedAvailabilityException:
    """Apply one independent manager decision to a pending request.

    The caller must enforce capability and venue scope using trusted principal
    data; the booleans here are policy inputs, not client-authoritative claims.
    """
    if not isinstance(request, DatedAvailabilityException):
        raise ValueError("availability request is required")
    if not isinstance(actor_id, str) or not actor_id.strip():
        raise ValueError("actor_id is required")
    if not isinstance(server_venue_id, str) or not server_venue_id.strip():
        raise ValueError("server_venue_id is required")
    if request.venue_id != server_venue_id:
        raise PermissionError("availability request is not available in this venue")
    if actor_has_manager_capability is not True or is_self_review is not False:
        raise PermissionError("independent manager review capability required")
    if request.status is not ExceptionStatus.PENDING:
        raise ValueError("only pending availability requests can be decided")
    if decision not in (ExceptionStatus.APPROVED, ExceptionStatus.REJECTED):
        raise ValueError("decision must be APPROVED or REJECTED")
    from horeca_ops.dated_availability import DecisionCode
    if not isinstance(decision_code, DecisionCode):
        raise ValueError("a constrained decision code is required")
    _aware(decided_at, "decided_at")
    if decided_at < request.created_at or decided_at < request.updated_at:
        raise ValueError("decision timestamp must not precede request timestamps")
    return replace(
        request,
        status=decision,
        updated_at=decided_at,
        decision_actor_id=actor_id,
        decision_at=decided_at,
        decision_note_code=decision_code,
    )


def withdraw_availability_exception(
    request: DatedAvailabilityException,
    *,
    actor_staff_id: str,
    actor_venue_id: str,
    withdrawn_at: datetime,
) -> DatedAvailabilityException:
    """Allow only the requesting employee to withdraw a still-pending request."""
    if not isinstance(request, DatedAvailabilityException):
        raise ValueError("availability request is required")
    if actor_staff_id != request.staff_id or actor_venue_id != request.venue_id:
        raise PermissionError("only the requesting employee in this venue may withdraw")
    if request.status is not ExceptionStatus.PENDING:
        raise ValueError("only pending availability requests can be withdrawn")
    _aware(withdrawn_at, "withdrawn_at")
    if withdrawn_at < request.created_at or withdrawn_at < request.updated_at:
        raise ValueError("withdrawal timestamp must not precede request timestamps")
    return replace(request, status=ExceptionStatus.WITHDRAWN, updated_at=withdrawn_at)
