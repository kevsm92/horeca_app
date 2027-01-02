"""Complementary suppression for aggregate workforce reports.

This prevents a visible total from revealing a component withheld for a small
cohort. It is a narrow disclosure guard, not anonymisation or differential privacy.
"""

ALLOWED_STATES = {
    "available", "unavailable", "suppressed_small_cohort",
    "suppressed_complementary",
}


def suppress_complementary_total(metrics, *, total_key, component_keys):
    """Copy metric states and suppress the total when any component is hidden.

    Inputs use {status, value} records. Existing unavailable/suppressed states
    remain distinct; available values must be non-negative integers (not bool).
    """
    if not isinstance(metrics, dict) or not isinstance(total_key, str):
        raise ValueError("metrics and total_key are required")
    if not isinstance(component_keys, (list, tuple)) or not component_keys:
        raise ValueError("at least one component key is required")
    if len(set(component_keys)) != len(component_keys) or total_key in component_keys:
        raise ValueError("metric keys must be unique")
    required = {total_key, *component_keys}
    if set(metrics) != required:
        raise ValueError("metrics must contain exactly the total and components")
    result = {}
    for key, record in metrics.items():
        if not isinstance(record, dict) or record.get("status") not in ALLOWED_STATES:
            raise ValueError("invalid metric state")
        status, value = record["status"], record.get("value")
        if status == "available":
            if type(value) is not int or value < 0:
                raise ValueError("available aggregate must be a non-negative integer")
        elif value is not None:
            raise ValueError("non-available aggregate must not expose a value")
        result[key] = dict(record)
    if any(result[key]["status"] in {"suppressed_small_cohort", "suppressed_complementary"} for key in component_keys):
        if result[total_key]["status"] == "available":
            result[total_key] = {"status": "suppressed_complementary", "value": None}
    return result
