"""Atomic persistence for explicitly verified venue-local staff identity links.

The caller must authenticate and authorize the actor in the relevant venue before
calling this store. No personal attributes are accepted or used for reconciliation.
"""
from __future__ import annotations

from datetime import datetime, timezone
import sqlite3
from pathlib import Path


class IdentityMappingConflict(RuntimeError):
    """The requested identity link is missing, duplicated, or inconsistent."""


class StaffIdentityVenueMappingStore:
    def __init__(self, database: str | Path):
        self.database = str(database)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    @staticmethod
    def _utc_timestamp(value: str) -> str:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (AttributeError, ValueError) as exc:
            raise ValueError("occurred_at_utc must be an ISO-8601 timestamp with timezone") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("occurred_at_utc must include a timezone")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")

    def link(self, *, mapping_id: str, business_id: str, venue_id: str,
             staff_identity_id: str, staff_member_id: str, actor_id: str,
             reason_code: str, occurred_at_utc: str) -> dict:
        fields = (mapping_id, business_id, venue_id, staff_identity_id,
                  staff_member_id, actor_id)
        if any(not isinstance(value, str) or not value.strip() for value in fields):
            raise ValueError("mapping identifiers and actor must be non-empty strings")
        if reason_code not in {"MANAGER_VERIFIED", "LEGACY_RECONCILIATION"}:
            raise ValueError("reason_code must identify an explicit verification path")
        timestamp = self._utc_timestamp(occurred_at_utc)
        try:
            with self.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                membership = conn.execute("""SELECT 1 FROM staff_venue_memberships
                    WHERE business_id=? AND venue_id=? AND staff_identity_id=?""",
                    (business_id, venue_id, staff_identity_id)).fetchone()
                member = conn.execute("""SELECT 1 FROM staff_member
                    WHERE venue_id=? AND staff_member_id=?""",
                    (venue_id, staff_member_id)).fetchone()
                if membership is None or member is None:
                    raise IdentityMappingConflict("verified membership and venue-local staff member are required")
                conn.execute("""INSERT INTO staff_identity_venue_member_map
                    (mapping_id,business_id,venue_id,staff_identity_id,staff_member_id,
                     created_at_utc,created_by_actor_id,reason_code)
                    VALUES (?,?,?,?,?,?,?,?)""",
                    (mapping_id,business_id,venue_id,staff_identity_id,staff_member_id,
                     timestamp,actor_id,reason_code))
                conn.execute("""INSERT INTO staff_identity_venue_member_map_audit
                    (event_id,mapping_id,business_id,venue_id,staff_identity_id,staff_member_id,
                     action,actor_id,occurred_at_utc,reason_code)
                    VALUES (?,?,?,?,?,?,'LINKED',?,?,?)""",
                    (f"identity-map-linked:{mapping_id}",mapping_id,business_id,venue_id,
                     staff_identity_id,staff_member_id,actor_id,timestamp,reason_code))
                row = conn.execute("""SELECT mapping_id,business_id,venue_id,
                    staff_identity_id,staff_member_id,created_at_utc,
                    created_by_actor_id,reason_code
                    FROM staff_identity_venue_member_map
                    WHERE business_id=? AND venue_id=? AND staff_identity_id=?""",
                    (business_id,venue_id,staff_identity_id)).fetchone()
                conn.commit()
                return dict(row)
        except sqlite3.IntegrityError as exc:
            raise IdentityMappingConflict("identity link conflicts with an existing or invalid venue mapping") from exc
