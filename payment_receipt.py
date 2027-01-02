"""Deterministic, offline receipt projection for synthetic captured payments.

This module formats a receipt only; it does not create a transaction, assert
settlement, or contact a customer or payment provider.
"""
from dataclasses import dataclass
from datetime import datetime


class ReceiptError(ValueError):
    pass


@dataclass(frozen=True)
class ReceiptLine:
    description: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self):
        if not isinstance(self.description, str) or not self.description.strip():
            raise ReceiptError("description is required")
        if type(self.quantity) is not int or self.quantity <= 0:
            raise ReceiptError("quantity must be a positive integer")
        if type(self.unit_price_cents) is not int or self.unit_price_cents < 0:
            raise ReceiptError("unit_price_cents must be a non-negative integer")

    @property
    def total_cents(self):
        return self.quantity * self.unit_price_cents


@dataclass(frozen=True)
class Receipt:
    receipt_id: str
    venue_id: str
    payment_id: str
    issued_at: str
    lines: tuple[ReceiptLine, ...]
    tip_cents: int = 0

    def __post_init__(self):
        for field in ("receipt_id", "venue_id", "payment_id", "issued_at"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ReceiptError(f"{field} is required")
        try:
            parsed = datetime.fromisoformat(self.issued_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ReceiptError("issued_at must be an ISO-8601 timestamp") from exc
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ReceiptError("issued_at must include a timezone")
        if not isinstance(self.lines, tuple) or not self.lines:
            raise ReceiptError("at least one receipt line is required")
        if any(not isinstance(line, ReceiptLine) for line in self.lines):
            raise ReceiptError("lines must contain ReceiptLine values")
        if type(self.tip_cents) is not int or self.tip_cents < 0:
            raise ReceiptError("tip_cents must be a non-negative integer")

    @property
    def subtotal_cents(self):
        return sum(line.total_cents for line in self.lines)

    @property
    def total_cents(self):
        return self.subtotal_cents + self.tip_cents


def format_eur(cents: int) -> str:
    if type(cents) is not int or cents < 0:
        raise ReceiptError("EUR amount must be non-negative integer cents")
    return f"€{cents // 100}.{cents % 100:02d}"


def render_receipt(receipt: Receipt) -> str:
    """Return a plain-text, venue-scoped receipt projection with explicit mock status."""
    if not isinstance(receipt, Receipt):
        raise ReceiptError("receipt is required")
    rows = [
        "HORECA — SIMULATED RECEIPT (NOT PROOF OF PAYMENT)",
        f"Receipt: {receipt.receipt_id}",
        f"Venue: {receipt.venue_id}",
        f"Payment reference: {receipt.payment_id}",
        f"Issued: {receipt.issued_at}",
        "",
    ]
    for line in receipt.lines:
        rows.append(
            f"{line.quantity} x {line.description} "
            f"@ {format_eur(line.unit_price_cents)} = {format_eur(line.total_cents)}"
        )
    rows.extend([
        "",
        f"Subtotal: {format_eur(receipt.subtotal_cents)}",
        f"Tip: {format_eur(receipt.tip_cents)}",
        f"Total (including tip): {format_eur(receipt.total_cents)}",
        "",
        "Offline synthetic record only. No funds were collected.",
    ])
    return "\n".join(rows) + "\n"
