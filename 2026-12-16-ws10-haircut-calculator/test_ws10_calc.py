#!/usr/bin/env python3
"""Unit tests for ws10_calc.py. Run: python3 -m unittest -v test_ws10_calc"""
import json
import unittest

import ws10_calc as w

ZERO = "0x" + "0" * 64
ONE = "0x" + "0" * 63 + "1"


def answer(result=None, error=False):
    if error:
        return json.dumps({"jsonrpc": "2.0", "id": 1, "error": {"code": -32000, "message": "execution reverted"}})
    return json.dumps({"jsonrpc": "2.0", "id": 1, "result": result})


def leg(leg_id, issuer, rank, chain, vault, amount, result=ZERO):
    status, why = w.readback(answer(result))
    return {"leg_id": leg_id, "issuer": issuer, "rank": rank, "chain": chain, "vault": vault,
            "amount": amount, "status": status, "why": why}


class ChainFormulaTests(unittest.TestCase):
    """compute_counted_value mirrors crates/execution/src/vault_bridge_policy.rs (u64, checked)."""

    def test_floor_formula(self):
        self.assertEqual(w.compute_counted_value(1_000_000, 0), 1_000_000)
        self.assertEqual(w.compute_counted_value(1_000_000, 50), 995_000)
        self.assertEqual(w.compute_counted_value(999, 50), 994)          # floor(994.005)
        self.assertEqual(w.compute_counted_value(452_612_524, 50), 450_349_461)
        self.assertEqual(w.compute_counted_value(5, 10_000), 0)

    def test_errors_match_the_rust_function(self):
        with self.assertRaisesRegex(w.PolicyError, "vault_bridge_haircut_bps_too_high"):
            w.compute_counted_value(1, 10_001)
        with self.assertRaisesRegex(w.PolicyError, "vault_bridge_policy_arithmetic_overflow"):
            w.compute_counted_value(w.U64_MAX, 1)
        self.assertEqual(w.compute_counted_value(w.U64_MAX, 10_000), 0)   # checked_mul by 0 succeeds


class EffectiveBpsTests(unittest.TestCase):
    def test_eff_bps_reproduces_the_counted_value(self):
        self.assertEqual(w.eff_bps(452_612_524, 225_174_730), 5025)        # pfUSDC reading A
        self.assertEqual(w.compute_counted_value(452_612_524, 5025), 225_174_730)
        self.assertGreater(w.compute_counted_value(452_612_524, 5024), 225_174_730)
        self.assertEqual(w.eff_bps(3_030_456_853, 2_985_000_000), 150)     # an uncapped secondary leg
        self.assertEqual(w.eff_bps(452_612_524, 0), 10_000)
        self.assertEqual(w.eff_bps(1_000, 1_000), 0)


class DecodeTests(unittest.TestCase):
    def test_bool_word_is_strict(self):
        self.assertEqual(w.decode_bool_word(ZERO), 0)
        self.assertEqual(w.decode_bool_word(ONE), 1)
        for bad in ("0x", "0x" + "0" * 62, "0x" + "0" * 63 + "2", "0x" + "0" * 65, "0x" + "g" * 64, None, 1):
            self.assertIsNone(w.decode_bool_word(bad), bad)

    def test_readback_states(self):
        self.assertEqual(w.readback(answer(ZERO))[0], "clean")
        self.assertEqual(w.readback(answer(ONE))[0], "frozen")
        self.assertEqual(w.readback(answer("0x"))[0], "unavailable")
        self.assertEqual(w.readback(answer(error=True))[0], "unavailable")
        self.assertEqual(w.readback(None)[0], "unavailable")
        self.assertEqual(w.readback("not json")[0], "unavailable")


class TierTests(unittest.TestCase):
    def test_ws10_tiers(self):
        self.assertEqual(w.tier_bps("primary", "clean"), 50)       # WS10 line 89, 0.5 %
        self.assertEqual(w.tier_bps("secondary", "clean"), 150)    # WS10 line 89, 1.5 %
        self.assertEqual(w.tier_bps("primary", "unavailable"), 5000)   # WS10 line 90
        self.assertEqual(w.tier_bps("secondary", "frozen"), 10000)     # WS10 line 91

    def test_unknown_issuer_rank_is_refused(self):
        with self.assertRaises(w.PolicyError):
            w.tier_bps("tertiary", "clean")


class ReadingTests(unittest.TestCase):
    def test_one_leg_reserve(self):
        res = w.evaluate([leg("v", "circle_usdc", "primary", "ethereum", "0x01", 452_612_524)])
        self.assertEqual(res["total0"], 450_349_461)
        self.assertEqual(res["a"]["v"], 225_174_730)    # capped at the 50 % vault limit of T0
        self.assertEqual(res["b"]["v"], 0)              # every pass halves the total it is measured on

    def test_two_issuer_reserve_at_70_30_breaches_nothing(self):
        legs = [leg("a1", "circle_usdc", "primary", "ethereum", "0xa1", 3_500_000_000),
                leg("a2", "circle_usdc", "primary", "base", "0xa2", 3_500_000_000),
                leg("t1", "tether_usdt", "secondary", "ethereum", "0xb1", 3_030_456_853)]
        res = w.evaluate(legs)
        self.assertFalse(any(breach for *_x, breach in res["shares"]))
        self.assertEqual(sum(res["a"].values()), res["total0"])
        self.assertEqual(sum(res["b"].values()), res["total0"])

    def test_issuer_breach_fixed_point_matches_closed_form(self):
        legs = [leg("a1", "circle_usdc", "primary", "ethereum", "0xa1", 4_000_000_000),
                leg("a2", "circle_usdc", "primary", "base", "0xa2", 4_000_000_000),
                leg("t1", "tether_usdt", "secondary", "ethereum", "0xb1", 2_000_000_000)]
        res = w.evaluate(legs)
        circle_b = res["b"]["a1"] + res["b"]["a2"]
        tether = res["b"]["t1"]
        # fixed point: circle <= 0.7 x (circle + tether), so circle <= 7/3 x tether
        self.assertLessEqual(circle_b * 3, 7 * tether + 30)
        self.assertGreater(circle_b * 3, 7 * tether - 30)
        self.assertEqual(sum(res["a"].values()), 7 * 9_930_000_000 // 10 + 1_970_000_000)

    def test_fixed_point_cuts_cascade_to_another_issuer(self):
        legs = [leg("a1", "circle_usdc", "primary", "ethereum", "0xa1", 5_500_000_000),
                leg("a2", "circle_usdc", "primary", "base", "0xa2", 1_500_000_000),
                leg("t1", "tether_usdt", "secondary", "base", "0xb1", 3_030_456_853)]
        res = w.evaluate(legs)
        tether_share_t0 = [s for d, k, s, _l, _b in res["shares"] if k == "tether_usdt"][0]
        self.assertLessEqual(tether_share_t0, 3000)                  # within its limit at the start
        self.assertEqual(res["a"]["t1"], 2_985_000_000)              # single pass leaves it alone
        self.assertLess(res["b"]["t1"], 2_985_000_000)               # the fixed point cuts it

    def test_single_chain_reserve_counts_zero_under_fixed_point(self):
        legs = [leg("a1", "circle_usdc", "primary", "ethereum", "0xa1", 3_500_000_000),
                leg("a2", "circle_usdc", "primary", "ethereum", "0xa2", 3_500_000_000),
                leg("t1", "tether_usdt", "secondary", "ethereum", "0xb1", 3_030_456_853)]
        res = w.evaluate(legs)
        self.assertEqual(sum(res["a"].values()), 8000 * 9_950_000_000 // 10_000)
        self.assertEqual(sum(res["b"].values()), 0)

    def test_frozen_leg_counts_zero_before_any_limit(self):
        res = w.evaluate([leg("f", "circle_usdc", "primary", "ethereum", "0x02", 62_019_000_000, ONE)])
        self.assertEqual(res["total0"], 0)


class ReportTests(unittest.TestCase):
    def test_report_is_deterministic_and_names_every_card_fixture(self):
        first, second = w.render(), w.render()
        self.assertEqual(first, second)
        for name in ("tier-99.5pct-primary-clean", "tier-98.5pct-secondary-clean", "tier-50pct-unavailable",
                     "tier-0pct-frozen-control", "R2 issuer breach", "R3 vault breach", "R4 chain breach",
                     "R1 two-issuer reserve inside every limit", "pfUSDC vault (live, one leg)"):
            self.assertIn(name, first)
        self.assertNotIn("FAIL ", first)


if __name__ == "__main__":
    unittest.main()
