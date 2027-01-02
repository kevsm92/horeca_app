import unittest
from datetime import date, datetime, time, timezone
from types import SimpleNamespace
from horeca_ops.dated_availability import (
    AvailabilityKind, DatedAvailabilityException, ExceptionStatus, DecisionCode,
)
from backend.manager_roster_availability import compose_manager_roster_availability

M = SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a",
                    capabilities=frozenset({"staff.availability.review"}))
NOW = datetime(2027, 1, 1, 10, tzinfo=timezone.utc)


def exception(rid, *, staff="staff-a", venue="venue-a",
              kind=AvailabilityKind.UNAVAILABLE, status=ExceptionStatus.APPROVED,
              start=date(2027, 1, 5), end=date(2027, 1, 5), local=None):
    decided = status in (ExceptionStatus.APPROVED, ExceptionStatus.REJECTED)
    return DatedAvailabilityException(
        request_id=rid, venue_id=venue, staff_id=staff, start_date=start, end_date=end,
        availability_kind=kind, venue_timezone="Europe/Brussels",
        created_at=NOW, updated_at=NOW, status=status,
        local_start=local[0] if local else None, local_end=local[1] if local else None,
        decision_actor_id="manager-a" if decided else None,
        decision_at=NOW if decided else None,
        decision_note_code=DecisionCode.OPERATIONAL_NEED if decided else None,
    )


class CompositionTests(unittest.TestCase):
    def run_projection(self, rows=(), prefs=None, principal=M):
        return compose_manager_roster_availability(
            principal=principal, week_start=date(2027, 1, 4),
            recurring_preferences=prefs or [], exceptions=list(rows),
        )

    def test_approved_full_day_exception_overlays_without_mutating_preference(self):
        pref = {"employee_id": "staff-a", "preference_id": "p1",
                "date": "2027-01-05", "local_start": "09:00",
                "timezone": "Europe/Brussels"}
        result = self.run_projection([exception("r1")], [pref])
        self.assertEqual(result["recurring_preferences"], [pref])
        self.assertEqual(result["approved_exceptions"][0]["status"], "unavailable")
        self.assertFalse(result["shifts_created"])
        self.assertEqual(result["actual_presence"], "unknown")

    def test_pending_rejected_and_foreign_venue_are_ignored(self):
        rows = [exception("pending", status=ExceptionStatus.PENDING),
                exception("rejected", status=ExceptionStatus.REJECTED),
                exception("foreign", venue="venue-b")]
        self.assertEqual(self.run_projection(rows)["approved_exceptions"], [])

    def test_partial_day_is_not_guessed(self):
        result = self.run_projection([exception("partial", local=(time(9), time(12)))])
        self.assertEqual(result["approved_exceptions"][0]["status"],
                         "partial_day_dst_resolution_required")
        self.assertTrue(result["manager_review_required"])

    def test_overlapping_approved_exceptions_require_review(self):
        result = self.run_projection([
            exception("a"), exception("b", kind=AvailabilityKind.AVAILABLE)])
        self.assertEqual(result["approved_exceptions"][0]["status"],
                         "conflict_review_required")
        self.assertTrue(result["manager_review_required"])

    def test_manager_capability_and_week_validation(self):
        denied = SimpleNamespace(authenticated=True, role="manager", venue_id="venue-a",
                                 capabilities=frozenset())
        with self.assertRaises(PermissionError):
            self.run_projection(principal=denied)
        with self.assertRaises(ValueError):
            compose_manager_roster_availability(
                principal=M, week_start=date(2027, 1, 5),
                recurring_preferences=[], exceptions=[])


if __name__ == "__main__":
    unittest.main()
