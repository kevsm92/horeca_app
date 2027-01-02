"""Append-only, in-memory lifecycle for venue-configured station staffing targets.

This domain layer is deliberately not an HTTP endpoint or durable store. It provides
validated revision/approval semantics for later integration with the authenticated
SQLite/API layer. Targets are planning inputs, never statutory staffing minima.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
from collections.abc import Mapping


@dataclass(frozen=True)
class StationTargetRevision:
    target_set_id: str
    venue_id: str
    revision: int
    station_targets: tuple[tuple[str, int], ...]
    author_id: str
    created_at: datetime
    reason: str


@dataclass(frozen=True)
class StationTargetApproval:
    target_set_id: str
    venue_id: str
    revision: int
    effective_from: datetime
    approved_by: str
    approved_at: datetime


@dataclass(frozen=True)
class StationTargetRejection:
    target_set_id: str
    venue_id: str
    revision: int
    rejected_by: str
    rejected_at: datetime
    reason: str


@dataclass(frozen=True)
class StationTargetAuditEvent:
    venue_id: str
    target_set_id: str
    revision: int
    action: str
    actor_id: str
    occurred_at: datetime
    reason: str


def _instant(value: datetime, field: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _manager(principal) -> tuple[str, str]:
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("authenticated venue manager required")
    venue_id = getattr(principal, "venue_id", None)
    actor_id = getattr(principal, "staff_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip() or not isinstance(actor_id, str) or not actor_id.strip():
        raise PermissionError("trusted manager and venue context required")
    return venue_id, actor_id


class StationTargetLedger:
    """Thread-safe domain prototype; revisions and audit events are append-only."""

    def __init__(self, *, require_separate_approval: bool = True):
        self._require_separate_approval = require_separate_approval
        self._revisions: dict[tuple[str, str, int], StationTargetRevision] = {}
        self._approvals: list[StationTargetApproval] = []
        self._rejections: list[StationTargetRejection] = []
        self._audit: list[StationTargetAuditEvent] = []
        self._lock = RLock()

    def create_draft(self, *, principal, target_set_id: str, station_targets: Mapping[str, int],
                     station_venue_by_id: Mapping[str, str], expected_revision: int,
                     created_at: datetime, reason: str) -> StationTargetRevision:
        venue_id, actor_id = _manager(principal)
        if not isinstance(target_set_id, str) or not target_set_id.strip():
            raise ValueError("target_set_id is required")
        if type(expected_revision) is not int or expected_revision < 0:
            raise ValueError("expected_revision must be a non-negative integer")
        if not isinstance(station_targets, Mapping) or not isinstance(station_venue_by_id, Mapping):
            raise ValueError("station targets and station registry must be mappings")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("change reason is required")
        created_at = _instant(created_at, "created_at")
        normalized = []
        for station_id, count in station_targets.items():
            if not isinstance(station_id, str) or not station_id.strip():
                raise ValueError("station identifiers must be non-empty strings")
            if station_venue_by_id.get(station_id) != venue_id:
                raise ValueError("station does not belong to authenticated venue")
            if type(count) is not int or count < 0:
                raise ValueError("staffing targets must be non-negative integers")
            normalized.append((station_id, count))
        if not normalized:
            raise ValueError("a target revision must include at least one station")
        normalized.sort()
        with self._lock:
            existing = [r.revision for r in self._revisions.values()
                        if r.venue_id == venue_id and r.target_set_id == target_set_id]
            current = max(existing, default=0)
            if expected_revision != current:
                raise RuntimeError("stale target revision")
            revision = StationTargetRevision(target_set_id, venue_id, current + 1,
                                             tuple(normalized), actor_id, created_at, reason.strip())
            key = (venue_id, target_set_id, revision.revision)
            self._revisions[key] = revision
            self._audit.append(StationTargetAuditEvent(
                venue_id, target_set_id, revision.revision, "draft_created", actor_id, created_at, reason.strip()))
            return revision

    def approve(self, *, principal, target_set_id: str, revision: int, expected_revision: int,
                effective_from: datetime, approved_at: datetime) -> StationTargetApproval:
        venue_id, actor_id = _manager(principal)
        if type(revision) is not int or revision < 1 or type(expected_revision) is not int:
            raise ValueError("revision values must be positive integers")
        effective_from = _instant(effective_from, "effective_from")
        approved_at = _instant(approved_at, "approved_at")
        if approved_at < effective_from:
            raise ValueError("approval cannot precede effective_from")
        with self._lock:
            key = (venue_id, target_set_id, revision)
            draft = self._revisions.get(key)
            latest = max((r.revision for r in self._revisions.values()
                          if r.venue_id == venue_id and r.target_set_id == target_set_id), default=0)
            if draft is None:
                raise LookupError("target draft not found in authenticated venue")
            if latest != expected_revision or revision != latest:
                raise RuntimeError("stale target revision")
            if any(a.venue_id == venue_id and a.target_set_id == target_set_id and a.revision == revision
                   for a in self._approvals):
                raise RuntimeError("target revision already approved")
            if any(r.venue_id == venue_id and r.target_set_id == target_set_id and r.revision == revision
                   for r in self._rejections):
                raise RuntimeError("rejected target revision cannot be approved")
            if self._require_separate_approval and draft.author_id == actor_id:
                raise PermissionError("a different manager must approve this revision")
            previous = [a.effective_from for a in self._approvals
                        if a.venue_id == venue_id and a.target_set_id == target_set_id]
            if previous and effective_from <= max(previous):
                raise RuntimeError("effective_from must follow the latest approved revision")
            approval = StationTargetApproval(target_set_id, venue_id, revision,
                                             effective_from, actor_id, approved_at)
            self._approvals.append(approval)
            self._audit.append(StationTargetAuditEvent(
                venue_id, target_set_id, revision, "approved", actor_id, approved_at,
                f"effective_from={effective_from.isoformat()}"))
            return approval

    def reject(self, *, principal, target_set_id: str, revision: int, expected_revision: int,
               rejected_at: datetime, reason: str) -> StationTargetRejection:
        """Reject an exact draft revision without deleting it or changing prior approvals."""
        venue_id, actor_id = _manager(principal)
        if not isinstance(target_set_id, str) or not target_set_id.strip():
            raise ValueError("target_set_id is required")
        if type(revision) is not int or revision < 1 or type(expected_revision) is not int:
            raise ValueError("revision values must be positive integers")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("rejection reason is required")
        rejected_at = _instant(rejected_at, "rejected_at")
        with self._lock:
            key = (venue_id, target_set_id, revision)
            if key not in self._revisions:
                raise LookupError("target draft not found in authenticated venue")
            latest = max((r.revision for r in self._revisions.values()
                          if r.venue_id == venue_id and r.target_set_id == target_set_id), default=0)
            if latest != expected_revision or revision != latest:
                raise RuntimeError("stale target revision")
            if any(a.venue_id == venue_id and a.target_set_id == target_set_id and a.revision == revision
                   for a in self._approvals):
                raise RuntimeError("approved target revision cannot be rejected")
            if any(r.venue_id == venue_id and r.target_set_id == target_set_id and r.revision == revision
                   for r in self._rejections):
                raise RuntimeError("target revision already rejected")
            rejection = StationTargetRejection(target_set_id, venue_id, revision, actor_id,
                                               rejected_at, reason.strip())
            self._rejections.append(rejection)
            self._audit.append(StationTargetAuditEvent(
                venue_id, target_set_id, revision, "rejected", actor_id, rejected_at, reason.strip()))
            return rejection

    def effective_at(self, *, principal, target_set_id: str, at: datetime):
        """Return the immutable revision/approval pair effective at an instant, or None."""
        venue_id, _ = _manager(principal)
        at = _instant(at, "at")
        with self._lock:
            eligible = [a for a in self._approvals
                        if a.venue_id == venue_id and a.target_set_id == target_set_id and a.effective_from <= at]
            if not eligible:
                return None
            approval = max(eligible, key=lambda a: (a.effective_from, a.revision))
            return self._revisions[(venue_id, target_set_id, approval.revision)], approval

    def audit_history(self, *, principal, target_set_id: str) -> tuple[StationTargetAuditEvent, ...]:
        venue_id, _ = _manager(principal)
        with self._lock:
            return tuple(e for e in self._audit if e.venue_id == venue_id and e.target_set_id == target_set_id)
