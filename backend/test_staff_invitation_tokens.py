import unittest
from datetime import datetime, timedelta, timezone
from staff_invitation_tokens import (
    issue_invitation_token, token_digest, invitation_token_matches,
    is_pending_invitation_claimable,
)


class StaffInvitationTokenTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 10, 17, tzinfo=timezone.utc)

    def test_issue_returns_opaque_token_and_only_digest_for_storage(self):
        issued = issue_invitation_token(issued_at=self.now, ttl=timedelta(hours=2))
        self.assertEqual(len(issued["token_digest"]), 64)
        self.assertEqual(token_digest(issued["token"]), issued["token_digest"])
        self.assertEqual(issued["expires_at_utc"], "2026-12-10T19:00:00+00:00")
        self.assertNotEqual(issued["token"], issued["token_digest"])

    def test_tokens_are_unpredictable_and_distinct(self):
        first = issue_invitation_token(issued_at=self.now, ttl=timedelta(hours=1))
        second = issue_invitation_token(issued_at=self.now, ttl=timedelta(hours=1))
        self.assertNotEqual(first["token"], second["token"])
        self.assertNotEqual(first["token_digest"], second["token_digest"])

    def test_match_is_exact_and_malformed_inputs_fail_closed(self):
        issued = issue_invitation_token(issued_at=self.now, ttl=timedelta(hours=1))
        self.assertTrue(invitation_token_matches(
            candidate=issued["token"], stored_digest=issued["token_digest"]))
        self.assertFalse(invitation_token_matches(
            candidate=issued["token"] + "x", stored_digest=issued["token_digest"]))
        self.assertFalse(invitation_token_matches(candidate=None, stored_digest="bad"))
        self.assertFalse(invitation_token_matches(candidate="x", stored_digest="z" * 64))

    def test_pending_expiry_boundary_and_terminal_states(self):
        expiry = self.now + timedelta(hours=1)
        self.assertTrue(is_pending_invitation_claimable(
            status="pending", expires_at=expiry, now=self.now))
        self.assertFalse(is_pending_invitation_claimable(
            status="pending", expires_at=expiry, now=expiry))
        for status in ("consumed", "revoked", "expired"):
            self.assertFalse(is_pending_invitation_claimable(
                status=status, expires_at=expiry, now=self.now))

    def test_invalid_ttl_and_naive_times_rejected(self):
        for ttl in (timedelta(0), timedelta(days=8), "1h"):
            with self.assertRaises(ValueError):
                issue_invitation_token(issued_at=self.now, ttl=ttl)
        with self.assertRaises(ValueError):
            issue_invitation_token(
                issued_at=datetime(2026, 12, 10), ttl=timedelta(hours=1))
        with self.assertRaises(ValueError):
            is_pending_invitation_claimable(
                status="pending", expires_at=self.now, now=datetime(2026, 12, 10))


if __name__ == "__main__":
    unittest.main()
