"""Venue-scoped manager projection of fixed kiosk device health.

This is an offline read model only. It exposes device availability metadata,
never employee attendance, identity, location, camera, or behavioural data.
"""
from datetime import datetime, timezone


def manager_kiosk_health(*, db, principal, now, stale_after_seconds=300):
    if not getattr(principal, "authenticated", False):
        raise PermissionError("authentication required")
    if getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager authorization required")
    capabilities = getattr(principal, "capabilities", frozenset())
    if "kiosk.health.read" not in capabilities:
        raise PermissionError("kiosk health read capability required")
    venue_id = getattr(principal, "venue_id", None)
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise PermissionError("trusted venue required")
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("timezone-aware current timestamp required")
    if type(stale_after_seconds) is not int or stale_after_seconds <= 0:
        raise ValueError("stale_after_seconds must be a positive integer")

    instant = now.astimezone(timezone.utc)
    rows = db.execute(
        """SELECT d.device_id, d.enabled, h.received_at_utc,
                  h.client_version, h.health_state, h.diagnostic_code
           FROM kiosk_devices AS d
           LEFT JOIN kiosk_device_heartbeat AS h
             ON h.device_id=d.device_id AND h.venue_id=d.venue_id
           WHERE d.venue_id=?
           ORDER BY d.device_id""",
        (venue_id,),
    ).fetchall()
    devices = []
    for device_id, enabled, received_raw, version, health, diagnostic in rows:
        if not enabled:
            status = "disabled"
            received = None
            age = None
        elif received_raw is None:
            status = "never_reported"
            received = None
            age = None
        else:
            try:
                received_dt = datetime.fromisoformat(received_raw.replace("Z", "+00:00"))
            except (TypeError, ValueError):
                raise ValueError("invalid stored kiosk heartbeat timestamp") from None
            if received_dt.tzinfo is None or received_dt.utcoffset() is None:
                raise ValueError("stored kiosk heartbeat timestamp must be timezone-aware")
            received_dt = received_dt.astimezone(timezone.utc)
            received = received_dt.isoformat()
            age = max(0, int((instant - received_dt).total_seconds()))
            if age > stale_after_seconds:
                status = "stale"
            elif health == "degraded":
                status = "degraded"
            elif health == "healthy":
                status = "healthy"
            else:
                raise ValueError("invalid stored kiosk health state")
        devices.append({
            "device_id": device_id,
            "status": status,
            "last_received_at_utc": received,
            "age_seconds": age,
            "client_version": version if received is not None else None,
            "diagnostic_code": diagnostic if received is not None else None,
        })
    counts = {key: sum(item["status"] == key for item in devices)
              for key in ("healthy", "degraded", "stale", "never_reported", "disabled")}
    return {
        "venue_id": venue_id,
        "generated_at_utc": instant.isoformat(),
        "stale_after_seconds": stale_after_seconds,
        "devices": devices,
        "counts": counts,
        "employee_attendance_included": False,
    }
