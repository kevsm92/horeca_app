"""Offline-only payment lifecycle simulator; never contacts a payment provider."""
from dataclasses import dataclass
from enum import Enum
from threading import RLock


class PaymentState(str, Enum):
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    REFUNDED = "refunded"


class PaymentError(ValueError):
    pass


@dataclass(frozen=True)
class Payment:
    payment_id: str
    venue_id: str
    amount_cents: int
    currency: str
    state: PaymentState
    refunded_cents: int = 0


class OfflinePaymentSimulator:
    """Deterministic in-memory adapter for synthetic tests and demos only."""
    def __init__(self):
        self._lock = RLock()
        self._payments = {}
        self._idempotency = {}
        self._refund_idempotency = {}
        self._sequence = 0

    def authorize(self, *, venue_id: str, amount_cents: int, currency: str = "EUR", idempotency_key: str) -> Payment:
        if not venue_id or not idempotency_key:
            raise PaymentError("venue_id and idempotency_key are required")
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, int) or amount_cents <= 0:
            raise PaymentError("amount_cents must be a positive integer")
        if currency != "EUR":
            raise PaymentError("only EUR is supported by this prototype")
        fingerprint = (venue_id, amount_cents, currency)
        with self._lock:
            previous = self._idempotency.get(idempotency_key)
            if previous:
                old_fingerprint, payment_id = previous
                if old_fingerprint != fingerprint:
                    raise PaymentError("idempotency key reused with different request")
                return self._payments[payment_id]
            self._sequence += 1
            payment_id = f"mock-pay-{self._sequence:06d}"
            payment = Payment(payment_id, venue_id, amount_cents, currency, PaymentState.AUTHORIZED)
            self._payments[payment_id] = payment
            self._idempotency[idempotency_key] = (fingerprint, payment_id)
            return payment

    def capture(self, *, payment_id: str, venue_id: str) -> Payment:
        return self._transition(payment_id, venue_id, PaymentState.AUTHORIZED, PaymentState.CAPTURED)

    def refund(self, *, payment_id: str, venue_id: str, amount_cents: int, idempotency_key: str) -> Payment:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip():
            raise PaymentError("refund idempotency_key is required")
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, int) or amount_cents <= 0:
            raise PaymentError("refund amount must be a positive integer")
        with self._lock:
            payment = self._owned(payment_id, venue_id)
            operation_key = (venue_id, payment_id, idempotency_key)
            fingerprint = (amount_cents,)
            previous = self._refund_idempotency.get(operation_key)
            if previous is not None:
                old_fingerprint, result = previous
                if old_fingerprint != fingerprint:
                    raise PaymentError("refund idempotency key reused with different request")
                return result
            if payment.state not in (PaymentState.CAPTURED, PaymentState.REFUNDED):
                raise PaymentError("only captured payments can be refunded")
            total = payment.refunded_cents + amount_cents
            if total > payment.amount_cents:
                raise PaymentError("refund exceeds captured amount")
            state = PaymentState.REFUNDED if total == payment.amount_cents else PaymentState.CAPTURED
            updated = Payment(payment.payment_id, payment.venue_id, payment.amount_cents, payment.currency, state, total)
            self._payments[payment_id] = updated
            self._refund_idempotency[operation_key] = (fingerprint, updated)
            return updated

    def _transition(self, payment_id, venue_id, expected, target):
        with self._lock:
            payment = self._owned(payment_id, venue_id)
            if payment.state != expected:
                raise PaymentError(f"cannot transition {payment.state.value} to {target.value}")
            updated = Payment(payment.payment_id, payment.venue_id, payment.amount_cents, payment.currency, target, payment.refunded_cents)
            self._payments[payment_id] = updated
            return updated

    def _owned(self, payment_id, venue_id):
        payment = self._payments.get(payment_id)
        if payment is None or payment.venue_id != venue_id:
            raise PaymentError("payment not found")
        return payment
