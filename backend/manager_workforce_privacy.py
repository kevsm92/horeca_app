"""Privacy guard for small workforce cohorts in manager analytics.

This is suppression, not anonymisation or differential privacy. Apply only to
aggregated workforce trend views; never use it to block operational staffing.
"""
from copy import deepcopy


def suppress_small_workforce_cohorts(series, *, minimum_cohort=3):
    if isinstance(minimum_cohort, bool) or not isinstance(minimum_cohort, int) or minimum_cohort < 2:
        raise ValueError("minimum_cohort must be an integer >= 2")
    if not isinstance(series, list):
        raise ValueError("series must be a list")
    result = []
    for bucket in series:
        if not isinstance(bucket, dict):
            raise ValueError("each bucket must be an object")
        item = deepcopy(bucket)
        count = item.get("staff_count")
        if count is None:
            item["staff_count_status"] = "unavailable"
        elif isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("staff_count must be a non-negative integer or None")
        elif count < minimum_cohort:
            item["staff_count"] = None
            item["staff_count_status"] = "suppressed_small_cohort"
        else:
            item["staff_count_status"] = "available"
        result.append(item)
    return result
