"""Fail-closed resolution of approved, versioned workforce policy profiles.

This module selects provenance only. It does not calculate legal compliance,
working-time limits, overtime, pay, or disciplinary outcomes.
"""
from datetime import date


def _required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _iso_date(value, field, *, optional=False):
    if value is None and optional:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO date")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO date") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field} must use YYYY-MM-DD")
    return parsed


def _review(reason, profile=None):
    return {
        "status": "needs_qualified_review",
        "reason": reason,
        "policy_id": profile.get("policy_id") if profile else None,
        "version": profile.get("version") if profile else None,
        "source_ids": tuple(profile.get("source_ids", ())) if profile else (),
    }


def resolve_workforce_policy(profiles, *, business_id, venue_id, worker_category, shift_date):
    """Resolve exactly one approved profile for an explicit worker category/date.

    Profiles must already be obtained from trusted, venue-authorized storage.
    No display-name, role-title, nationality, schedule, or historical-hours
    inference is performed. Unknown, unapproved, or overlapping profiles fail
    closed and never yield a compliance conclusion.
    """
    business_id = _required_text(business_id, "business_id")
    venue_id = _required_text(venue_id, "venue_id")
    worker_category = _required_text(worker_category, "worker_category")
    if type(shift_date) is not date:
        raise ValueError("shift_date must be a date")

    eligible = []
    review_candidates = []
    for profile in profiles:
        if not isinstance(profile, dict):
            raise ValueError("each policy profile must be a mapping")
        if profile.get("business_id") != business_id or profile.get("venue_id") != venue_id:
            continue
        categories = profile.get("worker_categories")
        if not isinstance(categories, (list, tuple)) or worker_category not in categories:
            continue
        start = _iso_date(profile.get("effective_from"), "effective_from")
        end = _iso_date(profile.get("effective_until"), "effective_until", optional=True)
        if end is not None and end < start:
            raise ValueError("effective_until precedes effective_from")
        if not (start <= shift_date and (end is None or shift_date <= end)):
            continue

        review_candidates.append(profile)
        policy_id = profile.get("policy_id")
        source_ids = profile.get("source_ids")
        approved = (
            isinstance(policy_id, str) and bool(policy_id.strip())
            and profile.get("status") == "approved"
            and isinstance(profile.get("version"), int)
            and not isinstance(profile.get("version"), bool)
            and profile["version"] > 0
            and isinstance(source_ids, (list, tuple))
            and bool(source_ids)
            and all(isinstance(item, str) and item.strip() for item in source_ids)
            and len(set(source_ids)) == len(source_ids)
            and isinstance(profile.get("reviewer_id"), str)
            and bool(profile["reviewer_id"].strip())
            and isinstance(profile.get("approved_at_utc"), str)
            and bool(profile["approved_at_utc"].strip())
        )
        if approved:
            eligible.append(profile)

    if len(eligible) > 1:
        return _review("overlapping_approved_profiles")
    if not eligible:
        if review_candidates:
            return _review("profile_not_approved_or_missing_provenance", review_candidates[0])
        return _review("no_applicable_profile")

    profile = eligible[0]
    return {
        "status": "resolved",
        "reason": None,
        "policy_id": profile["policy_id"],
        "version": profile["version"],
        "source_ids": tuple(profile["source_ids"]),
    }
