"""Explicit, manager-reviewed shift-swap request lifecycle.

This pure domain contract records consent and review only. It never changes
roster assignments, sends messages, or approves a swap automatically.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

SwapStatus = Literal["REQUESTED", "PEER_ACCEPTED", "APPROVED", "REJECTED", "CANCELLED"]


@dataclass(frozen=True)
class ShiftSwapRequest:
    request_id: str
    venue_id: str
    shift_id: str
    requester_staff_id: str
    recipient_staff_id: str
    status: SwapStatus
    created_at: datetime
    updated_at: datetime


def _aware(value: datetime, field: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def validate_swap_request(request: ShiftSwapRequest) -> None:
    for field in ("request_id", "venue_id", "shift_id", "requester_staff_id", "recipient_staff_id"):
        value = getattr(request, field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")
    if request.requester_staff_id == request.recipient_staff_id:
        raise ValueError("requester and recipient must be different staff members")
    if request.status not in {"REQUESTED", "PEER_ACCEPTED", "APPROVED", "REJECTED", "CANCELLED"}:
        raise ValueError("invalid shift-swap status")
    _aware(request.created_at, "created_at")
    _aware(request.updated_at, "updated_at")
    if request.updated_at.astimezone(timezone.utc) < request.created_at.astimezone(timezone.utc):
        raise ValueError("updated_at must not precede created_at")


def validate_shift_swap_venue_scope(
    request: ShiftSwapRequest,
    *,
    shift_venue_id: str,
    venue_staff_ids: set[str] | frozenset[str],
) -> None:
    """Fail closed unless the shift and both participants belong to request.venue_id.

    Callers must load shift_venue_id and venue_staff_ids from trusted,
    venue-scoped persistence in the same transaction as the swap transition.
    Request fields or client-provided membership lists are not authoritative.
    """
    validate_swap_request(request)
    if not isinstance(shift_venue_id, str) or not shift_venue_id.strip():
        raise ValueError("shift_venue_id must be a non-empty string")
    if shift_venue_id != request.venue_id:
        raise PermissionError("shift does not belong to request venue")
    if not isinstance(venue_staff_ids, (set, frozenset)):
        raise TypeError("venue_staff_ids must be a trusted set of staff IDs")
    if request.requester_staff_id not in venue_staff_ids or request.recipient_staff_id not in venue_staff_ids:
        raise PermissionError("both shift-swap participants must belong to request venue")


def transition_shift_swap(
    request: ShiftSwapRequest,
    *,
    actor_staff_id: str,
    actor_role: str,
    action: Literal["ACCEPT", "APPROVE", "REJECT", "CANCEL"],
    occurred_at: datetime,
) -> ShiftSwapRequest:
    """Apply one consent/review transition; manager approval remains explicit."""
    validate_swap_request(request)
    _aware(occurred_at, "occurred_at")
    if occurred_at.astimezone(timezone.utc) < request.updated_at.astimezone(timezone.utc):
        raise ValueError("occurred_at must not precede updated_at")
    if not isinstance(actor_staff_id, str) or not actor_staff_id.strip():
        raise ValueError("actor_staff_id must be non-empty")

    if action == "ACCEPT":
        if actor_staff_id != request.recipient_staff_id or request.status != "REQUESTED":
            raise ValueError("only the invited recipient may accept a pending request")
        next_status: SwapStatus = "PEER_ACCEPTED"
    elif action in {"APPROVE", "REJECT"}:
        if actor_role != "manager":
            raise PermissionError("manager role required for final review")
        if request.status != "PEER_ACCEPTED":
            raise ValueError("manager review requires recipient acceptance")
        next_status = "APPROVED" if action == "APPROVE" else "REJECTED"
    elif action == "CANCEL":
        if actor_staff_id != request.requester_staff_id or request.status not in {"REQUESTED", "PEER_ACCEPTED"}:
            raise ValueError("only the requester may cancel an unresolved request")
        next_status = "CANCELLED"
    else:
        raise ValueError("unsupported shift-swap action")

    return ShiftSwapRequest(
        request_id=request.request_id,
        venue_id=request.venue_id,
        shift_id=request.shift_id,
        requester_staff_id=request.requester_staff_id,
        recipient_staff_id=request.recipient_staff_id,
        status=next_status,
        created_at=request.created_at,
        updated_at=occurred_at,
    )
