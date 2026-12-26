import unittest
from payment_tip_allocation import allocate_tip, TipAllocationError

class TipAllocationTests(unittest.TestCase):
    def test_proportional_allocation_conserves_every_cent(self):
        result = allocate_tip(tip_cents=101, shares={"a": 1000, "b": 2000, "c": 3000})
        self.assertEqual(result, {"a": 17, "b": 34, "c": 50})
        self.assertEqual(sum(result.values()), 101)

    def test_largest_remainder_tie_break_is_stable(self):
        self.assertEqual(allocate_tip(tip_cents=1, shares={"z": 1, "a": 1}), {"a": 1, "z": 0})

    def test_zero_tip_is_valid(self):
        self.assertEqual(allocate_tip(tip_cents=0, shares={"x": 1}), {"x": 0})

    def test_invalid_money_and_shares_rejected(self):
        for tip in (-1, True, 1.5):
            with self.assertRaises(TipAllocationError):
                allocate_tip(tip_cents=tip, shares={"x": 100})
        for shares in ({}, {"x": 0}, {"x": True}, {"": 10}):
            with self.assertRaises(TipAllocationError):
                allocate_tip(tip_cents=10, shares=shares)

    def test_output_independent_of_input_order(self):
        a = allocate_tip(tip_cents=7, shares={"b": 1, "a": 2})
        b = allocate_tip(tip_cents=7, shares={"a": 2, "b": 1})
        self.assertEqual(a, b)
        self.assertEqual(sum(a.values()), 7)

if __name__ == "__main__":
    unittest.main()
