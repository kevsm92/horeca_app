"""SQLite persistence for versioned, venue-scoped workforce policy profiles.

This is a storage primitive, not an authorization service or legal rule engine.
Callers must authorize the actor and derive business/venue scope from trusted
server state before invoking it. Profiles are immutable after approval.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
import sqlite3
from pathlib import Path


class PolicyProfileConflict(RuntimeError):
    """A profile version or approval transition conflicts with stored state."""


class WorkforcePolicyProfileStore:
    def __init__(self, database: str | Path):
        self.database = str(database)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    @staticmethod
    def _text(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be non-empty text")
        return value.strip()

    @staticmethod
    def _date(value: str, field: str) -> str:
        if not isinstance(value, str):
            raise ValueError(f"{field} must be YYYY-MM-DD")
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(f"{field} must be YYYY-MM-DD") from exc
        if parsed.isoformat() != value:
            raise ValueError(f"{field} must be YYYY-MM-DD")
        return value

    @staticmethod
    def _utc(value: str) -> str:
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (AttributeError, ValueError) as exc:
            raise ValueError("approved_at_utc must be timezone-aware ISO-8601") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("approved_at_utc must be timezone-aware ISO-8601")
        return parsed.astimezone(timezone.utc).isoformat(timespec="seconds")

    def create_draft(self, *, policy_id: str, version: int, business_id: str,
                     venue_id: str, worker_categories: list[str] | tuple[str, ...],
                     effective_from: str, effective_until: str | None,
                     source_ids: list[str] | tuple[str, ...]) -> dict:
        policy_id = self._text(policy_id, "policy_id")
        business_id = self._text(business_id, "business_id")
        venue_id = self._text(venue_id, "venue_id")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be a positive integer")
        start = self._date(effective_from, "effective_from")
        end = self._date(effective_until, "effective_until") if effective_until is not None else None
        if end is not None and end < start:
            raise ValueError("effective_until precedes effective_from")
        if not isinstance(worker_categories, (list, tuple)) or not worker_categories:
            raise ValueError("at least one worker category is required")
        categories = [self._text(x, "worker_category") for x in worker_categories]
        if len(set(categories)) != len(categories):
            raise ValueError("worker categories must be unique")
        if not isinstance(source_ids, (list, tuple)) or not source_ids:
            raise ValueError("at least one source identifier is required")
        sources = [self._text(x, "source_id") for x in source_ids]
        if len(set(sources)) != len(sources):
            raise ValueError("source identifiers must be unique")
        try:
            with self.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("""INSERT INTO workforce_policy_profile
                    (policy_id,version,business_id,venue_id,effective_from,effective_until,status)
                    VALUES (?,?,?,?,?,?,'draft')""",
                    (policy_id, version, business_id, venue_id, start, end))
                conn.executemany("""INSERT INTO workforce_policy_category
                    (policy_id,version,worker_category) VALUES (?,?,?)""",
                    [(policy_id, version, item) for item in categories])
                conn.executemany("""INSERT INTO workforce_policy_source
                    (policy_id,version,source_id) VALUES (?,?,?)""",
                    [(policy_id, version, item) for item in sources])
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise PolicyProfileConflict("policy profile version already exists or violates constraints") from exc
        return self.get(business_id=business_id, venue_id=venue_id,
                        policy_id=policy_id, version=version)

    def approve(self, *, business_id: str, venue_id: str, policy_id: str,
                version: int, reviewer_id: str, approved_at_utc: str,
                event_id: str) -> dict:
        business_id = self._text(business_id, "business_id")
        venue_id = self._text(venue_id, "venue_id")
        policy_id = self._text(policy_id, "policy_id")
        reviewer_id = self._text(reviewer_id, "reviewer_id")
        event_id = self._text(event_id, "event_id")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be a positive integer")
        timestamp = self._utc(approved_at_utc)
        try:
            with self.connect() as conn:
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute("""SELECT status FROM workforce_policy_profile
                    WHERE business_id=? AND venue_id=? AND policy_id=? AND version=?""",
                    (business_id, venue_id, policy_id, version)).fetchone()
                if row is None or row["status"] != "draft":
                    raise PolicyProfileConflict("only an existing draft can be approved")
                if conn.execute("""SELECT 1 FROM workforce_policy_source
                    WHERE policy_id=? AND version=? LIMIT 1""", (policy_id, version)).fetchone() is None:
                    raise PolicyProfileConflict("approved profile requires source provenance")
                conn.execute("""UPDATE workforce_policy_profile SET status='approved',
                    reviewer_id=?,approved_at_utc=? WHERE business_id=? AND venue_id=?
                    AND policy_id=? AND version=? AND status='draft'""",
                    (reviewer_id, timestamp, business_id, venue_id, policy_id, version))
                conn.execute("""INSERT INTO workforce_policy_approval_event
                    (event_id,business_id,venue_id,policy_id,version,reviewer_id,approved_at_utc)
                    VALUES (?,?,?,?,?,?,?)""",
                    (event_id,business_id,venue_id,policy_id,version,reviewer_id,timestamp))
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise PolicyProfileConflict("approval conflicts with stored provenance") from exc
        return self.get(business_id=business_id, venue_id=venue_id,
                        policy_id=policy_id, version=version)

    def get(self, *, business_id: str, venue_id: str, policy_id: str,
            version: int) -> dict | None:
        with self.connect() as conn:
            row = conn.execute("""SELECT policy_id,version,business_id,venue_id,
                effective_from,effective_until,status,reviewer_id,approved_at_utc
                FROM workforce_policy_profile WHERE business_id=? AND venue_id=?
                AND policy_id=? AND version=?""",
                (business_id,venue_id,policy_id,version)).fetchone()
            if row is None:
                return None
            categories = conn.execute("""SELECT worker_category FROM workforce_policy_category
                WHERE policy_id=? AND version=? ORDER BY worker_category""", (policy_id,version)).fetchall()
            sources = conn.execute("""SELECT source_id FROM workforce_policy_source
                WHERE policy_id=? AND version=? ORDER BY source_id""", (policy_id,version)).fetchall()
        result = dict(row)
        result["worker_categories"] = [x[0] for x in categories]
        result["source_ids"] = [x[0] for x in sources]
        return result

    def list_versions(self, *, business_id: str, venue_id: str,
                      policy_id: str) -> list[dict]:
        """List every version for one exact tenant and policy identifier.

        Drafts are included for manager workflow callers; this method does not
        authorize callers. The service boundary must authorize and derive both
        tenant identifiers from trusted membership state before calling it.
        """
        business_id = self._text(business_id, "business_id")
        venue_id = self._text(venue_id, "venue_id")
        policy_id = self._text(policy_id, "policy_id")
        with self.connect() as conn:
            rows = conn.execute("""SELECT policy_id, version FROM workforce_policy_profile
                WHERE business_id=? AND venue_id=? AND policy_id=?
                ORDER BY version DESC""", (business_id, venue_id, policy_id)).fetchall()
            profiles = []
            for row in rows:
                version = row["version"]
                profile = dict(conn.execute("""SELECT policy_id,version,business_id,venue_id,
                    effective_from,effective_until,status,reviewer_id,approved_at_utc
                    FROM workforce_policy_profile WHERE business_id=? AND venue_id=?
                    AND policy_id=? AND version=?""",
                    (business_id, venue_id, policy_id, version)).fetchone())
                profile["worker_categories"] = [item[0] for item in conn.execute(
                    """SELECT worker_category FROM workforce_policy_category
                    WHERE policy_id=? AND version=? ORDER BY worker_category""",
                    (policy_id, version)).fetchall()]
                profile["source_ids"] = [item[0] for item in conn.execute(
                    """SELECT source_id FROM workforce_policy_source
                    WHERE policy_id=? AND version=? ORDER BY source_id""",
                    (policy_id, version)).fetchall()]
                profiles.append(profile)
        return profiles
