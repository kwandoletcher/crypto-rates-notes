"""Tests for bridged_haircut.py. Run: python -m unittest -v test_bridged_haircut"""
import csv
import filecmp
import os
import tempfile
import unittest

import bridged_haircut as m

HERE = os.path.dirname(os.path.abspath(__file__))
H = m.H_MS


def metrics(**kw):
    base = {"history_d": 200.0, "hours": 4000, "median": 0.0, "tail": -0.01, "run_h": 3, "vol_median": 50_000.0}
    base.update(kw)
    return base


class Rules(unittest.TestCase):
    def test_quantile_interpolates(self):
        xs = list(range(11))
        self.assertEqual(m.quantile(xs, 0.5), 5)
        self.assertAlmostEqual(m.quantile(xs, 0.01), 0.1)

    def test_longest_run_needs_consecutive_clock_hours(self):
        hours = [0, H, 2 * H, 4 * H, 5 * H]
        basis = {0: 0.006, H: -0.007, 2 * H: 0.008, 4 * H: 0.009, 5 * H: 0.001}
        self.assertEqual(m.longest_run(hours, basis), 3)      # the gap at 3H breaks the run
        basis[2 * H] = 0.004
        self.assertEqual(m.longest_run(hours, basis), 2)

    def test_round_up_to_half_percent(self):
        self.assertAlmostEqual(m.round_up(0.029), 0.03)
        self.assertAlmostEqual(m.round_up(0.03), 0.03)
        self.assertAlmostEqual(m.round_up(0.0301), 0.035)

    def test_tier_order_and_haircuts(self):
        self.assertEqual(m.tier(metrics(history_d=20))[0], "insufficient history")
        self.assertEqual(m.tier(metrics(median=0.02))[0], "ineligible")
        self.assertEqual(m.tier(metrics(tail=-0.2))[0], "ineligible")
        self.assertEqual(m.tier(metrics(run_h=200))[0], "ineligible")
        self.assertEqual(m.tier(metrics(vol_median=500))[0], "ineligible")
        t, h, _ = m.tier(metrics(tail=-0.004))
        self.assertEqual((t, round(h, 4)), ("A", 0.01))             # floor 1%
        t, h, _ = m.tier(metrics(tail=-0.0151))
        self.assertEqual((t, round(h, 4)), ("A", 0.02))             # -T rounded up
        t, h, _ = m.tier(metrics(tail=-0.029))
        self.assertEqual((t, round(h, 4)), ("B", 0.06))             # 2 x 2.9% = 5.8% -> 6.0%
        t, h, _ = m.tier(metrics(hours=1500, tail=-0.001))
        self.assertEqual((t, round(h, 4)), ("B", 0.05))             # floor 5%


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = m.run(m.Source(m.read_archives(os.path.join(HERE, "reads_bridged.json")), False))

    def test_all_checks_pass(self):
        self.assertEqual([t for t, ok in self.res["checks"] if not ok], [])

    def test_csv_rebuilds_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "out.csv")
            m.write_csv(path, self.res)
            self.assertTrue(filecmp.cmp(path, os.path.join(HERE, "bridged_haircut_2026-12-11.csv"), shallow=False))

    def test_every_token_and_the_control(self):
        self.assertEqual([t["name"] for t in self.res["tokens"]], [t[0] for t in m.TOKENS])
        x = [t for t in self.res["tokens"] if t["control"]]
        self.assertEqual(len(x), 1)
        self.assertLessEqual(max(x[0]["worst_t"], 0) + H, m.BREAK_MS)

    def test_tiers_follow_the_rules(self):
        for t in self.res["tokens"]:
            self.assertEqual(m.tier(t)[:2], (t["tier"], t["haircut"]))


if __name__ == "__main__":
    unittest.main()
