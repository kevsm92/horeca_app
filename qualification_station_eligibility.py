"""Pure, fail-closed station qualification eligibility evaluation.

Inputs must already be authorized and venue-filtered by the caller. This
module neither reads evidence nor changes a roster or employee record.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

Reason = Literal[
    "ELIGIBLE", "MISSING_QUALIFICATION", "UNVERIFIED_EVIDENCE",
    "EXPIRED", "SUSPENDED", "REVOKED", "POLICY_UNAVAILABLE",
]


@dataclass(frozen=True)
class QualificationRequirement:
    code: str
    version: str


@dataclass(frozen=True)
class QualificationRecord:
    code: str
    version: str
    status: Literal["verified", "unverified", "suspended", "revoked"]
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    status_effective_at: datetime | None = None


@dataclass(frozen=True)
class EligibilityDecision:
    reason: Reason
    qualification_code: str | None = None


def _instant(value: datetime | None, field: str) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def evaluate_station_eligibility(
    *,
    required_qualifications: tuple[QualificationRequirement, ...] | None,
    records: tuple[QualificationRecord, ...],
    shift_start: datetime,
    shift_end: datetime,
) -> EligibilityDecision:
    """Evaluate exact qualification versions over the full shift interval.

    The shift interval is half-open [start, end). A credential expiring before
    the shift ends is not sufficient. A suspension/revocation effective before
    the end of the shift also makes the assignment ineligible. Unknown policy
    fails closed; an empty, explicitly configured requirement set is eligible.
    """
    start = _instant(shift_start, "shift_start")
    end = _instant(shift_end, "shift_end")
    if start is None or end is None or end <= start:
        raise ValueError("shift interval must be positive and timezone-aware")
    if required_qualifications is None:
        return EligibilityDecision("POLICY_UNAVAILABLE")
    if not isinstance(required_qualifications, tuple) or not isinstance(records, tuple):
        raise ValueError("requirements and records must be tuples")

    seen_requirements: set[tuple[str, str]] = set()
    for requirement in required_qualifications:
        if (not isinstance(requirement, QualificationRequirement)
                or not isinstance(requirement.code, str) or not requirement.code.strip()
                or not isinstance(requirement.version, str) or not requirement.version.strip()):
            raise ValueError("invalid qualification requirement")
        key = (requirement.code, requirement.version)
        if key in seen_requirements:
            raise ValueError("duplicate qualification requirement")
        seen_requirements.add(key)

    by_key: dict[tuple[str, str], QualificationRecord] = {}
    for record in records:
        if (not isinstance(record, QualificationRecord)
                or not isinstance(record.code, str) or not record.code.strip()
                or not isinstance(record.version, str) or not record.version.strip()
                or record.status not in {"verified", "unverified", "suspended", "revoked"}):
            raise ValueError("invalid qualification record")
        key = (record.code, record.version)
        if key in by_key:
            raise ValueError("duplicate qualification record")
        valid_from = _instant(record.valid_from, "valid_from")
        valid_until = _instant(record.valid_until, "valid_until")
        _instant(record.status_effective_at, "status_effective_at")
        if valid_from is not None and valid_until is not None and valid_until <= valid_from:
            raise ValueError("qualification validity interval must be positive")
        by_key[key] = record

    for requirement in required_qualifications:
        record = by_key.get((requirement.code, requirement.version))
        if record is None:
            return EligibilityDecision("MISSING_QUALIFICATION", requirement.code)
        if record.status == "unverified":
            return EligibilityDecision("UNVERIFIED_EVIDENCE", requirement.code)
        if record.status in {"suspended", "revoked"}:
            effective = _instant(record.status_effective_at, "status_effective_at")
            if effective is None or effective < end:
                return EligibilityDecision(record.status.upper(), requirement.code)  # type: ignore[arg-type]
        valid_from = _instant(record.valid_from, "valid_from")
        valid_until = _instant(record.valid_until, "valid_until")
        if valid_from is not None and valid_from > start:
            return EligibilityDecision("MISSING_QUALIFICATION", requirement.code)
        if valid_until is not None and valid_until < end:
            return EligibilityDecision("EXPIRED", requirement.code)

    return EligibilityDecision("ELIGIBLE")
