import unittest
from datetime import datetime, timezone
from roster_revision import Shift, RosterConflict, propose_revision

T = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)
U = datetime(2026, 11, 30, 10, tzinfo=timezone.utc)

class RosterInputGuards(unittest.TestCase):
    def propose(self, shifts=(), expected=0, current=0):
        return propose_revision(current_revision=current, expected_revision=expected,
            current_venue='demo-a', requested_venue='demo-a', shifts=shifts)
    def test_boolean_revision_rejected(self):
        with self.assertRaises(RosterConflict): self.propose(expected=True, current=1)
    def test_non_integer_revision_rejected(self):
        with self.assertRaises(RosterConflict): self.propose(expected='0')
    def test_blank_staff_rejected(self):
        with self.assertRaises(ValueError): self.propose((Shift('   ', T, U, 'bar'),))
    def test_blank_station_rejected(self):
        with self.assertRaises(ValueError): self.propose((Shift('fictional-a', T, U, '   '),))
