import unittest
from payment_split import allocate_bill, SplitBillError

class SplitBillTests(unittest.TestCase):
    def test_weighted_split_conserves_total(self):
        result = allocate_bill(total_cents=1001, shares={"a": 1, "b": 2, "c": 3})
        self.assertEqual(result, {"a": 167, "b": 334, "c": 500})
        self.assertEqual(sum(result.values()), 1001)

    def test_rounding_tie_is_stable(self):
        self.assertEqual(allocate_bill(total_cents=1, shares={"z": 1, "a": 1}), {"a": 1, "z": 0})

    def test_input_order_does_not_change_result(self):
        a = allocate_bill(total_cents=17, shares={"b": 2, "a": 1})
        b = allocate_bill(total_cents=17, shares={"a": 1, "b": 2})
        self.assertEqual(a, b)

    def test_zero_bill_is_valid(self):
        self.assertEqual(allocate_bill(total_cents=0, shares={"one": 1}), {"one": 0})

    def test_rejects_bool_float_negative_and_empty_values(self):
        for total in (True, 1.2, -1):
            with self.assertRaises(SplitBillError):
                allocate_bill(total_cents=total, shares={"a": 1})
        for shares in ({}, {"a": 0}, {"a": True}, {"": 1}, {1: 1}):
            with self.assertRaises(SplitBillError):
                allocate_bill(total_cents=10, shares=shares)

if __name__ == "__main__":
    unittest.main()
