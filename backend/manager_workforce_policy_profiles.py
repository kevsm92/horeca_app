"""Manager-authorized application service for workforce policy profiles.

The caller must construct TrustedWorkforceActor from authenticated server state.
This service stores policy provenance only; it is not a Belgian legal rule engine.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
import hashlib
import json
from typing import Callable

from workforce_policy_profile_store import PolicyProfileConflict, WorkforcePolicyProfileStore
from workforce_policy_resolution import resolve_workforce_policy


@dataclass(frozen=True)
class TrustedWorkforceActor:
    actor_id: str
    business_id: str
    venue_id: str
    authenticated: bool
    membership_active: bool
    capabilities: frozenset[str]


class ManagerWorkforcePolicyProfiles:
    def __init__(self, store: WorkforcePolicyProfileStore,
                 clock: Callable[[], datetime] | None = None):
        self._store = store
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @staticmethod
    def _authorize(actor: TrustedWorkforceActor, capability: str) -> None:
        if not isinstance(actor, TrustedWorkforceActor) or not actor.authenticated:
            raise PermissionError("authentication required")
        if not actor.membership_active:
            raise PermissionError("active venue membership required")
        for field in (actor.actor_id, actor.business_id, actor.venue_id):
            if not isinstance(field, str) or not field.strip():
                raise PermissionError("trusted tenant context required")
        if type(actor.authenticated) is not bool or type(actor.membership_active) is not bool:
            raise PermissionError("invalid authentication or membership state")
        if not isinstance(actor.capabilities, frozenset) or not all(
                isinstance(item, str) and item.strip() for item in actor.capabilities):
            raise PermissionError("invalid trusted capability set")
        if capability not in actor.capabilities:
            raise PermissionError("required workforce policy capability missing")

    def create_draft(self, *, actor: TrustedWorkforceActor, policy_id: str,
                     version: int, worker_categories: list[str] | tuple[str, ...],
                     effective_from: str, effective_until: str | None,
                     source_ids: list[str] | tuple[str, ...]) -> dict:
        self._authorize(actor, "workforce_policy.manage")
        return self._store.create_draft(
            policy_id=policy_id, version=version,
            business_id=actor.business_id, venue_id=actor.venue_id,
            worker_categories=worker_categories, effective_from=effective_from,
            effective_until=effective_until, source_ids=source_ids,
        )

    def list_versions(self, *, actor: TrustedWorkforceActor, policy_id: str) -> tuple[dict, ...]:
        self._authorize(actor, "workforce_policy.manage")
        return tuple(self._store.list_versions(
            business_id=actor.business_id, venue_id=actor.venue_id, policy_id=policy_id
        ))

    def approve_draft(self, *, actor: TrustedWorkforceActor, policy_id: str,
                      version: int, expected_status: str,
                      expected_version: int, idempotency_key: str) -> dict:
        self._authorize(actor, "workforce_policy.approve")
        if expected_status != "draft" or isinstance(expected_version, bool) \
                or not isinstance(expected_version, int) or expected_version != version:
            raise PolicyProfileConflict("stale or invalid expected policy state")
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise ValueError("idempotency_key must be non-empty text")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise ValueError("version must be a positive integer")

        profile = self._store.get(
            business_id=actor.business_id, venue_id=actor.venue_id,
            policy_id=policy_id, version=version,
        )
        if profile is None:
            raise LookupError("policy profile not found")
        event_material = json.dumps(
            [actor.business_id, actor.venue_id, actor.actor_id, "approve", idempotency_key.strip()],
            ensure_ascii=False, separators=(",", ":"),
        )
        event_id = "wfpa_" + hashlib.sha256(event_material.encode("utf-8")).hexdigest()[:48]

        existing = self._approval_replay(
            event_id=event_id, actor=actor, policy_id=policy_id, version=version
        )
        if existing is not None:
            return existing
        if profile["status"] != "draft":
            raise PolicyProfileConflict("only an existing draft can be approved")

        now = self._clock()
        if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("service clock must return a timezone-aware datetime")
        approved_at = now.astimezone(timezone.utc).isoformat(timespec="seconds")
        try:
            return self._store.approve(
                business_id=actor.business_id, venue_id=actor.venue_id,
                policy_id=policy_id, version=version, reviewer_id=actor.actor_id,
                approved_at_utc=approved_at, event_id=event_id,
            )
        except PolicyProfileConflict:
            replay = self._approval_replay(
                event_id=event_id, actor=actor, policy_id=policy_id, version=version
            )
            if replay is not None:
                return replay
            raise

    def _approval_replay(self, *, event_id: str, actor: TrustedWorkforceActor,
                         policy_id: str, version: int) -> dict | None:
        conn = self._store.connect()
        try:
            row = conn.execute("""SELECT business_id,venue_id,policy_id,version,reviewer_id
                FROM workforce_policy_approval_event WHERE event_id=?""", (event_id,)).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        if (row["business_id"], row["venue_id"], row["policy_id"],
                row["version"], row["reviewer_id"]) != (
                actor.business_id, actor.venue_id, policy_id, version, actor.actor_id):
            raise PolicyProfileConflict("idempotency key conflicts with prior approval")
        profile = self._store.get(
            business_id=actor.business_id, venue_id=actor.venue_id,
            policy_id=policy_id, version=version,
        )
        if profile is None or profile["status"] != "approved":
            raise PolicyProfileConflict("approval event has inconsistent profile state")
        return profile

    def resolve_for_shift(self, *, actor: TrustedWorkforceActor, policy_id: str,
                          worker_category: str, shift_date: date) -> dict:
        self._authorize(actor, "workforce_policy.read")
        profiles = self._store.list_versions(
            business_id=actor.business_id, venue_id=actor.venue_id, policy_id=policy_id
        )
        return resolve_workforce_policy(
            profiles, business_id=actor.business_id, venue_id=actor.venue_id,
            worker_category=worker_category, shift_date=shift_date,
        )
