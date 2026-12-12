import unittest

from offline_adapter import (
    AdapterResult, EventEnvelope, IdempotencyConflict, OfflineFakeAdapter,
    VenueScopeError,
)


def event(payload=None, venue="venue-a"):
    return EventEnvelope(
        "evt-1", "order.created", 1, venue, "2026-12-08T05:00:00Z",
        "order", "order-1", 1, payload or {"order_ref": "synthetic-1"}, "corr-1",
    )


class OfflineAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = OfflineFakeAdapter(
            venue_id="venue-a", supported_operations=frozenset({"capture_fixture"})
        )

    def test_supported_command_is_captured_once_and_repeat_is_stable(self):
        first = self.adapter.execute("capture_fixture", event(),
                                     idempotency_key="key-1", authorized_venue_id="venue-a")
        second = self.adapter.execute("capture_fixture", event(),
                                      idempotency_key="key-1", authorized_venue_id="venue-a")
        self.assertEqual(first, AdapterResult("accepted", "CAPTURED_IN_LOCAL_SINK"))
        self.assertEqual(first, second)
        self.assertEqual(self.adapter.captured_count, 1)

    def test_changed_payload_with_same_key_conflicts(self):
        self.adapter.execute("capture_fixture", event(),
                             idempotency_key="key-1", authorized_venue_id="venue-a")
        with self.assertRaises(IdempotencyConflict):
            self.adapter.execute("capture_fixture", event({"order_ref": "different"}),
                                 idempotency_key="key-1", authorized_venue_id="venue-a")
        self.assertEqual(self.adapter.captured_count, 1)

    def test_cross_venue_is_rejected(self):
        with self.assertRaises(VenueScopeError):
            self.adapter.execute("capture_fixture", event(venue="venue-b"),
                                 idempotency_key="key-1", authorized_venue_id="venue-a")

    def test_unsupported_operation_has_no_side_effect(self):
        result = self.adapter.execute("send_email", event(),
                                      idempotency_key="key-1", authorized_venue_id="venue-a")
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(self.adapter.captured_count, 0)

    def test_sensitive_payload_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "sensitive"):
            self.adapter.execute("capture_fixture", event({"token": "not-a-real-token"}),
                                 idempotency_key="key-1", authorized_venue_id="venue-a")
        self.assertEqual(self.adapter.captured_count, 0)

    def test_sensitive_fields_are_rejected_when_nested(self):
        with self.assertRaisesRegex(ValueError, "sensitive"):
            self.adapter.execute(
                "capture_fixture", event({"metadata": [{"nested": {"Authorization": "x"}}]}),
                idempotency_key="key-1", authorized_venue_id="venue-a",
            )
        self.assertEqual(self.adapter.captured_count, 0)

    def test_non_json_and_non_finite_payload_values_are_rejected(self):
        for payload in ({"amount": float("nan")}, {"amount": object()}):
            with self.subTest(payload=type(payload["amount"]).__name__):
                with self.assertRaisesRegex(ValueError, "payload"):
                    self.adapter.execute(
                        "capture_fixture", event(payload),
                        idempotency_key="key-1", authorized_venue_id="venue-a",
                    )
        self.assertEqual(self.adapter.captured_count, 0)

    def test_missing_idempotency_key_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "idempotency_key"):
            self.adapter.execute("capture_fixture", event(),
                                 idempotency_key=" ", authorized_venue_id="venue-a")


if __name__ == "__main__":
    unittest.main()
