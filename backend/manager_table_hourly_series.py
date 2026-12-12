"""Offline manager-only hourly table occupancy; no HTTP or live-data claims."""
from datetime import datetime, timedelta, timezone

def table_occupancy_hourly_series(*, principal, observations, start, end):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authentication required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    for bound in (start, end):
        if not isinstance(bound, datetime) or bound.tzinfo is None or bound.utcoffset() is None:
            raise ValueError("aware bounds required")
    first, last = start.astimezone(timezone.utc), end.astimezone(timezone.utc)
    if any((first.minute, first.second, first.microsecond, last.minute, last.second, last.microsecond)):
        raise ValueError("UTC hour-aligned bounds required")
    count = int((last - first).total_seconds() // 3600)
    if not 1 <= count <= 168 or first + timedelta(hours=count) != last:
        raise ValueError("range must be 1..168 whole hours")
    hours = [{"hour_start_utc": (first + timedelta(hours=i)).isoformat(), "occupied_tables": None,
              "seated_guests": None, "observed_tables": None} for i in range(count)]
    if observations is not None:
        by_hour = [dict() for _ in range(count)]
        seen = set()
        for row in observations:
            if not isinstance(row, dict) or row.get("venue_id") != venue:
                continue
            table_id, stamp = row.get("table_id"), row.get("observed_at")
            capacity, guests = row.get("capacity"), row.get("seated_guests")
            if not isinstance(table_id, str) or not table_id.strip():
                raise ValueError("invalid table id")
            if not isinstance(stamp, datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
                raise ValueError("aware observation required")
            if type(capacity) is not int or not 1 <= capacity <= 100 or type(guests) is not int or not 0 <= guests <= capacity:
                raise ValueError("invalid physical occupancy")
            if type(row.get("occupied")) is not bool or row["occupied"] != (guests > 0):
                raise ValueError("occupancy mismatch")
            stamp = stamp.astimezone(timezone.utc)
            if not first <= stamp < last:
                continue
            idx = int((stamp - first).total_seconds() // 3600)
            key = (idx, table_id, stamp)
            if key in seen:
                raise ValueError("duplicate table observation")
            seen.add(key)
            prior = by_hour[idx].get(table_id)
            if prior is None or stamp > prior[0]:
                by_hour[idx][table_id] = (stamp, guests)
        for hour, table_rows in zip(hours, by_hour):
            if table_rows:
                hour["observed_tables"] = len(table_rows)
                hour["occupied_tables"] = sum(guests > 0 for _, guests in table_rows.values())
                hour["seated_guests"] = sum(guests for _, guests in table_rows.values())
    return {"venue_id": venue, "source": "trusted_table_observations" if observations is not None else "not_connected",
            "status": "available" if observations is not None else "unavailable", "is_live": False,
            "coverage": "observed_tables_only_not_full_inventory", "hours": hours}
