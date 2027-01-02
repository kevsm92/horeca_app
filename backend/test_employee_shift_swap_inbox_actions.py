import unittest
from employee_shift_swap_inbox_actions import employee_shift_swap_next_action


class EmployeeShiftSwapInboxActionTests(unittest.TestCase):
    def test_incoming_offer_requires_recipient_response(self):
        self.assertEqual(employee_shift_swap_next_action(direction="incoming", status="pending_recipient"), "respond_to_offer")

    def test_outgoing_offer_waits_for_recipient(self):
        self.assertEqual(employee_shift_swap_next_action(direction="outgoing", status="pending_recipient"), "awaiting_recipient")

    def test_accepted_offer_waits_for_manager(self):
        for direction in ("incoming", "outgoing"):
            self.assertEqual(employee_shift_swap_next_action(direction=direction, status="pending_manager"), "awaiting_manager_review")

    def test_manager_approval_is_not_a_completed_roster_change(self):
        for direction in ("incoming", "outgoing"):
            self.assertEqual(employee_shift_swap_next_action(direction=direction, status="manager_approved_pending_roster_change"), "awaiting_roster_update")

    def test_terminal_states_have_no_action(self):
        for status in ("declined", "withdrawn", "recipient_retracted", "manager_rejected"):
            for direction in ("incoming", "outgoing"):
                self.assertEqual(employee_shift_swap_next_action(direction=direction, status=status), "none")

    def test_invalid_inputs_are_rejected(self):
        for direction, status in (("manager", "pending_manager"), (True, "pending_manager"), ("incoming", "approved"), ("incoming", None)):
            with self.assertRaises(ValueError):
                employee_shift_swap_next_action(direction=direction, status=status)


if __name__ == "__main__":
    unittest.main()
