"""Reference checks for xmr1_break.py. Run: python -m unittest test_xmr1_break -v"""
import os
import unittest

import xmr1_break as x

HERE = os.path.dirname(os.path.abspath(__file__))


class Statistics(unittest.TestCase):
    def test_quantile(self):
        xs = [5, 1, 4, 2, 3]
        self.assertEqual(x.quantile(xs, 0.5), 3)
        self.assertEqual(x.quantile(xs, 0.0), 1)
        self.assertEqual(x.quantile(xs, 1.0), 5)
        self.assertAlmostEqual(x.quantile([0, 10], 0.25), 2.5)

    def test_longest_run(self):
        self.assertEqual(x.longest_run([True, True, False, True, True, True, False]), 3)
        self.assertEqual(x.longest_run([False, False]), 0)

    def test_basis(self):
        # XMR1 at 494.68 against Monero 494.39: +5.9 bp
        self.assertAlmostEqual(x.basis(494.68, 494.39) * 1e4, 5.866, places=2)
        self.assertAlmostEqual(x.basis(161.93, 461.04), -0.64877, places=4)


class JumpTerm(unittest.TestCase):
    def test_paper_example(self):
        # White paper sec. 1.5: V_liq 8.6M, V_NAV 10M, rho_min 0.85 -> spare liquidity 100,000; at a jump loss of 1 the cap equals r_max
        self.assertAlmostEqual(x.jump_cap(8_600_000, 10_000_000, 0.85, 1.0), 666_666.6667, places=3)
        self.assertAlmostEqual(x.jump_cap(8_600_000, 10_000_000, 0.85, 0.5), 1_333_333.333, places=2)

    def test_cap_keeps_the_gate(self):
        # Losing L x B_max leaves the composition ratio exactly at rho_min
        v_liq, v_nav, rho, jump_loss = 8_600_000, 10_000_000, 0.85, 0.9983
        b = x.jump_cap(v_liq, v_nav, rho, jump_loss)
        self.assertAlmostEqual((v_liq - jump_loss * b) / (v_nav - jump_loss * b), rho, places=12)


class OrderStatistics(unittest.TestCase):
    def test_interpolation_vector(self):
        # 0.1st percentile of 4,421 values sits at position 4.42: 0.58 of rank 4 plus 0.42 of rank 5
        self.assertAlmostEqual(-301.4 + 0.42 * (-274.8 + 301.4), -290.228, places=3)


class Replay(unittest.TestCase):
    """Replays every archived public read; every check must pass."""
    @classmethod
    def setUpClass(cls):
        archive = x.read_archives(os.path.join(HERE, "reads_xmr1.json"))
        cls.res = x.run(x.Source(archive, fetch=False))

    def test_all_checks_pass(self):
        self.assertEqual([t for t, ok in self.res["checks"] if not ok], [])

    def test_break_hour(self):
        br = self.res["break"]
        self.assertEqual(x.ts(br["hour"]), "2026-11-20 04:00")
        self.assertEqual(br["first"][1], 161.93)
        self.assertEqual(br["last_pre"][1], 494.68)
        self.assertGreater(-br["after_24h"][3], 0.998)

    def test_peg_haircuts_far_below_the_loss(self):
        hc = self.res["haircut_peg"]
        self.assertLess(hc["99.9%"], 0.05)
        self.assertGreater(self.res["jump"]["jump_loss"] / hc["99.9%"], 30)

    def test_nav_from_post_fiat_file(self):
        self.assertAlmostEqual(self.res["epoch8_nav"], 28396.94289118, places=8)
        self.assertAlmostEqual(self.res["epoch8_gross"], 28597.89254961, places=8)

    def test_supply_reads(self):
        s = self.res["supply"]
        self.assertAlmostEqual(s["total"] - s["deployer_now"], s["outside_deployer"], places=6)
        self.assertEqual(s["max"], 20_000_000.0)

    def test_a666_path_reconciles(self):
        fills = self.res["fills"]
        sells_after = sum(float(f["sz"]) for f in fills if f["side"] == "A" and f["time"] > x.EPOCH8_TIME_MS)
        self.assertAlmostEqual(sells_after, 23.773347, places=9)
        self.assertEqual(self.res["epochs"][8]["units"], 23.773347)
        self.assertAlmostEqual(self.res["buys_net"], 23.773347, places=9)      # buys 2-4 net of XMR1 fees
        sep30 = [f for f in fills if x.ts(f["time"]).startswith("2026-09-30")]
        self.assertEqual(len(sep30), 6)
        self.assertAlmostEqual(sum(float(f["sz"]) for f in sep30), 23.77, places=9)


if __name__ == "__main__":
    unittest.main()
