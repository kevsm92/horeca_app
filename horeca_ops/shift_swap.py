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
