import unittest
from concurrent.futures import ThreadPoolExecutor

from payment_mock import OfflinePaymentSimulator, PaymentError, PaymentState


class OfflinePaymentTests(unittest.TestCase):
    def setUp(self):
        self.adapter = OfflinePaymentSimulator()

    def captured(self, amount=1000):
        p = self.adapter.authorize(venue_id="venue-a", amount_cents=amount, idempotency_key="auth-1")
        return self.adapter.capture(payment_id=p.payment_id, venue_id="venue-a")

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
        p = self.captured()
        p = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=400, idempotency_key="refund-1")
        self.assertEqual((p.state, p.refunded_cents), (PaymentState.CAPTURED, 400))
        p = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=600, idempotency_key="refund-2")
        self.assertEqual((p.state, p.refunded_cents), (PaymentState.REFUNDED, 1000))

    def test_refund_exact_replay_returns_original_snapshot(self):
        p = self.captured()
        first = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=250, idempotency_key="refund-1")
        replay = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=250, idempotency_key="refund-1")
        self.assertEqual(replay, first)
        self.assertEqual(replay.refunded_cents, 250)

    def test_refund_key_payload_conflict_rejected(self):
        p = self.captured()
        self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=250, idempotency_key="refund-1")
        with self.assertRaises(PaymentError):
            self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=300, idempotency_key="refund-1")

    def test_distinct_refund_keys_allow_distinct_partial_refunds(self):
        p = self.captured()
        self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=250, idempotency_key="refund-1")
        result = self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=300, idempotency_key="refund-2")
        self.assertEqual(result.refunded_cents, 550)

    def test_refund_overpayment_rejected(self):
        p = self.captured(100)
        with self.assertRaises(PaymentError):
            self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=101, idempotency_key="refund-1")

    def test_cross_venue_access_and_replay_rejected(self):
        p = self.captured()
        self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=100, idempotency_key="same-key")
        with self.assertRaises(PaymentError):
            self.adapter.refund(payment_id=p.payment_id, venue_id="venue-b", amount_cents=100, idempotency_key="same-key")

    def test_invalid_money_and_illegal_transition_rejected(self):
        with self.assertRaises(PaymentError):
            self.adapter.authorize(venue_id="v", amount_cents=True, idempotency_key="x")
        p = self.adapter.authorize(venue_id="v", amount_cents=100, idempotency_key="y")
        with self.assertRaises(PaymentError):
            self.adapter.refund(payment_id=p.payment_id, venue_id="v", amount_cents=10, idempotency_key="r")

    def test_concurrent_duplicate_refunds_apply_once(self):
        p = self.captured()
        def refund():
            return self.adapter.refund(payment_id=p.payment_id, venue_id="venue-a", amount_cents=400, idempotency_key="same")
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: refund(), range(16)))
        self.assertTrue(all(result == results[0] for result in results))
        self.assertEqual(results[0].refunded_cents, 400)



    def test_concurrent_distinct_refunds_preserve_all_amounts(self):
        payment = self.captured(1600)

        def refund(index):
            return self.adapter.refund(
                payment_id=payment.payment_id,
                venue_id="venue-a",
                amount_cents=100,
                idempotency_key=f"refund-{index}",
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(refund, range(16)))

        self.assertEqual(len({result.refunded_cents for result in results}), 16)
        self.assertEqual(results[-1].refunded_cents, 1600)
        self.assertEqual(results[-1].state, PaymentState.REFUNDED)

if __name__ == "__main__":
    unittest.main()
