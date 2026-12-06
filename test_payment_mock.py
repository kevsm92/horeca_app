import unittest

from payment_mock import OfflinePaymentSimulator, PaymentError, PaymentState


class OfflinePaymentTests(unittest.TestCase):
    def setUp(self):
        self.adapter = OfflinePaymentSimulator()

    def test_authorize_is_idempotent(self):
        a = self.adapter.authorize(venue_id="venue-a", amount_cents=1250, idempotency_key="req-1")
        b = self.adapter.authorize(venue_id="venue-a", amount_cents=1250, idempotency_key="req-1")
        self.assertEqual(a, b)
        self.assertEqual(a.state, PaymentState.AUTHORIZED)

    def test_idempotency_payload_conflict_rejected(self):
        self.adapter.authorize(venue_id="venue-a", amount_cents=1250, idempotency_key="req-1")
        with self.assertRaises(PaymentError):
            self.adapter.authorize(venue_id="venue-a", amount_cents=1300, idempotency_key="req-1")

    def test_capture_then_partial_and_full_refund(self):
        p = self.adapter.authorize(venue_id="venue-a", amount_cents=1000, idempotency_key="req-1")
        p = self.adapter.capture(payment_id=p.payment_id, venue_id="venue-a")
        self.assertEqual(p.state, PaymentState.CAPTURED)
        p = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=400)
        self.assertEqual((p.state, p.refunded_cents), (PaymentState.CAPTURED, 400))
        p = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=600)
        self.assertEqual((p.state, p.refunded_cents), (PaymentState.REFUNDED, 1000))

    def test_refund_overpayment_rejected(self):
        p = self.adapter.authorize(venue_id="venue-a", amount_cents=100, idempotency_key="r")
        self.adapter.capture(payment_id=p.payment_id, venue_id="venue-a")
        with self.assertRaises(PaymentError):
            self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=101)

    def test_cross_venue_access_rejected(self):
        p = self.adapter.authorize(venue_id="venue-a", amount_cents=100, idempotency_key="r")
        with self.assertRaises(PaymentError):
            self.adapter.capture(payment_id=p.payment_id, venue_id="venue-b")

    def test_invalid_money_and_illegal_transition_rejected(self):
        with self.assertRaises(PaymentError):
            self.adapter.authorize(venue_id="v", amount_cents=True, idempotency_key="x")
        p = self.adapter.authorize(venue_id="v", amount_cents=100, idempotency_key="y")
        with self.assertRaises(PaymentError):
            self.adapter.refund(payment_id=p.payment_id, venue_id="v", amount_cents=10)


if __name__ == "__main__":
    unittest.main()
