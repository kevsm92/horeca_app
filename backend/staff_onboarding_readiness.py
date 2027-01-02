"""Evidence-aware onboarding readiness for a venue staff membership.

This is a pure decision function, not an account activator or legal compliance
claim. Callers must supply trusted, persisted records from the same venue.
"""
from datetime import datetime, timezone

REQUIRED_STEPS = frozenset({
    "venue_induction",
    "role_grant_review",
    "safety_sop_acknowledgement",
    "station_training_signoff",
})


def evaluate_onboarding_readiness(*, membership, steps, venue_id):
    """Return readiness and missing step keys; never infer completion.

    Each completed step needs a stable record id, actor id, timezone-aware
    server timestamp and (for SOP acknowledgement) an exact revision id.
    Only the four declared step keys are accepted, avoiding client-defined
    checklist requirements that could silently weaken the gate.
    """
    if not isinstance(venue_id, str) or not venue_id:
        raise ValueError("trusted venue required")
    if not isinstance(membership, dict):
        raise ValueError("membership required")
    if membership.get("venue_id") != venue_id:
        raise PermissionError("membership venue mismatch")
    if membership.get("status") != "active":
        return {"ready": False, "missing_steps": sorted(REQUIRED_STEPS),
                "reason": "membership_not_active"}

    if not isinstance(steps, dict) or set(steps) - REQUIRED_STEPS:
        raise ValueError("unknown onboarding step")

    missing = []
    for key in sorted(REQUIRED_STEPS):
        record = steps.get(key)
        if not isinstance(record, dict) or record.get("status") != "completed":
            missing.append(key)
            continue
        if not all(isinstance(record.get(field), str) and record[field].strip()
                   for field in ("record_id", "actor_id")):
            missing.append(key)
            continue
        timestamp = record.get("occurred_at")
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None or timestamp.utcoffset() is None:
            missing.append(key)
            continue
        if key == "safety_sop_acknowledgement" and not (
            isinstance(record.get("sop_revision_id"), str)
            and record["sop_revision_id"].strip()
        ):
            missing.append(key)

    return {
        "ready": not missing,
        "missing_steps": missing,
        "reason": "ready_for_manager_review" if not missing else "steps_incomplete",
        "activation_performed": False,
        "legal_compliance_certified": False,
    }
