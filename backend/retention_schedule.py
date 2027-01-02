"""Validate venue-configured retention schedules without asserting legal periods.

This is policy configuration only: it does not delete records or infer a lawful
retention period. A reviewed schedule must name purpose, owner and legal basis.
"""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class RetentionRule:
    category: str
    purpose: str
    days: int
    owner_role: str
    legal_review_ref: str
    effective_from: date


ALLOWED_CATEGORIES = frozenset({
    "aggregate_kpi", "raw_punch", "roster_revision",
    "absence_status", "export_artifact",
})
ALLOWED_OWNERS = frozenset({"owner", "privacy_officer", "hr_manager"})


def validate_schedule(rules):
    """Return a canonical category map; reject ambiguity and unsafe durations."""
    if not isinstance(rules, (list, tuple)) or not rules:
        raise ValueError("non-empty venue retention schedule required")
    result = {}
    for rule in rules:
        if not isinstance(rule, RetentionRule):
            raise ValueError("typed retention rule required")
        if rule.category not in ALLOWED_CATEGORIES or rule.category in result:
            raise ValueError("unknown or duplicate data category")
        if not isinstance(rule.purpose, str) or not rule.purpose.strip():
            raise ValueError("documented purpose required")
        if type(rule.days) is not int or not 1 <= rule.days <= 36500:
            raise ValueError("retention days must be an explicit bounded integer")
        if rule.owner_role not in ALLOWED_OWNERS:
            raise ValueError("authorised retention owner required")
        if not isinstance(rule.legal_review_ref, str) or not rule.legal_review_ref.strip():
            raise ValueError("venue-specific legal review reference required")
        if not isinstance(rule.effective_from, date):
            raise ValueError("effective date required")
        result[rule.category] = rule
    return result


if __name__ == "__main__":
    import unittest

    class RetentionScheduleTests(unittest.TestCase):
        def setUp(self):
            self.rule = RetentionRule(
                "aggregate_kpi", "Operational trend reporting", 180,
                "privacy_officer", "fictional-venue-review-001", date(2026, 12, 7),
            )

        def test_valid_explicit_schedule(self):
            result = validate_schedule([self.rule])
            self.assertEqual(result["aggregate_kpi"].days, 180)

        def test_rejects_duplicate_or_unknown_categories(self):
            with self.assertRaises(ValueError):
                validate_schedule([self.rule, self.rule])
            with self.assertRaises(ValueError):
                validate_schedule([RetentionRule(
                    "all_staff_data", "x", 30, "owner", "review", date.today()
                )])

        def test_rejects_unreviewed_or_unbounded_rules(self):
            for changes in (
                {"days": True}, {"days": 0}, {"days": 36501},
                {"purpose": ""}, {"legal_review_ref": ""},
                {"owner_role": "staff"},
            ):
                candidate = RetentionRule(**{
                    **self.rule.__dict__, **changes
                })
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    validate_schedule([candidate])

        def test_no_implicit_defaults(self):
            with self.assertRaises(ValueError):
                validate_schedule([])

    unittest.main(verbosity=2)
