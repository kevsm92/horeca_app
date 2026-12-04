"""Pure table-detail projection over already-authorized, coherent source rows.

The storage/API boundary must resolve venue membership and a single snapshot
before calling this function. Missing order integration is never represented
as an empty order list or a zero subtotal.
"""
from datetime import datetime
from table_session_order_summary import summarize_session_orders


def _has_explicit_utc_offset(value):
    """Require a parseable ISO-8601 timestamp carrying an explicit UTC offset."""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def project_table_session_detail(table, session, order_lines, orders_available=True):
    if not isinstance(table, dict) or not isinstance(session, dict):
        raise ValueError("table and active session are required")
    required_table = ("table_id", "venue_id", "label", "seat_capacity")
    required_session = ("session_id", "venue_id", "table_id", "guest_count", "started_at", "revision")
    if any(key not in table for key in required_table):
        raise ValueError("table is missing required fields")
    if any(key not in session for key in required_session):
        raise ValueError("session is missing required fields")
    if not all(isinstance(table[k], str) and table[k].strip()
               for k in ("table_id", "venue_id", "label")):
        raise ValueError("table identity fields must be nonempty strings")
    if session["venue_id"] != table["venue_id"] or session["table_id"] != table["table_id"]:
        raise ValueError("session does not belong to this venue table")
    capacity, guests, revision = table["seat_capacity"], session["guest_count"], session["revision"]
    if type(capacity) is not int or capacity < 1:
        raise ValueError("seat_capacity must be a positive integer")
    if type(guests) is not int or not 1 <= guests <= capacity:
        raise ValueError("guest_count must be within physical seat capacity")
    if type(revision) is not int or revision < 0:
        raise ValueError("revision must be a nonnegative integer")
    if not isinstance(session["session_id"], str) or not session["session_id"].strip():
        raise ValueError("session_id required")
    if not _has_explicit_utc_offset(session["started_at"]):
        raise ValueError("started_at must be a valid ISO-8601 timestamp with an explicit UTC offset")
    if type(orders_available) is not bool:
        raise ValueError("orders_available must be boolean")
    if not orders_available:
        if order_lines not in (None,):
            raise ValueError("unavailable order source must not supply substitute rows")
        orders = {"status": "unavailable", "items": None, "subtotal_cents": None}
    else:
        summary = summarize_session_orders(session["session_id"], order_lines)
        orders = {"status": "available", "items": summary["items"],
                  "subtotal_cents": summary["total_cents"]}
    return {
        "table": {"id": table["table_id"], "label": table["label"],
                  "seat_capacity": capacity},
        "occupancy": {"status": "occupied", "session_id": session["session_id"],
                      "guest_count": guests, "started_at": session["started_at"]},
        "orders": orders,
        "revision": revision,
    }
