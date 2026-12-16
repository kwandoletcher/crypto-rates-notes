"""The seven pure #[test] functions of crates/execution/src/market_policy.rs.

Source: github.com/postfiatorg/postfiatl1v2, commit
2449b304bb087eac56c1e31291bc5eea5d4d7a68. One Python test per Rust test, with
the Rust name. Every Rust assertion is reproduced once, with its Rust line.
The five tests that need the EVM evidence bundle (L1273, L1297, L1312, L1322,
L1340) are not ported.

The Rust names do not start with "test", so load_tests (bottom) builds the
suite from RUST_TEST_NAMES; both `python -m unittest test_market_policy` and
`python -m unittest discover -p test_market_policy.py` use it. Under -I the
current directory is not on sys.path, so run isolated with discover, from
this folder: python -I -m unittest discover -v -s . -p test_market_policy.py
"""

import unittest

from market_policy import (
    BPS,
    DEFAULT_UNIT_SCALE,
    MAX_DISCOUNT_RESPONSE_BPS,
    U128_MAX,
    USD_SCALE,
    AlignmentReserveParams,
    DivisionByZero,
    EmptyValues,
    InvalidBps,
    InvalidWindow,
    MarketPolicyError,
    MintCapLimits,
    Overflow,
    RequirementRounding,
    ReserveDeployLimits,
    ResponseCurveMetrics,
    VenueObservation,
    compute_alignment_reserve_requirement,
    compute_alignment_reserve_requirement_with_rounding,
    compute_backing_capacity,
    compute_backing_capacity_with_rounding,
    compute_backing_capacity_with_unit_scale,
    compute_discount_boundary,
    compute_discount_metrics,
    compute_discount_response_bps,
    compute_mint_cap,
    compute_nav_floor,
    compute_portfolio_floor_value_usd_e8,
    compute_premium_metrics,
    compute_premium_response_bps,
    compute_reserve_deploy_cap,
    discount_frequency_time_bps,
    discount_frequency_volume_bps,
    discount_severity_bps,
    mul_div_floor,
    pct_bps,
    post_mint_backing_invariant_holds,
    post_mint_backing_invariant_holds_with_unit_scale,
    premium_frequency_time_bps,
    premium_frequency_volume_bps,
    premium_severity_bps,
)

RUST_TEST_NAMES = (
    "nominal_example_reproduces_bootstrap_caps",  # Rust L1063-1147
    "venue_observations_reproduce_bootstrap_responses",  # Rust L1149-1270
    "adversarial_sustained_discount_increases_cap_only_within_policy_bounds",  # Rust L1384-1417
    "adversarial_operator_non_funding_drives_reserve_cap_to_zero",  # Rust L1419-1434
    "arithmetic_errors_fail_closed",  # Rust L1436-1464
    "compute_backing_capacity_never_violates_post_mint_invariant",  # Rust L1583-1651
    "alignment_reserve_requirement_rounds_up_from_vault_safety_v1",  # Rust L1653-1689
)


# Rust L1055-1057: plain u128 `*` (panics on overflow in a test build).
def usd(amount):
    result = amount * USD_SCALE
    if result > U128_MAX:
        raise OverflowError("attempt to multiply with overflow")
    return result


# Rust L1059-1061: plain u128 `*` (panics on overflow in a test build).
def units(amount):
    result = amount * DEFAULT_UNIT_SCALE
    if result > U128_MAX:
        raise OverflowError("attempt to multiply with overflow")
    return result


class MarketPolicyRustTests(unittest.TestCase):
    maxDiff = None

    # No Rust lines: assert_eq!(call, Err(MarketPolicyError::X)) with the exact variant.
    def assert_err(self, variant, func, *args):
        try:
            result = func(*args)
        except MarketPolicyError as err:
            self.assertIs(type(err), variant)
        else:
            self.fail("expected Err(%s), got Ok(%r)" % (variant.__name__, result))

    # Rust L1063-1147
    def nominal_example_reproduces_bootstrap_caps(self):
        valid_global_supply_atoms = units(1_000_000)  # L1065
        nav_floor = compute_nav_floor(usd(5_000_000), valid_global_supply_atoms, BPS)  # L1066-1067
        self.assertEqual(usd(5), nav_floor.nav_floor_usd_e8)  # L1068

        capacity = compute_backing_capacity(
            usd(5_200_000),
            valid_global_supply_atoms,
            nav_floor.nav_floor_usd_e8,
        )  # L1070-1075
        self.assertEqual(usd(5_000_000), capacity.backing_required_usd_e8)  # L1076
        self.assertEqual(usd(200_000), capacity.verified_capacity_remaining_usd_e8)  # L1077
        self.assertEqual(units(40_000), capacity.verified_capacity_remaining_atoms)  # L1078

        alignment = compute_alignment_reserve_requirement(
            usd(5_000_000),
            [usd(20_000), usd(45_000), usd(45_000)],
            [usd(30_000), usd(45_000), usd(60_000)],
            AlignmentReserveParams(
                policy_min_usd_e8=usd(25_000),
                min_alignment_bps=100,
                stress_repeat_factor_14d=3,
                stress_repeat_factor_90d=2,
                stale_epochs_allowed=1,
                max_decay_per_epoch_bps=1_000,
            ),
            0,
        )  # L1080-1094
        self.assertEqual(usd(50_000), alignment.minimum_alignment_reserve_usd_e8)  # L1095
        self.assertEqual(usd(135_000), alignment.stress_support_need_14d_usd_e8)  # L1096
        self.assertEqual(usd(120_000), alignment.stress_support_need_90d_usd_e8)  # L1097
        self.assertEqual(usd(45_000), alignment.latency_buffer_usd_e8)  # L1098
        self.assertEqual(
            usd(135_000),
            alignment.required_alignment_reserve_next_usd_e8,
        )  # L1099-1102

        discount_response = compute_discount_response_bps(ResponseCurveMetrics(
            frequency_time_bps=4_200,
            frequency_volume_bps=2_500,
            severity_bps=200,
        ))  # L1104-1109
        self.assertEqual(1_725, discount_response)  # L1110

        reserve_cap = compute_reserve_deploy_cap(
            usd(150_000),
            discount_response,
            ReserveDeployLimits(
                available_alignment_reserve_usd_e8=usd(150_000),
                venue_policy_cap_usd_e8=usd(50_000),
                depth_limited_cap_usd_e8=usd(30_000),
                cooldown_limited_cap_usd_e8=usd(40_000),
            ),
        )  # L1112-1122
        self.assertEqual(usd(25_875), reserve_cap.response_cap_usd_e8)  # L1123
        self.assertEqual(usd(25_875), reserve_cap.reserve_deploy_cap_usd_e8)  # L1124

        premium_response = compute_premium_response_bps(ResponseCurveMetrics(
            frequency_time_bps=1_800,
            frequency_volume_bps=2_200,
            severity_bps=250,
        ))  # L1126-1131
        self.assertEqual(83, premium_response)  # L1132

        mint_cap = compute_mint_cap(
            valid_global_supply_atoms,
            premium_response,
            capacity.verified_capacity_remaining_atoms,
            MintCapLimits(
                policy_max_mint_atoms=units(50_000),
                venue_bid_depth_atoms=units(12_000),
                cooldown_mint_atoms=units(10_000),
            ),
        )  # L1134-1144
        self.assertEqual(units(8_300), mint_cap.market_response_mint_atoms)  # L1145
        self.assertEqual(units(8_300), mint_cap.mint_cap_atoms)  # L1146

    # Rust L1149-1270
    def venue_observations_reproduce_bootstrap_responses(self):
        nav_floor_usd_e8 = usd(5)  # L1151
        window_seconds = 10_000  # L1152
        discount_observations = [
            VenueObservation(dt_seconds=4_200, price_usd_e8=475_000_000,
                             volume_usd_e8=usd(2_500)),
            VenueObservation(dt_seconds=5_800, price_usd_e8=usd(5),
                             volume_usd_e8=usd(7_500)),
        ]  # L1153-1164
        discount_metrics = compute_discount_metrics(
            discount_observations, nav_floor_usd_e8, 300, window_seconds)  # L1165-1171
        self.assertEqual(4_200, discount_metrics.breach_time_seconds)  # L1172
        self.assertEqual(4_200, discount_metrics.frequency_time_bps)  # L1173
        self.assertEqual(2_500, discount_metrics.frequency_volume_bps)  # L1174
        self.assertEqual(200, discount_metrics.severity_bps)  # L1175
        self.assertEqual(
            discount_metrics.frequency_time_bps,
            discount_frequency_time_bps(discount_observations, nav_floor_usd_e8, 300,
                                        window_seconds),
        )  # L1176-1185
        self.assertEqual(
            discount_metrics.frequency_volume_bps,
            discount_frequency_volume_bps(discount_observations, nav_floor_usd_e8, 300,
                                          window_seconds),
        )  # L1186-1195
        self.assertEqual(
            discount_metrics.severity_bps,
            discount_severity_bps(discount_observations, nav_floor_usd_e8, 300,
                                  window_seconds),
        )  # L1196-1205
        self.assertEqual(
            1_725,
            compute_discount_response_bps(discount_metrics.response_curve_metrics()),
        )  # L1206-1210

        premium_observations = [
            VenueObservation(dt_seconds=1_800, price_usd_e8=562_500_000,
                             volume_usd_e8=usd(2_200)),
            VenueObservation(dt_seconds=8_200, price_usd_e8=usd(5),
                             volume_usd_e8=usd(7_800)),
        ]  # L1212-1223
        premium_metrics = compute_premium_metrics(
            premium_observations, nav_floor_usd_e8, 1_000, window_seconds)  # L1224-1230
        self.assertEqual(1_800, premium_metrics.breach_time_seconds)  # L1231
        self.assertEqual(1_800, premium_metrics.frequency_time_bps)  # L1232
        self.assertEqual(2_200, premium_metrics.frequency_volume_bps)  # L1233
        self.assertEqual(250, premium_metrics.severity_bps)  # L1234
        self.assertEqual(
            premium_metrics.frequency_time_bps,
            premium_frequency_time_bps(premium_observations, nav_floor_usd_e8, 1_000,
                                       window_seconds),
        )  # L1235-1244
        self.assertEqual(
            premium_metrics.frequency_volume_bps,
            premium_frequency_volume_bps(premium_observations, nav_floor_usd_e8, 1_000,
                                         window_seconds),
        )  # L1245-1254
        self.assertEqual(
            premium_metrics.severity_bps,
            premium_severity_bps(premium_observations, nav_floor_usd_e8, 1_000,
                                 window_seconds),
        )  # L1255-1264
        self.assertEqual(
            83,
            compute_premium_response_bps(premium_metrics.response_curve_metrics()),
        )  # L1265-1269

    # Rust L1384-1417
    def adversarial_sustained_discount_increases_cap_only_within_policy_bounds(self):
        observations = [
            VenueObservation(dt_seconds=500_000, price_usd_e8=450_000_000,
                             volume_usd_e8=usd(5_000_000)),
            VenueObservation(dt_seconds=709_600, price_usd_e8=450_000_000,
                             volume_usd_e8=usd(7_000_000)),
        ]  # L1386-1397
        metrics = compute_discount_metrics(observations, usd(5), 300, 1_209_600)  # L1398-1399
        response = compute_discount_response_bps(metrics.response_curve_metrics())  # L1400-1401

        self.assertEqual(MAX_DISCOUNT_RESPONSE_BPS, response)  # L1403
        reserve_cap = compute_reserve_deploy_cap(
            usd(150_000),
            response,
            ReserveDeployLimits(
                available_alignment_reserve_usd_e8=usd(20_000),
                venue_policy_cap_usd_e8=usd(25_000),
                depth_limited_cap_usd_e8=usd(30_000),
                cooldown_limited_cap_usd_e8=usd(40_000),
            ),
        )  # L1404-1414
        self.assertEqual(usd(37_500), reserve_cap.response_cap_usd_e8)  # L1415
        self.assertEqual(usd(20_000), reserve_cap.reserve_deploy_cap_usd_e8)  # L1416

    # Rust L1419-1434
    def adversarial_operator_non_funding_drives_reserve_cap_to_zero(self):
        reserve_cap = compute_reserve_deploy_cap(
            usd(150_000),
            1_725,
            ReserveDeployLimits(
                available_alignment_reserve_usd_e8=0,
                venue_policy_cap_usd_e8=usd(50_000),
                depth_limited_cap_usd_e8=usd(30_000),
                cooldown_limited_cap_usd_e8=usd(40_000),
            ),
        )  # L1421-1431

        self.assertEqual(0, reserve_cap.reserve_deploy_cap_usd_e8)  # L1433

    # Rust L1436-1464
    def arithmetic_errors_fail_closed(self):
        self.assert_err(DivisionByZero, mul_div_floor, 1, 1, 0)  # L1438-1441
        self.assert_err(Overflow, mul_div_floor, U128_MAX, 2, 1)  # L1442-1445
        self.assert_err(EmptyValues, pct_bps, [], 9_500)  # L1446
        self.assert_err(InvalidBps, compute_discount_boundary, usd(5), BPS + 1)  # L1447-1450
        self.assert_err(
            InvalidWindow,
            compute_discount_metrics,
            [VenueObservation(dt_seconds=2, price_usd_e8=usd(4), volume_usd_e8=1)],
            usd(5),
            300,
            1,
        )  # L1451-1463

    # Rust L1583-1651
    def compute_backing_capacity_never_violates_post_mint_invariant(self):
        # Rust L1585-1588: reproduces the Lean counterexample
        # NavcoinVault.computeBackingCapacity_floor_violates_invariant_default_scale.
        net_assets_usd_e8 = 100_000_000  # L1589
        supply_atoms = DEFAULT_UNIT_SCALE - 1  # L1590
        nav_floor_usd_e8 = 100_000_000  # L1591
        self.assertTrue(post_mint_backing_invariant_holds(
            net_assets_usd_e8,
            supply_atoms,
            nav_floor_usd_e8,
        ))  # L1592-1597
        capacity = compute_backing_capacity(net_assets_usd_e8, supply_atoms,
                                            nav_floor_usd_e8)  # L1598-1599
        self.assertEqual(capacity.backing_required_usd_e8, 100_000_000)  # L1600
        self.assertEqual(capacity.verified_capacity_remaining_usd_e8, 0)  # L1601
        self.assertEqual(capacity.verified_capacity_remaining_atoms, 0)  # L1602
        self.assertTrue(post_mint_backing_invariant_holds(
            net_assets_usd_e8,
            supply_atoms + capacity.verified_capacity_remaining_atoms,
            nav_floor_usd_e8,
        ))  # L1603-1608
        # Rust L1609-1611: Legacy rounding, kept for envelopes finalized before
        # navcoin_vault_safety_v1, reports 10^10 atoms here.
        legacy = compute_backing_capacity_with_rounding(
            net_assets_usd_e8,
            supply_atoms,
            nav_floor_usd_e8,
            DEFAULT_UNIT_SCALE,
            RequirementRounding.Legacy,
        )  # L1612-1619
        self.assertEqual(legacy.backing_required_usd_e8, 99_999_999)  # L1620
        self.assertEqual(legacy.verified_capacity_remaining_atoms, 10_000_000_000)  # L1621
        self.assertFalse(post_mint_backing_invariant_holds(
            net_assets_usd_e8,
            supply_atoms + 2,
            nav_floor_usd_e8,
        ))  # L1622-1627

        # Rust L1629-1650: the same three inputs, the same guard.
        for (a, s, f, u) in [
            (100_000_001, DEFAULT_UNIT_SCALE - 1, 100_000_000, DEFAULT_UNIT_SCALE),
            (1_000_000, 999_999, 1_000_001, 1_000_000),
            (500, 333, 3, 2),
        ]:  # L1630-1639
            with self.subTest(a=a, s=s, f=f, u=u):
                if post_mint_backing_invariant_holds_with_unit_scale(a, s, f, u):  # L1640
                    cap = compute_backing_capacity_with_unit_scale(a, s, f, u)  # L1641
                    self.assertTrue(post_mint_backing_invariant_holds_with_unit_scale(
                        a,
                        s + cap.verified_capacity_remaining_atoms,
                        f,
                        u,
                    ))  # L1642-1648

    # Rust L1653-1689
    def alignment_reserve_requirement_rounds_up_from_vault_safety_v1(self):
        # Rust L1655-1656: 333 atoms at a $0.01 floor with unit scale 1000 is
        # 0.333 USD-e8; 1% of 1_000_001 USD-e8 is 10_000.01.
        for (rounding, portfolio, minimum, decayed) in [
            (RequirementRounding.Legacy, 3_330, 10_000, 899_999),
            (RequirementRounding.VaultSafeV1, 3_330, 10_001, 900_000),
        ]:  # L1657-1660
            with self.subTest(rounding=rounding.name):
                self.assertEqual(
                    compute_portfolio_floor_value_usd_e8(333, 10_000, 1_000, rounding),
                    portfolio,
                )  # L1661-1664
                self.assertEqual(
                    compute_portfolio_floor_value_usd_e8(333, 1, 1_000, rounding),
                    0 if rounding == RequirementRounding.Legacy else 1,
                )  # L1665-1668
                params = AlignmentReserveParams(
                    policy_min_usd_e8=0,
                    min_alignment_bps=100,
                    stress_repeat_factor_14d=0,
                    stress_repeat_factor_90d=0,
                    stale_epochs_allowed=0,
                    max_decay_per_epoch_bps=1_000,
                )  # L1669-1676
                requirement = compute_alignment_reserve_requirement_with_rounding(
                    1_000_001,
                    [0],
                    [0],
                    params,
                    999_999,
                    rounding,
                )  # L1677-1685
                self.assertEqual(requirement.minimum_alignment_reserve_usd_e8,
                                 minimum)  # L1686
                self.assertEqual(requirement.required_alignment_reserve_next_usd_e8,
                                 decayed)  # L1687


# No Rust lines: unittest load_tests hook, since the Rust names lack the "test" prefix.
def load_tests(loader, tests, pattern):
    return unittest.TestSuite(MarketPolicyRustTests(name) for name in RUST_TEST_NAMES)


if __name__ == "__main__":
    unittest.main()
