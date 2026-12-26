import unittest
from datetime import date
from workforce_rules import (EvaluationStatus, ReviewStatus, RuleVersion,
    VenueClassification, WorkerScope, resolve_rules, validate_catalogue)


def rule(rule_id, start, end=None, status=ReviewStatus.APPROVED_FOR_ADVISORY,
         category="employee", sector="PC302"):
    return RuleVersion(rule_id, "BE", sector, category, "daily_rest", date.fromisoformat(start),
                       date.fromisoformat(end) if end else None, status,
                       "https://example.invalid/source", "synthetic-v1")


class WorkforceRuleTests(unittest.TestCase):
    def setUp(self):
        self.venue = VenueClassification("venue-demo", "BE", "PC302", True)
        self.worker = WorkerScope("employee")

    def test_half_open_effective_date_boundary(self):
        old = rule("old", "2026-01-01", "2026-06-01")
        new = rule("new", "2026-06-01")
        before = resolve_rules(venue=self.venue, worker=self.worker,
                               day=date(2026, 5, 31), rules=[old, new])
        on = resolve_rules(venue=self.venue, worker=self.worker,
                           day=date(2026, 6, 1), rules=[old, new])
        self.assertEqual(before.rule_ids, ("old",))
        self.assertEqual(on.rule_ids, ("new",))

    def test_unverified_or_missing_sector_fails_closed(self):
        venue = VenueClassification("venue-demo", "BE", "PC302", False)
        result = resolve_rules(venue=venue, worker=self.worker,
                               day=date(2026, 6, 1), rules=[])
        self.assertEqual(result.status, EvaluationStatus.BLOCKED_UNKNOWN_SCOPE)

    def test_worker_scope_mismatch_returns_no_rule(self):
        result = resolve_rules(venue=self.venue, worker=WorkerScope("student"),
                               day=date(2026, 6, 1), rules=[rule("employee", "2026-01-01")])
        self.assertEqual(result.rule_ids, ())

    def test_overlapping_intervals_rejected(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            validate_catalogue([rule("a", "2026-01-01", "2026-07-01"),
                                rule("b", "2026-06-30")])

    def test_nested_interval_does_not_hide_later_overlap(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            validate_catalogue([rule("wide", "2026-01-01", "2026-12-01"),
                                rule("nested", "2026-02-01", "2026-03-01"),
                                rule("later", "2026-04-01", "2027-01-01")])

    def test_pending_legal_review_is_not_advisory_pass(self):
        pending = rule("pending", "2026-01-01", status=ReviewStatus.LEGAL_REVIEW_REQUIRED)
        result = resolve_rules(venue=self.venue, worker=self.worker,
                               day=date(2026, 6, 1), rules=[pending])
        self.assertEqual(result.status, EvaluationStatus.HUMAN_REVIEW_REQUIRED)

    def test_other_venue_sector_not_selected(self):
        result = resolve_rules(venue=self.venue, worker=self.worker,
                               day=date(2026, 6, 1), rules=[rule("other", "2026-01-01", sector="PC999")])
        self.assertEqual(result.rule_ids, ())

    def test_invalid_interval_rejected(self):
        with self.assertRaisesRegex(ValueError, "later"):
            rule("bad", "2026-06-01", "2026-06-01")


if __name__ == "__main__":
    unittest.main()
