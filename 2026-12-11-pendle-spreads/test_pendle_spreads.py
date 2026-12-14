"""Tests for pendle_spreads.py. Run: python -m unittest -v test_pendle_spreads"""
import datetime as dt
import filecmp
import math
import os
import tempfile
import unittest

import pendle_spreads as m

HERE = os.path.dirname(os.path.abspath(__file__))


class Formulas(unittest.TestCase):
    def test_pt_price_and_fixed_yield(self):
        ln = math.log(1.10) * 1e18                      # 10% implied APY
        p = m.pt_price(ln, 365)
        self.assertAlmostEqual(p, 1 / 1.10, places=12)
        self.assertAlmostEqual(m.fixed_yield(p, 365), 0.10, places=12)
        p73 = m.pt_price(ln, 73)
        self.assertAlmostEqual(m.fixed_yield(p73, 73), (1.10 ** 0.2 - 1) * 5, places=12)

    def test_loss_probability(self):
        self.assertAlmostEqual(m.loss_probability(0.03, 0.0), 0.03)
        self.assertAlmostEqual(m.loss_probability(0.03, 0.5), 0.06)
        self.assertEqual(m.loss_probability(-0.01, 0.5), 0.0)

    def test_bills_and_interpolation(self):
        self.assertAlmostEqual(m.bill_simple_yield(4.26, 91) * 100, 4.3662, places=4)
        self.assertEqual(m.interpolate([(28, 0.04), (56, 0.05)], 42), (0.045, False))

    def test_selectors_and_decoding(self):
        self.assertEqual(m.sel("swapExactSyForPtStatic(address,uint256)"), "0xb1f36065")
        self.assertEqual(m.sel("exchangeRate()"), "0x3ba0b9a9")
        s = "0x" + "20".rjust(64, "0") + "4".rjust(64, "0") + "55534465".ljust(64, "0")
        self.assertEqual(m.decode_string(s), "USDe")

    def test_close_is_4pm_new_york(self):
        self.assertEqual(m.iso(m.close_utc(dt.date(2026, 12, 11))), "2026-12-11 21:00:00")


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = m.run(m.Source(m.read_archives(os.path.join(HERE, "reads_pendle_spreads.json")), False),
                        dt.date(2026, 12, 11))

    def test_all_checks_pass(self):
        self.assertEqual([t for t, ok in self.res["checks"] if not ok], [])

    def test_csv_rebuilds_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "out.csv")
            m.write_csv(path, self.res)
            self.assertTrue(filecmp.cmp(path, os.path.join(HERE, "pendle_spreads_2026-12-11.csv"), shallow=False))

    def test_screen_and_rows(self):
        passed = [u for u in self.res["universe"] if u["reason"] == "passes"]
        self.assertEqual(len(passed), len(self.res["rows"]))
        self.assertGreaterEqual(len(passed), 5)
        for r in self.res["rows"]:
            self.assertGreater(r["days"], m.MIN_DAYS)
            self.assertGreaterEqual(r["liquidity"], m.MIN_LIQ)
            self.assertLessEqual(r["fixed_after"], r["fixed"])
            self.assertAlmostEqual(r["p_loss_r50"], 2 * r["p_loss_r0"], places=12)


if __name__ == "__main__":
    unittest.main()
