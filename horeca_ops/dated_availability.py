"""Pure domain contract for one-off, venue-local staff availability exceptions.

This is not a leave/absence record, shift, attendance event, or roster mutation.
Authentication, employee ownership, manager decisions, persistence and audit
history remain responsibilities of separate trusted application services.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from enum import Enum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class AvailabilityKind(str, Enum):
    UNAVAILABLE = "UNAVAILABLE"
    AVAILABLE = "AVAILABLE"


class ExceptionStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class DecisionCode(str, Enum):
    COVERAGE_CONFLICT = "COVERAGE_CONFLICT"
    OPERATIONAL_NEED = "OPERATIONAL_NEED"
    POLICY_REVIEW = "POLICY_REVIEW"


@dataclass(frozen=True)
class DatedAvailabilityException:
    """Immutable one-off availability request using venue-local calendar dates.

    Partial-day windows use naive local wall-clock values. DST ambiguity and
    nonexistent local times must be resolved by a later boundary that converts
    these values to instants; this model never guesses a UTC offset.
    """

    request_id: str
    venue_id: str
    staff_id: str
    start_date: date
    end_date: date
    availability_kind: AvailabilityKind
    venue_timezone: str
    created_at: datetime
    updated_at: datetime
    status: ExceptionStatus = ExceptionStatus.PENDING
    local_start: time | None = None
    local_end: time | None = None
    decision_actor_id: str | None = None
    decision_at: datetime | None = None
    decision_note_code: DecisionCode | None = None
    supersedes_id: str | None = None

    def __post_init__(self) -> None:
        for field_name in ("request_id", "venue_id", "staff_id"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty identifier")
        if self.supersedes_id is not None and (
            not isinstance(self.supersedes_id, str) or not self.supersedes_id.strip()
        ):
            raise ValueError("supersedes_id must be a non-empty identifier when supplied")

        if type(self.start_date) is not date or type(self.end_date) is not date:
            raise ValueError("start_date and end_date must be calendar dates")
        if self.end_date < self.start_date:
            raise ValueError("end_date must not precede start_date")

        if not isinstance(self.availability_kind, AvailabilityKind):
            raise ValueError("availability_kind must be UNAVAILABLE or AVAILABLE")
        if not isinstance(self.status, ExceptionStatus):
            raise ValueError("invalid exception status")

        if not isinstance(self.venue_timezone, str) or not self.venue_timezone.strip():
            raise ValueError("venue IANA timezone required")
        try:
            ZoneInfo(self.venue_timezone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("unknown venue IANA timezone") from None

        if (self.local_start is None) != (self.local_end is None):
            raise ValueError("local_start and local_end must be supplied together")
        if self.local_start is not None:
            if not isinstance(self.local_start, time) or not isinstance(self.local_end, time):
                raise ValueError("local interval values must be time objects")
            if self.local_start.tzinfo is not None or self.local_end.tzinfo is not None:
                raise ValueError("local interval values must not contain timezone offsets")
            if self.local_start >= self.local_end:
                raise ValueError("local_end must be after local_start on each date")

        for field_name in ("created_at", "updated_at"):
            value = getattr(self, field_name)
            if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{field_name} must be a timezone-aware instant")
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must not precede created_at")

        decision_fields = (
            self.decision_actor_id, self.decision_at, self.decision_note_code
        )
        if self.status in (ExceptionStatus.APPROVED, ExceptionStatus.REJECTED):
            if not all(value is not None for value in decision_fields):
                raise ValueError("manager decision requires actor, timestamp and reason code")
            if not isinstance(self.decision_actor_id, str) or not self.decision_actor_id.strip():
                raise ValueError("decision_actor_id must be a non-empty identifier")
            if not isinstance(self.decision_at, datetime) or self.decision_at.tzinfo is None or self.decision_at.utcoffset() is None:
                raise ValueError("decision_at must be a timezone-aware instant")
            if not isinstance(self.decision_note_code, DecisionCode):
                raise ValueError("decision_note_code must be a constrained reason code")
            if not self.created_at <= self.decision_at <= self.updated_at:
                raise ValueError("decision_at must be between creation and update instants")
        elif any(value is not None for value in decision_fields):
            raise ValueError("non-decided requests must not carry manager decision fields")
