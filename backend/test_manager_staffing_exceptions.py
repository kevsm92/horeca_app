import unittest
from types import SimpleNamespace
from manager_staffing_exceptions import staffing_exceptions


class StaffingExceptionTests(unittest.TestCase):
    def setUp(self):
        self.manager = SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-a")
        self.snapshot = {"venue_id": "fictional-a", "as_of": "2026-12-01T00:00:00+00:00",
                         "source": "trusted_kiosk_and_roster", "staff": [
            {"scheduled_now": True, "presence": "clocked_in"},
            {"scheduled_now": True, "presence": "clocked_out"},
            {"scheduled_now": True, "presence": "unknown"},
            {"scheduled_now": False, "presence": "clocked_in"}]}

    def test_counts_keep_unknown_separate(self):
        result = staffing_exceptions(principal=self.manager, snapshot=self.snapshot)
        self.assertEqual(result["counts"], {"scheduled_clocked_in": 1,
            "scheduled_clocked_out_review": 1, "scheduled_presence_unknown": 1,
            "unscheduled_clocked_in_review": 1})
        self.assertTrue(result["review_only"])
        self.assertFalse(result["automatic_sanctions"])

    def test_tenant_and_role_enforced(self):
        for principal in (SimpleNamespace(authenticated=True, role="staff", venue_id="fictional-a"),
                          SimpleNamespace(authenticated=True, role="manager", venue_id="fictional-b"),
                          SimpleNamespace(authenticated=False, role="manager", venue_id="fictional-a")):
            with self.assertRaises(PermissionError):
                staffing_exceptions(principal=principal, snapshot=self.snapshot)

    def test_untrusted_source_rejected(self):
        with self.assertRaises(ValueError):
            staffing_exceptions(principal=self.manager, snapshot={**self.snapshot, "source": "client"})

    def test_ambiguous_presence_rejected(self):
        with self.assertRaises(ValueError):
            staffing_exceptions(principal=self.manager, snapshot={
                **self.snapshot, "staff": [{"scheduled_now": True, "presence": None}]})


if __name__ == "__main__":
    unittest.main()
