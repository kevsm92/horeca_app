import unittest
from datetime import datetime, timedelta, timezone
from staff_invitation_expiry import propose_expiry


class InvitationExpiryTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 11, 12, tzinfo=timezone.utc)
        self.expiry = self.now - timedelta(seconds=1)

    def test_expired_pending_invitation_proposes_revisioned_terminal_transition(self):
        proposal = propose_expiry(status="pending", expires_at=self.expiry,
                                  now=self.now, revision=3, expected_revision=3)
        self.assertEqual(proposal, {
            "status": "expired",
            "expired_at_utc": "2026-12-11T12:00:00+00:00",
            "revision": 4,
        })

    def test_not_yet_expired_and_terminal_states_are_noops(self):
        for status in ("consumed", "revoked", "expired"):
            self.assertIsNone(propose_expiry(status=status, expires_at=self.now,
                                             now=self.now, revision=1,
                                             expected_revision=1))
        self.assertIsNone(propose_expiry(status="pending",
                                         expires_at=self.now + timedelta(seconds=1),
                                         now=self.now, revision=1,
                                         expected_revision=1))

    def test_expiry_boundary_is_expired(self):
        self.assertEqual(propose_expiry(status="pending", expires_at=self.now,
                                        now=self.now, revision=1,
                                        expected_revision=1)["status"], "expired")

    def test_revision_conflict_and_naive_time_fail_closed(self):
        with self.assertRaises(ValueError):
            propose_expiry(status="pending", expires_at=self.expiry, now=self.now,
                           revision=2, expected_revision=1)
        with self.assertRaises(ValueError):
            propose_expiry(status="pending", expires_at=datetime(2026, 12, 11),
                           now=self.now, revision=1, expected_revision=1)


if __name__ == "__main__":
    unittest.main()
