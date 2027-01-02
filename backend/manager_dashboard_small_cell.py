"""Privacy mask for small staff-count cells in offline manager dashboards.

This is a display-layer safeguard, not a statistical guarantee against every
form of inference. Apply before serialization and review venue policy before
changing the threshold or metric allowlist.
"""
from copy import deepcopy

DEFAULT_MINIMUM = 3
STAFF_COUNT_METRICS = frozenset({"clocked_in_staff", "scheduled_staff", "upcoming_shifts"})


def suppress_small_staff_counts(*, principal, dashboard, minimum=DEFAULT_MINIMUM):
    if getattr(principal, "authenticated", False) is not True:
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(minimum, int) or isinstance(minimum, bool) or minimum < 2:
        raise ValueError("minimum must be an integer >= 2")
    if (not isinstance(dashboard, dict) or dashboard.get("venue_id") != venue_id
            or dashboard.get("is_live") is not False
            or dashboard.get("source") not in ("offline_trusted_snapshots",
                                                "offline_freshness_masked_snapshots")):
        raise ValueError("untrusted dashboard")
    metrics = dashboard.get("metrics")
    if not isinstance(metrics, dict):
        raise ValueError("invalid metrics")
    result = deepcopy(dashboard)
    for key in STAFF_COUNT_METRICS:
        item = metrics.get(key)
        if item is None:
            continue
        if not isinstance(item, dict) or item.get("status") not in ("available", "unavailable"):
            raise ValueError("invalid staff metric")
        if item["status"] == "unavailable":
            if item.get("value") is not None:
                raise ValueError("unavailable metric has value")
            continue
        value = item.get("value")
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError("staff count must be a non-negative integer")
        if 0 < value < minimum:
            result["metrics"][key] = {
                "status": "suppressed",
                "value": None,
                "reason": "small_cell_privacy",
            }
    result["privacy"] = {"small_staff_count_minimum": minimum,
                         "small_cell_suppression_applied": True}
    return result
