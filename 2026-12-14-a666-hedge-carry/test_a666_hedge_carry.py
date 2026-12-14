"""Reference checks for a666_hedge_carry.py. Run: python -m unittest test_a666_hedge_carry -v"""
import os
import unittest

import a666_hedge_carry as x

HERE = os.path.dirname(os.path.abspath(__file__))


class Arithmetic(unittest.TestCase):
    def test_short_receives_positive_funding(self):
        # Hyperliquid: a positive rate means longs pay shorts. Short 2 units at $100, rate 0.0001 for one hour: +$0.02
        usd, n = x.funding_usd(-2.0, [(0, 0.0001)], {0: 100.0})
        self.assertAlmostEqual(usd, 0.02, places=12)
        self.assertEqual(n, 1)

    def test_short_pays_negative_funding(self):
        usd, _ = x.funding_usd(-2.0, [(0, -0.0001), (3_600_000, -0.0001)], {0: 100.0, 3_600_000: 110.0})
        self.assertAlmostEqual(usd, -0.042, places=12)

    def test_step_segments(self):
        pts = [(0, 0.05), (100, 0.06), (300, 0.07)]
        self.assertEqual(x.step_segments(pts, 50, 150), [(0.05, 50), (0.06, 50)])
        self.assertEqual(x.step_segments(pts, 100, 400), [(0.06, 200), (0.07, 100)])
        with self.assertRaises(ValueError):
            x.step_segments(pts, -1, 10)

    def test_interest_and_annualizing(self):
        # $1,000 at 3.65% for one day is $0.10; $10 on a $10,000 NAV is 10 bp; over 30 days that is 121.67 bp a year
        self.assertAlmostEqual(x.interest_usd(1000.0, [(0.0365, 86400)]), 0.1, places=12)
        self.assertAlmostEqual(x.bp(10.0, 10_000.0), 10.0)
        self.assertAlmostEqual(x.annualize(10.0, 30 * 86400), 10.0 * 365 / 30)

    def test_keccak_topic(self):
        self.assertEqual(x.keccak256(b"").hex(), "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
        self.assertEqual(x.sel("latestRoundData()"), "0xfeaf968c")
        self.assertEqual("0x" + x.keccak256(x.HL_EVENT).hex(),
                         "0x3c0b7ccfe8e5d8d437d991358fd2b47c1ff26bf9c529cd0bef4e1a9b50f5e4c1")


class Replay(unittest.TestCase):
    """Replays every archived public read; every check must pass and the tables must reconcile."""
    @classmethod
    def setUpClass(cls):
        cls.archive = x.read_archives(os.path.join(HERE, "reads_hedge_carry.json"))
        cls.res = x.run(x.Source(cls.archive, fetch=False), cls.archive)

    def test_all_checks_pass(self):
        self.assertEqual([t for t, ok in self.res["checks"] if not ok], [])

    def test_epoch8_sizes(self):
        s = self.res["sizes"]
        self.assertEqual(s, {"ETH": -0.3, "SOL": -14.5, "NEAR": -4852.5, "HYPE": -71.28, "XMR": -23.773})

    def test_rows_reconcile(self):
        for w in self.res["windows"].values():
            rows = w["rows"]
            self.assertAlmostEqual(sum(r["funding_usd"] + r["other_usd"] for r in rows.values()), w["total_usd"], places=9)
            self.assertAlmostEqual(w["total_usd"] - rows["HYPE"]["funding_usd"], w["ex_hype_usd"], places=9)

    def test_replay_matches_the_account_ledger(self):
        # Hyperliquid's userFunding ledger for the reserve owner: replayed funding within 0.5% per perp, same hours
        for wname, days in (("30d", 29), ("since_open", 50)):
            lg = self.res["ledger"][wname]
            self.assertEqual(sorted(lg), ["ETH", "HYPE", "NEAR", "SOL", "XMR"])
            for v in lg.values():
                self.assertEqual(v["entries"], days)
                self.assertLessEqual(abs(v["replayed_usd"] - v["actual_usd"]), 0.005 * abs(v["actual_usd"]))
            self.assertLess(abs(sum(v["replayed_usd"] for v in lg.values()) / sum(v["actual_usd"] for v in lg.values()) - 1), 0.002)

    def test_book_constant_from_jun13(self):
        # the ledger shows the book built on Jun 11-12 and every entry at the epoch-8 size from Jun 13 00:00 UTC
        self.assertEqual(self.res["const_from"], 1781308800000)
        self.assertEqual(len(self.res["build_up"]), 7)

    def test_nav_and_bill(self):
        self.assertAlmostEqual(self.res["inputs"]["nav_usd"], 28396.94289118, places=8)
        w = self.res["windows"]["30d"]
        self.assertAlmostEqual(w["bill_usd"], 28396.94289118 * w["bill_avg"] * w["seconds"] / x.YEAR_S, places=9)

    def test_near_rewards_after_the_main_deposit(self):
        i = self.res["inputs"]
        self.assertEqual(i["open_block"], 202324666)                    # 3 NEAR test deposit opens the book
        self.assertAlmostEqual(i["open_staked"], 3.0, places=9)
        n = self.res["windows"]["since_open"]["rows"]["NEAR"]
        self.assertEqual(n["near_start_block"], 202327469)              # rate measured from the main deposit

    def test_windows_end_at_epoch8(self):
        for w in self.res["windows"].values():
            self.assertEqual(w["start"] + w["seconds"], x.END_TS)
        self.assertEqual(self.res["windows"]["30d"]["seconds"], 30 * 86400)


if __name__ == "__main__":
    unittest.main()
