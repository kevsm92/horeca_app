"""Read-only, venue-scoped inbox projection for shift handovers."""
from staff_handover_store import _principal


def list_handover_inbox(db, *, principal, limit=50):
    """List pending/acknowledged handovers for a manager or the named recipient.

    Staff receive only handovers addressed to themselves; managers see the
    venue's records. This projection never treats acknowledgement as task
    completion or physical-check evidence.
    """
    venue, staff = _principal(principal)
    role = getattr(principal, "role", None)
    if role not in ("manager", "owner", "staff"):
        raise PermissionError("manager or staff role required")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")

    sql = """SELECT h.handover_id, h.station_id, h.outgoing_staff_id,
                    h.incoming_staff_id, h.outgoing_shift_id, h.incoming_shift_id,
                    h.pending_task_ids_json, h.created_at, a.acknowledged_at
             FROM staff_handovers h
             LEFT JOIN staff_handover_acknowledgements a
               ON a.venue_id=h.venue_id AND a.handover_id=h.handover_id
             WHERE h.venue_id=?"""
    params = [venue]
    if role == "staff":
        sql += " AND h.incoming_staff_id=?"
        params.append(staff)
    sql += " ORDER BY h.created_at DESC, h.handover_id DESC LIMIT ?"
    params.append(limit)
    rows = db.execute(sql, params).fetchall()
    import json
    return tuple({
        "handover_id": row[0],
        "station_id": row[1],
        "outgoing_staff_id": row[2],
        "incoming_staff_id": row[3],
        "outgoing_shift_id": row[4],
        "incoming_shift_id": row[5],
        "pending_task_ids": tuple(json.loads(row[6])),
        "created_at": row[7],
        "status": "acknowledged" if row[8] is not None else "pending",
        "acknowledged_at": row[8],
    } for row in rows)
