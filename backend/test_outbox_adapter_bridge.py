import unittest

from offline_adapter import AdapterResult, OfflineFakeAdapter, VenueScopeError
from outbox_adapter_bridge import dispatch_outbox_record


def record(**overrides):
    value = {
        "event_id": "synthetic-event-1",
        "venue_id": "synthetic-venue-a",
        "event_type": "operational.check_due.v1",
        "event_version": 1,
        "aggregate_id": "synthetic-check-1",
        "aggregate_revision": 2,
        "payload_json": '{"check_id":"synthetic-check-1","sop_revision_id":"synthetic-r2"}',
        "created_at_utc": "2026-12-08T11:00:00+00:00",
    }
    value.update(overrides)
    return value


class OutboxAdapterBridgeTests(unittest.TestCase):
    def setUp(self):
        self.adapter = OfflineFakeAdapter(
            venue_id="synthetic-venue-a",
            supported_operations=frozenset({"operational.check_due.v1"}),
        )

    def dispatch(self, item=None):
        return dispatch_outbox_record(
            self.adapter, item or record(),
            authorized_venue_id="synthetic-venue-a",
        )

    def test_allowlisted_record_is_captured_idempotently(self):
        expected = AdapterResult("accepted", "CAPTURED_IN_LOCAL_SINK")
        self.assertEqual(self.dispatch(), expected)
        self.assertEqual(self.dispatch(), expected)
        self.assertEqual(self.adapter.captured_count, 1)

    def test_trusted_venue_mismatch_is_rejected(self):
        with self.assertRaises(VenueScopeError):
            self.dispatch(record(venue_id="synthetic-venue-b"))
        self.assertEqual(self.adapter.captured_count, 0)

    def test_unknown_event_type_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "not enabled"):
            self.dispatch(record(event_type="staff.punch.created.v1"))
        self.assertEqual(self.adapter.captured_count, 0)

    def test_unknown_schema_version_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "schema"):
            self.dispatch(record(event_version=2))
        self.assertEqual(self.adapter.captured_count, 0)

    def test_malformed_payload_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "valid JSON"):
            self.dispatch(record(payload_json="{"))
        self.assertEqual(self.adapter.captured_count, 0)

    def test_incomplete_record_fails_closed(self):
        item = record()
        del item["event_id"]
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.dispatch(item)
        self.assertEqual(self.adapter.captured_count, 0)


if __name__ == "__main__":
    unittest.main()
