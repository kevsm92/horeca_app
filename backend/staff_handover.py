"""Venue-scoped shift handover envelope for operational task continuity.

This pure domain slice carries task identifiers between two scheduled staff
members. It stores no free-text personnel notes and does not infer attendance,
performance, or completion of any physical check. Persistence and HTTP exposure
remain the responsibility of an authenticated, venue-scoped caller.
"""
from dataclasses import dataclass, replace
from datetime import datetime


@dataclass(frozen=True)
class Handover:
    id: str
    venue_id: str
    station_id: str
    outgoing_staff_id: str
    incoming_staff_id: str
    outgoing_shift_id: str
    incoming_shift_id: str
    pending_task_ids: tuple[str, ...]
    created_at: datetime
    status: str = "pending"
    acknowledged_at: datetime | None = None


def _required(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} required")


def _aware(value, field):
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")


def create_handover(*, principal, handover_id, station_id, outgoing_staff_id,
                    incoming_staff_id, outgoing_shift_id, incoming_shift_id,
                    pending_task_ids, created_at):
    """Prepare a handover; only an authenticated manager/owner may create it."""
    if (not getattr(principal, "authenticated", False)
            or getattr(principal, "status", None) != "ACTIVE"
            or getattr(principal, "role", None) not in ("manager", "owner")):
        raise PermissionError("manager authentication required")
    venue_id = getattr(principal, "venue_id", None)
    _required(venue_id, "trusted venue")
    for value, field in ((handover_id, "handover_id"), (station_id, "station_id"),
                         (outgoing_staff_id, "outgoing_staff_id"),
                         (incoming_staff_id, "incoming_staff_id"),
                         (outgoing_shift_id, "outgoing_shift_id"),
                         (incoming_shift_id, "incoming_shift_id")):
        _required(value, field)
    if outgoing_staff_id == incoming_staff_id:
        raise ValueError("handover participants must be different")
    if not isinstance(pending_task_ids, (list, tuple)):
        raise ValueError("pending_task_ids must be a list or tuple")
    tasks = tuple(pending_task_ids)
    if any(not isinstance(task_id, str) or not task_id.strip() for task_id in tasks):
        raise ValueError("task IDs must be non-empty strings")
    if len(set(tasks)) != len(tasks):
        raise ValueError("duplicate pending task ID")
    _aware(created_at, "created_at")
    return Handover(handover_id, venue_id, station_id, outgoing_staff_id,
                    incoming_staff_id, outgoing_shift_id, incoming_shift_id,
                    tasks, created_at)


def acknowledge_handover(*, principal, handover, acknowledged_at):
    """Acknowledge only as the named incoming staff member in the same venue."""
    if (not getattr(principal, "authenticated", False)
            or getattr(principal, "status", None) != "ACTIVE"):
        raise PermissionError("active authentication required")
    if not isinstance(handover, Handover):
        raise ValueError("handover required")
    if getattr(principal, "venue_id", None) != handover.venue_id:
        raise PermissionError("venue scope mismatch")
    if getattr(principal, "staff_id", None) != handover.incoming_staff_id:
        raise PermissionError("incoming staff member required")
    if handover.status != "pending" or handover.acknowledged_at is not None:
        raise ValueError("handover is not pending")
    _aware(acknowledged_at, "acknowledged_at")
    if acknowledged_at < handover.created_at:
        raise ValueError("acknowledgement cannot precede handover")
    return replace(handover, status="acknowledged", acknowledged_at=acknowledged_at)
