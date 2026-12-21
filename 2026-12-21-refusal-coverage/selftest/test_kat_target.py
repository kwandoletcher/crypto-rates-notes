"""Tests for the known-answer fixture. `untested` is never asked to refuse, and `one_line_if` is only called with a value,
so its raise never happens: the tracer must still report that line as covered (the documented limit)."""
import unittest

import kat_target


class KatTests(unittest.TestCase):
    def test_covered_refuses_negative(self):
        with self.assertRaises(ValueError):
            kat_target.covered(-1)

    def test_untested_accepts_small(self):
        self.assertEqual(kat_target.untested(5), 5)

    def test_raise_in_a_thread(self):
        self.assertEqual(kat_target.in_thread(), "from a thread")

    def test_multi_line_refuses_zero(self):
        with self.assertRaises(ValueError):
            kat_target.multi_line(0)

    def test_one_line_if_with_a_value(self):
        self.assertEqual(kat_target.one_line_if(3), 3)

    def test_reraise_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            kat_target.reraise(0)


if __name__ == "__main__":
    unittest.main()
