"""Pure table-session order summary; callers supply tenant-scoped verified order rows.

Money is represented exclusively as signed SQLite INTEGER EUR cents. The storage
adapter must scope by venue and seating session before invoking this projection.
"""
from collections import OrderedDict

COUNTED_ORDER_STATES = frozenset({"accepted", "in_progress", "ready", "served"})
MAX_SQLITE_INTEGER = (1 << 63) - 1


def _checked_add(left, right, field):
    result = left + right
    if result > MAX_SQLITE_INTEGER:
        raise ValueError(f"{field} exceeds signed SQLite INTEGER range")
    return result


def summarize_session_orders(session_id, order_lines):
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id required")
    grouped, seen = OrderedDict(), set()
    for line in order_lines:
        if not isinstance(line, dict):
            raise ValueError("each order line must be a mapping")
        required = ("line_id", "session_id", "item_name", "quantity", "unit_price_cents", "order_state", "verified")
        if any(key not in line for key in required):
            raise ValueError("order line is missing required fields")
        if line["session_id"] != session_id:
            raise ValueError("order line belongs to a different seating session")
        if line["verified"] is not True:
            raise ValueError("unverified order line cannot appear on a table bill")
        line_id = line["line_id"]
        if not isinstance(line_id, str) or not line_id.strip() or line_id in seen:
            raise ValueError("line_id must be nonempty and unique")
        seen.add(line_id)
        name = line["item_name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("item_name required")
        qty, price = line["quantity"], line["unit_price_cents"]
        if type(qty) is not int or qty < 1:
            raise ValueError("quantity must be a positive integer")
        if type(price) is not int or price < 0 or price > MAX_SQLITE_INTEGER:
            raise ValueError("unit_price_cents must fit a nonnegative SQLite INTEGER")
        state = line["order_state"]
        if state not in COUNTED_ORDER_STATES and state not in {"voided", "cancelled"}:
            raise ValueError("unknown order state")
        if state in {"voided", "cancelled"}:
            continue
        line_total = qty * price
        if line_total > MAX_SQLITE_INTEGER:
            raise ValueError("line total exceeds signed SQLite INTEGER range")
        row = grouped.setdefault(name, {"item_name": name, "quantity": 0, "line_total_cents": 0})
        row["quantity"] = _checked_add(row["quantity"], qty, "aggregated quantity")
        row["line_total_cents"] = _checked_add(row["line_total_cents"], line_total, "item total")
    items = list(grouped.values())
    total = 0
    for item in items:
        total = _checked_add(total, item["line_total_cents"], "session total")
    return {"session_id": session_id, "items": items, "total_cents": total}
