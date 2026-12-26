"""Read-only qualification renewal reminder projection over authorized snapshots."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

@dataclass(frozen=True)
class QualificationSnapshot:
    membership_id: str
    qualification_record_id: str
    qualification_code: str
    title: str
    status: str
    expires_at: datetime | None
    source_revision: int
    reminder_policy_revision: str | None
    reminder_days: tuple[int, ...] | None

@dataclass(frozen=True)
class QualificationReminder:
    membership_id: str
    qualification_record_id: str
    qualification_code: str
    title: str
    status: str
    expires_at_utc: str | None
    expires_at_local: str | None
    reminder_window_days: int | None
    source_revision: int
    reminder_policy_revision: str | None

def project_qualification_reminders(
    snapshots: Iterable[QualificationSnapshot], *, as_of: datetime, venue_timezone: str
) -> tuple[QualificationReminder, ...]:
    """Project configured reminders; never verifies, mutates, or sends messages.

    Caller must authenticate and venue-filter snapshots before calling. Expiry
    compares exact UTC instants; venue timezone is for display only.
    """
    if not isinstance(as_of, datetime) or as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    try:
        local_zone = ZoneInfo(venue_timezone)
    except (ZoneInfoNotFoundError, TypeError) as exc:
        raise ValueError("venue_timezone must be a valid IANA timezone") from exc
    now_utc = as_of.astimezone(timezone.utc)
    latest: dict[tuple[str, str, str | None, tuple[int, ...] | None], QualificationReminder] = {}
    seen_revisions: dict[tuple[str, str, str | None, tuple[int, ...] | None], int] = {}

    for item in snapshots:
        if not isinstance(item, QualificationSnapshot):
            raise ValueError("all snapshots must be QualificationSnapshot instances")
        if not item.membership_id or not item.qualification_record_id or not item.qualification_code:
            raise ValueError("qualification and membership identifiers are required")
        if type(item.source_revision) is not int or item.source_revision < 1:
            raise ValueError("source_revision must be a positive integer")
        if item.status in {"revoked", "superseded"}:
            continue
        if item.status not in {"verified", "unverified"}:
            raise ValueError("status must be verified, unverified, revoked or superseded")
        if not isinstance(item.title, str) or not item.title.strip():
            raise ValueError("title is required")
        offsets = item.reminder_days
        if offsets is not None and (
            not isinstance(offsets, tuple) or not offsets
            or any(type(day) is not int or day < 0 for day in offsets)
            or tuple(sorted(set(offsets), reverse=True)) != offsets
        ):
            raise ValueError("reminder_days must be unique non-negative integers in descending order")
        if item.expires_at is not None and (
            not isinstance(item.expires_at, datetime)
            or item.expires_at.tzinfo is None or item.expires_at.utcoffset() is None
        ):
            raise ValueError("expires_at must be timezone-aware")
        key = (item.membership_id, item.qualification_record_id, item.reminder_policy_revision, offsets)
        if key in seen_revisions:
            if seen_revisions[key] != item.source_revision:
                raise ValueError("duplicate snapshot identity has conflicting source revisions")
            continue
        seen_revisions[key] = item.source_revision

        status, window = "", None
        expiry_utc, expiry_local = None, None
        if item.status == "unverified":
            status = "UNVERIFIED"
        elif item.reminder_policy_revision is None or offsets is None:
            status = "POLICY_UNKNOWN"
        elif item.expires_at is None:
            status = "NO_EXPIRY"
        else:
            expiry = item.expires_at.astimezone(timezone.utc)
            expiry_utc = expiry.isoformat()
            expiry_local = expiry.astimezone(local_zone).isoformat()
            remaining = (expiry - now_utc).total_seconds() / 86400
            if remaining <= 0:
                status = "EXPIRED"
            elif remaining <= offsets[0]:
                status = "UPCOMING"
                window = next(day for day in reversed(offsets) if remaining <= day)
            else:
                continue
        latest[key] = QualificationReminder(
            item.membership_id, item.qualification_record_id, item.qualification_code,
            item.title, status, expiry_utc, expiry_local, window,
            item.source_revision, item.reminder_policy_revision,
        )

    return tuple(sorted(latest.values(), key=lambda row: (
        row.status, row.expires_at_utc or "", row.membership_id, row.qualification_record_id
    )))
