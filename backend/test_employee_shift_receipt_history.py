import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from employee_shift_receipt_history import employee_shift_receipt_history


UTC = timezone.utc
NOW = datetime(2027, 1, 2, 12, tzinfo=UTC)
PRINCIPAL = SimpleNamespace(authenticated=True, membership_active=True,
                            venue_id="venue-a", staff_id="staff-a")
OWN = {"acknowledgement_id":"ack-a", "venue_id":"venue-a", "staff_id":"staff-a",
       "shift_id":"shift-a", "publication_revision":3,
       "acknowledged_at":NOW-timedelta(hours=1),
       "meaning":"receipt_only_not_shift_acceptance"}
OTHER_EMPLOYEE = {**OWN, "acknowledgement_id":"ack-b", "staff_id":"staff-b"}
OTHER_VENUE = {**OWN, "acknowledgement_id":"ack-c", "venue_id":"venue-b"}


def read(**overrides):
    args = dict(principal=PRINCIPAL, acknowledgements=[OWN, OTHER_EMPLOYEE, OTHER_VENUE],
                start_at=NOW-timedelta(days=7), end_at=NOW+timedelta(days=1),
                generated_at=NOW)
    args.update(overrides)
    return employee_shift_receipt_history(**args)


class EmployeeShiftReceiptHistoryTests(unittest.TestCase):
    def test_returns_only_own_receipt_and_exact_revision_semantics(self):
        result = read()
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["receipts"][0]["shift_id"], "shift-a")
        self.assertEqual(result["receipts"][0]["publication_revision"], 3)
        self.assertEqual(result["receipts"][0]["meaning"],
                         "receipt_only_not_shift_acceptance")
        self.assertEqual(result["data_scope"], "own_shift_receipt_history_only")

    def test_does_not_disclose_other_employee_or_venue(self):
        result = read()
        self.assertNotIn("staff-b", str(result))
        self.assertNotIn("venue-b", str(result))
        self.assertNotIn("staff_id", result["receipts"][0])
        self.assertNotIn("venue_id", result["receipts"][0])

    def test_newest_first_with_stable_identifier_tie_break(self):
        same_time = {**OWN, "acknowledgement_id":"ack-z"}
        result = read(acknowledgements=[OWN, same_time])
        self.assertEqual([x["acknowledgement_id"] for x in result["receipts"]],
                         ["ack-z", "ack-a"])

    def test_revision_receipts_remain_distinct(self):
        newer = {**OWN, "acknowledgement_id":"ack-new", "publication_revision":4}
        result = read(acknowledgements=[OWN, newer])
        self.assertEqual({x["publication_revision"] for x in result["receipts"]}, {3, 4})

    def test_empty_history_is_explicit(self):
        result = read(acknowledgements=[OTHER_EMPLOYEE, OTHER_VENUE])
        self.assertEqual(result["receipts"], [])
        self.assertEqual(result["count"], 0)
        self.assertFalse(result["has_more"])

    def test_window_limit_and_has_more(self):
        receipts = [{**OWN, "acknowledgement_id":f"ack-{i}",
                     "acknowledged_at":NOW-timedelta(minutes=i)} for i in range(3)]
        result = read(acknowledgements=receipts, limit=2)
        self.assertEqual(result["count"], 2)
        self.assertTrue(result["has_more"])
        with self.assertRaises(ValueError):
            read(limit=True)
        with self.assertRaises(ValueError):
            read(end_at=NOW+timedelta(days=94))

    def test_rejects_unauthenticated_or_inactive_principal(self):
        for principal in (
            SimpleNamespace(authenticated=False, membership_active=True,
                            venue_id="venue-a", staff_id="staff-a"),
            SimpleNamespace(authenticated=True, membership_active=False,
                            venue_id="venue-a", staff_id="staff-a"),
        ):
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_rejects_duplicate_or_malformed_own_receipts(self):
        with self.assertRaises(ValueError):
            read(acknowledgements=[OWN, OWN])
        with self.assertRaises(ValueError):
            read(acknowledgements=[{**OWN, "publication_revision":True}])
        with self.assertRaises(ValueError):
            read(acknowledgements=[{**OWN, "meaning":"attendance"}])

    def test_rejects_naive_timestamps(self):
        with self.assertRaises(ValueError):
            read(start_at=datetime(2027, 1, 2, 12))
        with self.assertRaises(ValueError):
            read(acknowledgements=[{**OWN, "acknowledged_at":datetime(2027, 1, 2, 11)}])

    def test_projection_does_not_mutate_source_records(self):
        before = dict(OWN)
        read()
        self.assertEqual(OWN, before)


if __name__ == "__main__":
    unittest.main()
