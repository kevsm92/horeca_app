"""Minimal venue-scoped staff identity lifecycle; contains no personal data."""
from dataclasses import dataclass
from datetime import datetime

ROLES = frozenset({"staff", "shift_lead", "manager"})


@dataclass(frozen=True)
class StaffIdentity:
    venue_id: str
    staff_id: str
    role: str
    status: str
    created_at: datetime
    ended_at: datetime | None = None

    def __post_init__(self):
        if not isinstance(self.venue_id, str) or not self.venue_id.strip():
            raise ValueError("venue_id must be non-empty")
        if not isinstance(self.staff_id, str) or not self.staff_id.strip():
            raise ValueError("staff_id must be non-empty")
        if self.role not in ROLES:
            raise ValueError("unsupported staff role")
        if self.status not in {"active", "offboarded"}:
            raise ValueError("unsupported staff status")
        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        if self.ended_at is not None:
            if self.ended_at.tzinfo is None or self.ended_at.utcoffset() is None:
                raise ValueError("ended_at must be timezone-aware")
            if self.ended_at < self.created_at:
                raise ValueError("ended_at cannot precede created_at")
        if (self.status == "offboarded") != (self.ended_at is not None):
            raise ValueError("offboarded status requires ended_at; active identity forbids it")

    def assert_same_venue(self, requested_venue_id: str) -> None:
        """Fail closed; caller must supply server-derived venue context."""
        if requested_venue_id != self.venue_id:
            raise PermissionError("staff identity belongs to another venue")

    def offboard(self, *, at: datetime) -> "StaffIdentity":
        if self.status != "active":
            raise ValueError("identity is already offboarded")
        return StaffIdentity(self.venue_id, self.staff_id, self.role, "offboarded", self.created_at, at)
