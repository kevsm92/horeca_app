"""Employee shift-swap inbox next-action hints. Read-only and non-authoritative."""

_ACTIONS = {
    ("incoming", "pending_recipient"): "respond_to_offer",
    ("outgoing", "pending_recipient"): "awaiting_recipient",
    ("incoming", "pending_manager"): "awaiting_manager_review",
    ("outgoing", "pending_manager"): "awaiting_manager_review",
    ("incoming", "manager_approved_pending_roster_change"): "awaiting_roster_update",
    ("outgoing", "manager_approved_pending_roster_change"): "awaiting_roster_update",
}
_TERMINAL = {"declined", "withdrawn", "recipient_retracted", "manager_rejected"}


def employee_shift_swap_next_action(*, direction, status):
    """Return a display hint; never authorizes or performs a workflow transition."""
    if direction not in ("incoming", "outgoing"):
        raise ValueError("direction must be incoming or outgoing")
    if status in _TERMINAL:
        return "none"
    if status not in {"pending_recipient", "pending_manager", "manager_approved_pending_roster_change"}:
        raise ValueError("unknown shift-swap status")
    return _ACTIONS[(direction, status)]
