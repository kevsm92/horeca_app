"""Employee-requested attendance corrections; never mutates source events.

Authorization and durable append-only persistence belong to the calling service.
This pure domain helper preserves request provenance and forbids self-approval.
"""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BreakCorrectionRequest:
    request_id: str
    venue_id: str
    employee_id: str
    shift_id: str
    event_id: str
    requested_occurred_at: datetime
    reason: str
    submitted_at: datetime
    status: str = "PENDING"
    decided_at: datetime | None = None
    decided_by: str | None = None
    decision_note: str | None = None
    withdrawn_at: datetime | None = None


def submit_request(*, request_id: str, venue_id: str, employee_id: str,
                   shift_id: str, event_id: str, requested_occurred_at: datetime,
                   reason: str, submitted_at: datetime) -> BreakCorrectionRequest:
    """Create a pending proposal; it is not an attendance event or approval."""
    values = (request_id, venue_id, employee_id, shift_id, event_id, reason)
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError("all identifiers and reason are required")
    if len(reason.strip()) > 240:
        raise ValueError("reason exceeds 240 characters")
    for value in (requested_occurred_at, submitted_at):
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamps must be timezone-aware")
    if submitted_at < requested_occurred_at:
        raise ValueError("submission cannot precede requested event time")
    return BreakCorrectionRequest(request_id, venue_id, employee_id, shift_id,
                                  event_id, requested_occurred_at, reason.strip(),
                                  submitted_at)


def withdraw_request(request: BreakCorrectionRequest, *, employee_id: str,
                     withdrawn_at: datetime) -> BreakCorrectionRequest:
    """Withdraw only the caller's pending proposal; never alter attendance facts."""
    if request.status != "PENDING":
        raise ValueError("request is not pending")
    if not isinstance(employee_id, str) or employee_id != request.employee_id:
        raise ValueError("only the requesting employee may withdraw")
    if not isinstance(withdrawn_at, datetime) or withdrawn_at.tzinfo is None or withdrawn_at.utcoffset() is None:
        raise ValueError("withdrawal timestamp must be timezone-aware")
    if withdrawn_at < request.submitted_at:
        raise ValueError("withdrawal cannot precede submission")
    return BreakCorrectionRequest(
        **{**request.__dict__, "status": "WITHDRAWN", "withdrawn_at": withdrawn_at}
    )


def decide_request(request: BreakCorrectionRequest, *, approver_id: str,
                   decided_at: datetime, approve: bool,
                   note: str) -> BreakCorrectionRequest:
    """Return a decided copy; caller must persist it append-only and authorize approver."""
    if request.status != "PENDING":
        raise ValueError("request already decided")
    if (not isinstance(approver_id, str) or not approver_id.strip()
            or approver_id.strip() == request.employee_id):
        raise ValueError("a distinct manager approver is required")
    if not isinstance(approve, bool):
        raise ValueError("approve must be an explicit boolean")
    if not isinstance(decided_at, datetime) or decided_at.tzinfo is None or decided_at.utcoffset() is None:
        raise ValueError("decision timestamp must be timezone-aware")
    if decided_at < request.submitted_at:
        raise ValueError("decision cannot precede submission")
    if not isinstance(note, str) or not note.strip():
        raise ValueError("decision note required")
    if len(note.strip()) > 240:
        raise ValueError("decision note exceeds 240 characters")
    return BreakCorrectionRequest(
        **{**request.__dict__, "status": "APPROVED" if approve else "REJECTED",
           "decided_at": decided_at, "decided_by": approver_id.strip(),
           "decision_note": note.strip()}
    )
