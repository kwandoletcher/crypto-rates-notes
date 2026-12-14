"""Tests for deribit_carry.py. Run: python -m unittest -v test_deribit_carry"""
import datetime as dt
import filecmp
import os
import tempfile
import unittest

import deribit_carry as m

HERE = os.path.dirname(os.path.abspath(__file__))


class Formulas(unittest.TestCase):
    def test_leverage_matches_deribit_worked_example(self):
        # Standard Margin article: tier 1 (C1 50, C2 4, C3 5%, C4 0.4), NMax 1,769 BTC, N 150 BTC -> L(N) ~ 25.51
        self.assertAlmostEqual(m.leverage_sm(150, 1769, 50, 4, 0.05, 0.4), 25.51, places=2)

    def test_small_short_gets_start_leverage(self):
        # $1M against NMax $75M is 1.33% < C3 3%, so L(N) = C1 = 25: IM 4%, MM 2.667%
        lev = m.leverage_sm(1_000_000, 75_000_000, 25, 4, 0.03, 0.35)
        self.assertEqual(lev, 25)
        self.assertAlmostEqual(2 / 3 / lev, 0.026667, places=6)

    def test_inverse_short_sized_at_q_times_f_locks_the_basis(self):
        s, f, q = 46487.73, 47735.0, 2.0          # spot, futures price, coins bought
        for p in (20000.0, 46000.0, 47735.0, 90000.0):
            coins = q + q * f * (1 / p - 1 / f)    # collateral plus inverse P&L in coin at settlement price p
            self.assertAlmostEqual(coins * p, q * f, places=6)
            self.assertAlmostEqual(coins * p / (q * s) - 1, f / s - 1, places=12)

    def test_liquidation_rally_matches_brute_force(self):
        mm, f, q = 2 / 3 * 0.04, 47735.0, 1.0
        for posted in m.POSTED:
            rally = m.liquidation_rally(mm, posted)
            p = f * (1 + rally)
            equity = posted * q + q * f * (1 / p - 1 / f)
            self.assertAlmostEqual(equity, mm * q * f / p, places=12)
            p_below = f * (1 + rally * 0.999)
            self.assertGreater(posted * q + q * f * (1 / p_below - 1 / f), mm * q * f / p_below)
        self.assertEqual(m.liquidation_rally(mm, 1.0), float("inf"))

    def test_bill_simple_yield_and_interpolation(self):
        y = m.bill_simple_yield(4.26, 91)
        self.assertAlmostEqual(y, (1 / (1 - 0.0426 * 91 / 360) - 1) * 365 / 91, places=15)
        self.assertAlmostEqual(y * 100, 4.3662, places=4)
        pts = [(28, 0.04), (56, 0.05)]
        self.assertEqual(m.interpolate(pts, 42), (0.045, False))
        self.assertEqual(m.interpolate(pts, 14), (0.04, True))
        self.assertAlmostEqual(m.annualize(0.01, 36.5), 0.1, places=15)

    def test_close_is_4pm_new_york(self):
        self.assertEqual(m.ms_iso(m.close_utc(dt.date(2026, 12, 11))), "2026-12-11 21:00:00")   # EST
        self.assertEqual(m.ms_iso(m.close_utc(dt.date(2026, 7, 1))), "2026-07-01 20:00:00")     # EDT

    def test_selectors(self):
        self.assertEqual(m.sel("getReserveNormalizedIncome(address)"), "0xd15e0053")
        self.assertEqual(m.sel("getReserveData(address)"), "0x35ea6a75")


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = m.run(m.Source(m.read_archives(os.path.join(HERE, "reads_deribit_carry.json")), False),
                        dt.date(2026, 12, 11))

    def test_all_checks_pass(self):
        self.assertEqual([t for t, ok in self.res["checks"] if not ok], [])

    def test_csv_rebuilds_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "out.csv")
            m.write_csv(path, self.res)
            self.assertTrue(filecmp.cmp(path, os.path.join(HERE, "deribit_carry_2026-12-11.csv"), shallow=False))

    def test_headline_rows(self):
        rows = {r["instrument"]: r for r in self.res["rows"]}
        self.assertEqual(len(rows), 14)
        top = self.res["rows"][0]
        self.assertEqual(top["instrument"], "BTC-24SEP27")
        self.assertEqual((top["trade_id"], top["price"], top["index"]), ("487249741", 47735.0, 46487.73))
        self.assertEqual(round(top["net_minus_bill"] * 1e4), -145)
        self.assertFalse(any(r["net_minus_bill"] > 0 for r in self.res["rows"]))
        self.assertEqual([(r["instrument"], r["rank"]) for r in self.res["rows"] if r["stale"]], [("ETH-25JUN27", "unranked (stale)"), ("ETH-26FEB27", "unranked (stale)")])

    def test_liquidation_rallies(self):
        for cur in ("BTC", "ETH"):
            self.assertEqual([round(r * 1e4) for _, r in self.res["liq"][cur]["rallies"]], [815, 2978, 9467])


if __name__ == "__main__":
    unittest.main()
