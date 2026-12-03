"""Pure table-session order summary; callers supply tenant-scoped verified order rows.

Money is represented exclusively as integer EUR cents. The storage adapter must
scope by venue and seating session before invoking this pure projection.
"""
from collections import OrderedDict

COUNTED_ORDER_STATES = frozenset({"accepted", "in_progress", "ready", "served"})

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
        if type(price) is not int or price < 0:
            raise ValueError("unit_price_cents must be a nonnegative integer")
        state = line["order_state"]
        if state not in COUNTED_ORDER_STATES and state not in {"voided", "cancelled"}:
            raise ValueError("unknown order state")
        if state in {"voided", "cancelled"}:
            continue
        row = grouped.setdefault(name, {"item_name": name, "quantity": 0, "line_total_cents": 0})
        row["quantity"] += qty
        row["line_total_cents"] += qty * price
    items = list(grouped.values())
    return {"session_id": session_id, "items": items, "total_cents": sum(x["line_total_cents"] for x in items)}
