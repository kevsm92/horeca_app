import unittest
from types import SimpleNamespace
from employee_shift_swap_read import employee_shift_swap_read

NOW = "2026-12-28T00:00:00+00:00"
PRINCIPAL = SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id="worker-a")
OWN_OUT = {"id":"offer-1", "venue_id":"venue-a", "shift_id":"shift-1", "offered_by_staff_id":"worker-a", "recipient_staff_id":"worker-b", "status":"pending_recipient", "roster_revision":4, "created_at_utc":"2026-12-27T12:00:00Z"}
OWN_IN = {"id":"offer-2", "venue_id":"venue-a", "shift_id":"shift-2", "offered_by_staff_id":"worker-c", "recipient_staff_id":"worker-a", "status":"pending_manager", "roster_revision":5, "created_at_utc":"2026-12-28T00:00:00+00:00"}
OTHER = {**OWN_OUT, "id":"offer-3", "offered_by_staff_id":"worker-x", "recipient_staff_id":"worker-y"}
FOREIGN = {**OWN_OUT, "id":"offer-4", "venue_id":"venue-b"}


def read(**kwargs):
    args = dict(principal=PRINCIPAL, offers=[OWN_OUT, OWN_IN, OTHER, FOREIGN], generated_at=NOW)
    args.update(kwargs)
    return employee_shift_swap_read(**args)


class EmployeeShiftSwapReadTests(unittest.TestCase):
    def test_reads_only_own_incoming_and_outgoing(self):
        result = read()
        self.assertEqual(result["count"], 2)
        self.assertEqual([x["direction"] for x in result["offers"]], ["incoming", "outgoing"])
        self.assertEqual(result["data_scope"], "own_incoming_and_outgoing_shift_swap_offers")

    def test_never_exposes_counterparty_identity_or_foreign_venue(self):
        rendered = str(read())
        for secret in ("worker-b", "worker-c", "worker-x", "venue-b"):
            self.assertNotIn(secret, rendered)

    def test_sorts_newest_first_and_does_not_mutate_records(self):
        before = dict(OWN_OUT)
        result = read()
        self.assertEqual(result["offers"][0]["offer_id"], "offer-2")
        self.assertEqual(OWN_OUT, before)

    def test_terminal_statuses_remain_visible_as_history(self):
        terminal = {**OWN_OUT, "status":"recipient_retracted"}
        result = read(offers=[terminal])
        self.assertEqual(result["offers"][0]["status"], "recipient_retracted")

    def test_requires_authenticated_trusted_identity(self):
        for principal in (
            SimpleNamespace(authenticated=False, venue_id="venue-a", staff_id="worker-a"),
            SimpleNamespace(authenticated=True, venue_id="", staff_id="worker-a"),
            SimpleNamespace(authenticated=True, venue_id="venue-a", staff_id=None),
        ):
            with self.assertRaises(PermissionError):
                read(principal=principal)

    def test_rejects_bad_limits_and_non_sequence(self):
        for limit in (True, 0, 101):
            with self.assertRaises(ValueError):
                read(limit=limit)
        with self.assertRaises(ValueError):
            read(offers=None)

    def test_rejects_duplicate_or_malformed_owned_records(self):
        with self.assertRaises(ValueError):
            read(offers=[OWN_OUT, OWN_OUT])
        with self.assertRaises(ValueError):
            read(offers=[{**OWN_OUT, "shift_id":""}])
        with self.assertRaises(ValueError):
            read(offers=[{**OWN_OUT, "roster_revision":True}])

    def test_rejects_unknown_status_and_naive_or_future_timestamps(self):
        for record in (
            {**OWN_OUT, "status":"approved"},
            {**OWN_OUT, "created_at_utc":"2026-12-27T12:00:00"},
            {**OWN_OUT, "created_at_utc":"2026-12-29T12:00:00Z"},
        ):
            with self.assertRaises(ValueError):
                read(offers=[record])

    def test_empty_inbox_is_explicit_and_never_mutates_roster(self):
        result = read(offers=[])
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["offers"], [])
        self.assertFalse(result["roster_mutated"])
        self.assertFalse(result["notifications_sent"])


if __name__ == "__main__":
    unittest.main()
