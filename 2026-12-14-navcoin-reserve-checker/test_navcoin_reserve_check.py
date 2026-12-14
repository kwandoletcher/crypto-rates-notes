"""Unit tests and reference vectors for navcoin_reserve_check. Run: python -m unittest test_navcoin_reserve_check -v

Reference vectors come from Post Fiat's white paper (sec. 1.5 worked example), from published A666 epoch-8 proof
inputs, and from archived on-chain reads in this repo.
"""
import json
import os
import tempfile
import unittest

import navcoin_reserve_check as nrc

HERE = os.path.dirname(os.path.abspath(__file__))


def read_json(*parts):
    with open(os.path.join(HERE, *parts), encoding="utf-8") as fh:
        return json.load(fh)


class Keccak(unittest.TestCase):
    def test_known_selectors(self):
        self.assertEqual(nrc.sel("balanceOf(address)"), "0x70a08231")
        self.assertEqual(nrc.sel("transfer(address,uint256)"), "0xa9059cbb")
        self.assertEqual(nrc.sel("getUserAccountData(address)"), "0xbf92857c")

    def test_empty_input(self):
        self.assertEqual(nrc.keccak256(b"").hex(),
                         "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")


class WhitePaperGate(unittest.TestCase):
    """White paper sec. 1.5 worked example: E 7.0M at h 0.80, C 3.2M, L 0.2M, rho_min 0.85."""
    def setUp(self):
        self.c = nrc.composition(7_000_000, 3_200_000, 200_000, 0.80, 0.85)

    def test_nav_and_liquidity(self):
        self.assertAlmostEqual(self.c["v_nav"], 10_000_000)
        self.assertAlmostEqual(self.c["v_liq"], 8_600_000)
        self.assertAlmostEqual(self.c["ratio"], 0.86)            # paper: 86.00%

    def test_instant_cash_cap(self):
        self.assertAlmostEqual(self.c["r_max"], 666_666.67, places=2)   # paper: $100,000 / 0.15 = $666,666.67

    def test_sleeve_covers_r_max(self):
        # paper: r_max ($666,666.67) stops before the $700,000 on-chain sleeve is exhausted
        self.assertLess(self.c["r_max"], 700_000)

    def test_in_kind_cap(self):
        self.assertAlmostEqual(self.c["in_kind_max"], 2_000_000, places=6)  # paper: $100,000 / 0.05

    def test_draining_full_sleeve_breaches(self):
        # paper: draining the full $700,000 sleeve drops the ratio to 84.95% < 85.00%
        r = 700_000
        ratio = (self.c["v_liq"] - r) / (self.c["v_nav"] - r)
        self.assertAlmostEqual(round(ratio * 100, 2), 84.95)
        self.assertLess(ratio, 0.85)

    def test_rejects_bad_ordering(self):
        with self.assertRaises(ValueError):
            nrc.composition(7_000_000, 3_200_000, 200_000, 0.90, 0.85)


class LeverageFormulas(unittest.TestCase):
    def test_health_factor_dec8_row(self):
        # 2026-12-11-a666-aave-leg closes CSV, 2026-12-08: 431.85 x 0.84 / 203.92 = 1.7789
        self.assertAlmostEqual(round(nrc.health_factor(431.85, 8400, 203.92), 4), 1.7789)

    def test_liquidation(self):
        price, drop = nrc.liquidation(1432.74, 1.778877276775)
        self.assertAlmostEqual(round(price, 2), 805.42)
        self.assertAlmostEqual(round(drop * 100, 2), 43.78)

    def test_aave_rate_model_dec11(self):
        # Aave v3 Arbitrum USDC at the Dec 11, 2026 close: optimal 0.92, base 0, slope1 0.045, slope2 0.10,
        # utilization 125,994,252.58 / (125,994,252.58 + 19,880,080.20) -> live 4.2247% APR
        u = 125_994_252.57963 / (125_994_252.57963 + 19_880_080.197265)
        self.assertAlmostEqual(nrc.aave_rate(u, 0.92, 0.0, 0.045, 0.10), 0.042247, places=6)

    def test_aave_rate_above_kink(self):
        self.assertAlmostEqual(nrc.aave_rate(0.96, 0.92, 0.0, 0.045, 0.10), 0.045 + 0.10 * 0.5)

    def test_aave_rate_rejects_bad_utilization(self):
        with self.assertRaises(ValueError):
            nrc.aave_rate(1.2, 0.92, 0.0, 0.045, 0.10)

    def test_apy_and_bill(self):
        self.assertAlmostEqual(nrc.bill_apy(0.0436), 0.044319, places=6)
        self.assertAlmostEqual(nrc.apy(0.03332493186443036), 0.0338864, places=6)


class TimingOption(unittest.TestCase):
    def test_flat_path_has_no_value(self):
        rf, ru, i_f, iu, n = nrc.option_values([100.0] * 10, 1, 0, 1.005, 0.9995)
        self.assertEqual((rf, ru, i_f, iu, n), (0.0, 0.0, 0.0, 0.0, 9))

    def test_hand_vector(self):
        # closes 100 -> 101 -> 99, age 1, no window: orders at k=0 (R=1.01) and k=1 (R=99/101)
        rf, ru, i_f, iu, n = nrc.option_values([100.0, 101.0, 99.0], 1, 0, 1.005, 0.9995)
        self.assertEqual(n, 2)
        self.assertAlmostEqual(rf, (0.9995 * 1.01 - 1) / 2)
        self.assertAlmostEqual(i_f, (1 - 1.005 * 99 / 101) / 2)
        self.assertEqual(rf, ru)

    def test_window_upper_at_least_floor(self):
        closes = [100, 102, 99, 101, 98, 103, 100]
        rf, ru, i_f, iu, _ = nrc.option_values([float(x) for x in closes], 1, 2, 1.005, 0.9995)
        self.assertGreaterEqual(ru, rf)
        self.assertGreaterEqual(iu, i_f)

    def test_redeem_breaks_even_at_the_spread(self):
        # The redeem payoff is zero until the price has risen by exactly the spread: 0.9995 x (1/0.9995) - 1 = 0
        rf, _, _, _, _ = nrc.option_values([1.0, 1 / 0.9995], 1, 0, 1.005, 0.9995)
        self.assertAlmostEqual(rf, 0.0, places=12)

    def test_too_short(self):
        with self.assertRaises(ValueError):
            nrc.option_values([1.0, 1.0], 1, 1, 1.005, 0.9995)


class Thresholds(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(nrc.judge(1.5, 1.5, "min"), "PASS")
        self.assertEqual(nrc.judge(1.4999, 1.5, "min"), "FLAG")
        self.assertEqual(nrc.judge(25.0, 25.0, "max"), "PASS")
        self.assertEqual(nrc.judge(25.01, 25.0, "max"), "FLAG")

    def test_unknown_kind(self):
        with self.assertRaises(ValueError):
            nrc.judge(1, 1, "between")


class InputValidation(unittest.TestCase):
    def _write(self, obj):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            json.dump(obj, fh)
        self.addCleanup(os.remove, path)
        return path

    def test_leg_missing_owner(self):
        bad = {"source_id": "aave-arbitrum", "gross_assets": 1, "total_liabilities": 1,
               "quantity_evidence": {"kind": "aave_v3", "proof": {"policy": {}, "checkpoint_certificate": {"checkpoint": {}}}}}
        with self.assertRaises(ValueError):
            nrc.load_leg(self._write(bad))

    def test_profile_bad_floor(self):
        prof = read_json("profiles", "a666_example.json")
        prof["composition"]["rho_min"] = 0.75
        with self.assertRaises(ValueError):
            nrc.load_profile(self._write(prof))

    def test_profile_sleeve_above_cash(self):
        prof = read_json("profiles", "a666_example.json")
        prof["composition"]["sleeve_usd"] = prof["composition"]["cash_usd"] + 1
        with self.assertRaises(ValueError):
            nrc.load_profile(self._write(prof))

    def test_profile_bad_multiplier(self):
        prof = read_json("profiles", "a666_example.json")
        prof["facility"]["redeem_multiplier_bps"] = 10_001
        with self.assertRaises(ValueError):
            nrc.load_profile(self._write(prof))


class Epoch8Reconciliation(unittest.TestCase):
    """The archived chain reads reproduce A666 epoch-8's published Aave assets and liabilities to the unit."""
    def test_archived_reads_match_published(self):
        arch = read_json("reads_epoch-8.json")
        r = next(x for x in arch["reads"] if x["function"] == "getUserAccountData(address)")
        w = nrc.words(r["raw"])
        self.assertEqual(r["block"], 490442989)
        self.assertEqual(w[0], 56466228620)   # published gross_assets
        self.assertEqual(w[1], 20094965843)   # published total_liabilities
        self.assertEqual(arch["block"]["hash"], "0xcc2f57c613f7826d10c661cc9ad337a43a10d38cc052da612244cc2bb31bf8a1")


if __name__ == "__main__":
    unittest.main()
