"""Pure-arithmetic port of crates/execution/src/market_policy.rs.

Source: github.com/postfiatorg/postfiatl1v2, commit
2449b304bb087eac56c1e31291bc5eea5d4d7a68 (1,690 lines). Standard library only.
PostFiat L1 is licensed MIT OR Apache-2.0 (Copyright (c) PostFiat contributors);
this port is offered under the same terms.
Every function carries a one-line comment with the Rust line range it ports.

Integer model
-------------
* Every Rust integer on the ported paths is u128, except two usize values in
  pct_bps (L711-727); this port takes usize as 64-bit. There is no i128 in the
  file, and u64 appears only in the replay path that is left out.
* No step widens past u128 (the Rust file has no U256): mul_div_floor and
  mul_div_ceil multiply in u128 with checked_mul and fail with Overflow when
  x * y >= 2**128, even when the final quotient would fit.
* Rust `Err(MarketPolicyError::X)` becomes `raise X`, where X subclasses
  MarketPolicyError (also reachable as MarketPolicyError.X). `Ok(())` is None.
* Rust's plain `+`, `-`, `/` and `%` never fail on the ported paths because a
  guard precedes each one. They go through _add_guarded, _sub_guarded,
  _div_guarded and _rem_guarded, which raise RustPanic (the debug-build panic)
  if a guard were ever wrong; a release build would wrap instead.
* Arguments are checked to be u128 on entry (TypeError or ValueError), which
  Rust enforces at compile time. Those are not MarketPolicyError.

Left out (they need the EVM evidence bundle types from postfiat_types):
replay_evm_venue_evidence (L195-327), checkpoint_covers_pool_state (L899-908),
exact_constant_product_pool_state (L910-928), VenueEvidenceReplayConfig and
VenueEvidenceReplayReport (L128-152). The slippage-limit rule the replay
applies is copied on its own as slippage_limit_rule and
slippage_rule_excludes_observation (end of this file).
"""

import enum
from dataclasses import dataclass, fields

__all__ = [
    "BPS", "USD_SCALE", "DEFAULT_UNIT_SCALE", "WEIGHT_DENOM",
    "DISCOUNT_TIME_WEIGHT", "DISCOUNT_VOLUME_WEIGHT", "DISCOUNT_SEVERITY_WEIGHT",
    "MAX_DISCOUNT_RESPONSE_BPS", "PREMIUM_TIME_WEIGHT", "PREMIUM_VOLUME_WEIGHT",
    "PREMIUM_SEVERITY_WEIGHT", "MAX_PREMIUM_RESPONSE_BPS", "U128_MAX", "USIZE_MAX",
    "MarketPolicyError", "DivisionByZero", "EmptyValues", "EvidenceRootMismatch",
    "InvalidBps", "InvalidEvidence", "InvalidWindow", "IneligibleEvidence",
    "Overflow", "SlippageLimitExceeded", "RustPanic",
    "NavFloor", "BackingCapacity", "AlignmentReserveParams",
    "AlignmentReserveRequirement", "ResponseCurveMetrics", "ResponseCurveWeights",
    "VenueObservation", "VenueMetrics", "ConstantProductPoolState", "PriceMove",
    "ReserveDeployLimits", "ReserveDeployCap", "MintCapLimits", "MintCap",
    "RequirementRounding", "VenueSide",
    "constant_product_spot_price_usd_e8", "quote_cost_to_reach_price_usd_e8",
    "mul_div_floor", "mul_div_ceil", "compute_nav_floor",
    "compute_nav_floor_with_unit_scale", "compute_backing_capacity",
    "compute_backing_capacity_with_unit_scale",
    "compute_backing_capacity_with_rounding",
    "compute_portfolio_floor_value_usd_e8", "post_mint_backing_invariant_holds",
    "post_mint_backing_invariant_holds_with_unit_scale",
    "compute_discount_boundary", "compute_premium_boundary",
    "discount_frequency_time_bps", "discount_frequency_volume_bps",
    "discount_severity_bps", "premium_frequency_time_bps",
    "premium_frequency_volume_bps", "premium_severity_bps",
    "compute_discount_metrics", "compute_premium_metrics", "pct_bps",
    "compute_alignment_reserve_requirement",
    "compute_alignment_reserve_requirement_with_rounding",
    "compute_response_curve", "bootstrap_discount_response_weights",
    "bootstrap_premium_response_weights", "compute_discount_response_bps",
    "compute_premium_response_bps", "compute_reserve_deploy_cap",
    "compute_mint_cap", "integer_sqrt_ceil", "integer_sqrt_floor",
    "compute_venue_metrics", "check_bps",
    "slippage_limit_rule", "slippage_rule_excludes_observation",
]

# Rust L7-18: public constants (all u128).
BPS = 10_000
USD_SCALE = 100_000_000
DEFAULT_UNIT_SCALE = 1_000_000_000_000_000_000
WEIGHT_DENOM = 100
DISCOUNT_TIME_WEIGHT = 25
DISCOUNT_VOLUME_WEIGHT = 15
DISCOUNT_SEVERITY_WEIGHT = 150
MAX_DISCOUNT_RESPONSE_BPS = 2_500
PREMIUM_TIME_WEIGHT = 2
PREMIUM_VOLUME_WEIGHT = 1
PREMIUM_SEVERITY_WEIGHT = 10
MAX_PREMIUM_RESPONSE_BPS = 1_500

# Type bounds (Rust std): u128::MAX, and usize::MAX on a 64-bit target.
U128_MAX = (1 << 128) - 1
USIZE_MAX = (1 << 64) - 1


# ---------------------------------------------------------------------------
# Errors: Rust L20-53
# ---------------------------------------------------------------------------

class MarketPolicyError(Exception):
    """Base of the Rust enum MarketPolicyError (L20-31). Raise a variant."""

    rust_message = "market policy error"

    # Rust L33-51: the variant's Display text is the default message.
    def __init__(self, *args):
        super().__init__(*(args or (self.rust_message,)))


class DivisionByZero(MarketPolicyError):
    """Rust L22, Display L36."""
    rust_message = "market policy division by zero"


class EmptyValues(MarketPolicyError):
    """Rust L23, Display L37."""
    rust_message = "market policy percentile requires values"


class EvidenceRootMismatch(MarketPolicyError):
    """Rust L24, Display L38. Raised only by the replay path (not ported)."""
    rust_message = "market policy evidence root mismatch"


class InvalidBps(MarketPolicyError):
    """Rust L25, Display L39."""
    rust_message = "market policy bps value exceeds 10000"


class InvalidEvidence(MarketPolicyError):
    """Rust L26, Display L40. Raised only by the replay path (not ported)."""
    rust_message = "market policy evidence bundle is invalid"


class InvalidWindow(MarketPolicyError):
    """Rust L27, Display L41."""
    rust_message = "market policy venue window is invalid"


class IneligibleEvidence(MarketPolicyError):
    """Rust L28, Display L42-44. Raised only by the replay path (not ported)."""
    rust_message = "market policy evidence is ineligible for automatic caps"


class Overflow(MarketPolicyError):
    """Rust L29, Display L45."""
    rust_message = "market policy arithmetic overflow"


class SlippageLimitExceeded(MarketPolicyError):
    """Rust L30, Display L46-48."""
    rust_message = "market policy quote exceeds slippage limit"


for _variant in (DivisionByZero, EmptyValues, EvidenceRootMismatch, InvalidBps,
                 InvalidEvidence, InvalidWindow, IneligibleEvidence, Overflow,
                 SlippageLimitExceeded):
    setattr(MarketPolicyError, _variant.__name__, _variant)
del _variant


class RustPanic(RuntimeError):
    """Where Rust would panic (debug build) on plain u128/usize arithmetic.

    Unreachable on every ported path: each plain op sits behind a guard named
    at its call site. Deliberately not a MarketPolicyError (Rust has no Err).
    """


# ---------------------------------------------------------------------------
# u128 helpers (Rust std semantics). All operands and results are u128.
# ---------------------------------------------------------------------------

# No Rust lines: the u128 parameter type that Rust checks at compile time.
def _u128(value, name="value"):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("%s must be int (Rust u128), got %s"
                        % (name, type(value).__name__))
    if value < 0 or value > U128_MAX:
        raise ValueError("%s is outside the u128 range: %d" % (name, value))
    return value


# std u128::checked_add(..).ok_or(Overflow), used at L409, L821-824, L939, L984-1014.
def _checked_add(a, b):
    result = a + b
    if result > U128_MAX:
        raise Overflow()
    return result


# std u128::checked_mul(..).ok_or(Overflow), used at L368-370, L397, L404, L564-569, L764-775, L809-820, L932-934, L1008-1011.
def _checked_mul(a, b):
    result = a * b
    if result > U128_MAX:
        raise Overflow()
    return result


# std u128::checked_sub(..).ok_or(error), used at L379-381 (InvalidBps) and L723-724 (Overflow).
def _checked_sub(a, b, error):
    if b > a:
        raise error()
    return a - b


# std u128::saturating_sub, used at L387-389 and L520-521.
def _saturating_sub(a, b):
    return a - b if a > b else 0


# std u128::abs_diff, used at L361 (exact in u128, cannot fail).
def _abs_diff(a, b):
    return a - b if a >= b else b - a


# Plain u128/usize `-` (debug panic on underflow), used at L378, L578, L726, L788, L950, L954, L993, L996.
def _sub_guarded(a, b):
    if b > a:
        raise RustPanic("attempt to subtract with overflow")
    return a - b


# Plain u128 `+` (debug panic on overflow), used at L586 and L950.
def _add_guarded(a, b):
    result = a + b
    if result > U128_MAX:
        raise RustPanic("attempt to add with overflow")
    return result


# Plain u128 `/` (panics on a zero divisor), used at L397, L405, L825, L950, L951, L1027.
def _div_guarded(a, b):
    if b == 0:
        raise RustPanic("attempt to divide by zero")
    return a // b


# Plain u128 `%` (panics on a zero divisor), used at L406.
def _rem_guarded(a, b):
    if b == 0:
        raise RustPanic("attempt to calculate the remainder with a divisor of zero")
    return a % b


# No Rust lines: shared u128 field check for the Copy structs below.
class _U128Struct:
    # No Rust lines: Rust types every field as u128 at compile time.
    def __post_init__(self):
        for field in fields(self):
            _u128(getattr(self, field.name),
                  "%s.%s" % (type(self).__name__, field.name))


# No Rust lines: checks an argument has the Rust struct type.
def _expect(value, cls, name):
    if not isinstance(value, cls):
        raise TypeError("%s must be %s, got %s"
                        % (name, cls.__name__, type(value).__name__))
    return value


# ---------------------------------------------------------------------------
# Structs and enums: Rust L55-193, L461-489, L960-964
# ---------------------------------------------------------------------------

# Rust L55-59
@dataclass(frozen=True)
class NavFloor(_U128Struct):
    nav_per_unit_usd_e8: int
    nav_floor_usd_e8: int


# Rust L61-66
@dataclass(frozen=True)
class BackingCapacity(_U128Struct):
    backing_required_usd_e8: int
    verified_capacity_remaining_usd_e8: int
    verified_capacity_remaining_atoms: int


# Rust L68-76
@dataclass(frozen=True)
class AlignmentReserveParams(_U128Struct):
    policy_min_usd_e8: int
    min_alignment_bps: int
    stress_repeat_factor_14d: int
    stress_repeat_factor_90d: int
    stale_epochs_allowed: int
    max_decay_per_epoch_bps: int


# Rust L78-86
@dataclass(frozen=True)
class AlignmentReserveRequirement(_U128Struct):
    minimum_alignment_reserve_usd_e8: int
    stress_support_need_14d_usd_e8: int
    stress_support_need_90d_usd_e8: int
    latency_buffer_usd_e8: int
    raw_required_alignment_reserve_usd_e8: int
    required_alignment_reserve_next_usd_e8: int


# Rust L88-93
@dataclass(frozen=True)
class ResponseCurveMetrics(_U128Struct):
    frequency_time_bps: int
    frequency_volume_bps: int
    severity_bps: int


# Rust L95-101
@dataclass(frozen=True)
class ResponseCurveWeights(_U128Struct):
    time_weight: int
    volume_weight: int
    severity_weight: int
    max_response_bps: int


# Rust L103-108
@dataclass(frozen=True)
class VenueObservation(_U128Struct):
    dt_seconds: int
    price_usd_e8: int
    volume_usd_e8: int


# Rust L110-116
@dataclass(frozen=True)
class VenueMetrics(_U128Struct):
    breach_time_seconds: int
    frequency_time_bps: int
    frequency_volume_bps: int
    severity_bps: int

    # Rust L118-126
    def response_curve_metrics(self):
        return ResponseCurveMetrics(
            frequency_time_bps=self.frequency_time_bps,
            frequency_volume_bps=self.frequency_volume_bps,
            severity_bps=self.severity_bps,
        )


# Rust L154-160
@dataclass(frozen=True)
class ConstantProductPoolState(_U128Struct):
    base_reserve_atoms: int
    quote_reserve_usd_e8: int
    unit_scale: int
    fee_bps: int


# Rust L162-166 (private in Rust)
class PriceMove(enum.Enum):
    RaiseWithQuote = "RaiseWithQuote"
    LowerWithBase = "LowerWithBase"


# Rust L168-174
@dataclass(frozen=True)
class ReserveDeployLimits(_U128Struct):
    available_alignment_reserve_usd_e8: int
    venue_policy_cap_usd_e8: int
    depth_limited_cap_usd_e8: int
    cooldown_limited_cap_usd_e8: int


# Rust L176-180
@dataclass(frozen=True)
class ReserveDeployCap(_U128Struct):
    response_cap_usd_e8: int
    reserve_deploy_cap_usd_e8: int


# Rust L182-187
@dataclass(frozen=True)
class MintCapLimits(_U128Struct):
    policy_max_mint_atoms: int
    venue_bid_depth_atoms: int
    cooldown_mint_atoms: int


# Rust L189-193
@dataclass(frozen=True)
class MintCap(_U128Struct):
    market_response_mint_atoms: int
    mint_cap_atoms: int


# Rust L461-489. No Default impl in Rust; the wrappers below hard-code VaultSafeV1.
class RequirementRounding(enum.Enum):
    """Legacy rounds each requirement down (mul_div_floor); VaultSafeV1 up (mul_div_ceil)."""

    Legacy = "Legacy"
    VaultSafeV1 = "VaultSafeV1"

    # Rust L475-481
    @classmethod
    def for_vault_safety_v1(cls, active):
        _expect(active, bool, "active")
        if active:
            return cls.VaultSafeV1
        return cls.Legacy

    # Rust L483-488
    def requirement(self, x, y, z):
        if self is RequirementRounding.Legacy:
            return mul_div_floor(x, y, z)
        if self is RequirementRounding.VaultSafeV1:
            return mul_div_ceil(x, y, z)
        raise TypeError("unknown RequirementRounding")  # Rust match is exhaustive


# Rust L960-964 (private in Rust)
class VenueSide(enum.Enum):
    Discount = "Discount"
    Premium = "Premium"


# ---------------------------------------------------------------------------
# Pool math: Rust L329-411
# ---------------------------------------------------------------------------

# Rust L329-340
def constant_product_spot_price_usd_e8(pool):
    _expect(pool, ConstantProductPoolState, "pool")
    if pool.base_reserve_atoms == 0 or pool.unit_scale == 0:  # L332-334
        raise DivisionByZero()
    # L335-339: quote_reserve * unit_scale in u128 (checked), floor-divided by base_reserve.
    return mul_div_floor(pool.quote_reserve_usd_e8, pool.unit_scale,
                         pool.base_reserve_atoms)


# Rust L342-391
def quote_cost_to_reach_price_usd_e8(pool, target_price_usd_e8, slippage_limit_bps):
    _expect(pool, ConstantProductPoolState, "pool")
    _u128(target_price_usd_e8, "target_price_usd_e8")
    _u128(slippage_limit_bps, "slippage_limit_bps")
    check_bps(slippage_limit_bps)  # L347
    check_bps(pool.fee_bps)  # L348
    if target_price_usd_e8 == 0:  # L349-351
        raise DivisionByZero()
    current_price = constant_product_spot_price_usd_e8(pool)  # L352, u128
    if current_price == target_price_usd_e8:  # L353-355: no slippage test
        return 0
    if current_price < target_price_usd_e8:  # L356-360
        price_move = PriceMove.RaiseWithQuote
    else:
        price_move = PriceMove.LowerWithBase
    price_delta = _abs_diff(current_price, target_price_usd_e8)  # L361, u128
    # L362: ceil(price_delta * BPS / current_price), product in u128 (checked).
    move_bps = mul_div_ceil(price_delta, BPS, current_price)
    if move_bps > slippage_limit_bps:  # L363-365, strict >
        raise SlippageLimitExceeded()

    # L367-370: base_reserve * quote_reserve in u128 (checked).
    invariant = _checked_mul(pool.base_reserve_atoms, pool.quote_reserve_usd_e8)
    # L371: target_price * invariant in u128 (checked), floor-divided by unit_scale.
    target_quote_square = mul_div_floor(target_price_usd_e8, invariant, pool.unit_scale)
    target_quote_reserve = integer_sqrt_ceil(target_quote_square)  # L372, u128
    if price_move is PriceMove.RaiseWithQuote:  # L374-386
        if target_quote_reserve <= pool.quote_reserve_usd_e8:  # L375-377
            return 0
        # L378: plain u128 `-`, guarded by L375.
        quote_delta = _sub_guarded(target_quote_reserve, pool.quote_reserve_usd_e8)
        # L379-381: BPS - fee_bps (checked; InvalidBps, unreachable after L348).
        effective_input_bps = _checked_sub(BPS, pool.fee_bps, InvalidBps)
        if effective_input_bps == 0:  # L382-384
            raise DivisionByZero()
        # L385: ceil(quote_delta * BPS / effective_input_bps), u128 (checked).
        return mul_div_ceil(quote_delta, BPS, effective_input_bps)
    # L387-389 LowerWithBase: quote_reserve.saturating_sub(target_quote_reserve), u128.
    return _saturating_sub(pool.quote_reserve_usd_e8, target_quote_reserve)


# Rust L393-398
def mul_div_floor(x, y, z):
    _u128(x, "x")
    _u128(y, "y")
    _u128(z, "z")
    if z == 0:  # L394-396: checked before the multiply
        raise DivisionByZero()
    # L397: x * y in u128 (checked_mul, no widening), then u128 floor division.
    return _div_guarded(_checked_mul(x, y), z)


# Rust L400-411
def mul_div_ceil(x, y, z):
    _u128(x, "x")
    _u128(y, "y")
    _u128(z, "z")
    if z == 0:  # L401-403
        raise DivisionByZero()
    product = _checked_mul(x, y)  # L404: u128 checked_mul, no widening
    quotient = _div_guarded(product, z)  # L405: u128 floor division
    if _rem_guarded(product, z) == 0:  # L406-407
        return quotient
    return _checked_add(quotient, 1)  # L409: u128 checked_add


# ---------------------------------------------------------------------------
# NAV floor and backing: Rust L413-571
# ---------------------------------------------------------------------------

# Rust L413-424
def compute_nav_floor(verified_net_assets_usd_e8, valid_global_supply_atoms,
                      floor_factor_bps):
    return compute_nav_floor_with_unit_scale(
        verified_net_assets_usd_e8,
        valid_global_supply_atoms,
        floor_factor_bps,
        DEFAULT_UNIT_SCALE,
    )


# Rust L426-446
def compute_nav_floor_with_unit_scale(verified_net_assets_usd_e8,
                                      valid_global_supply_atoms,
                                      floor_factor_bps, unit_scale):
    _u128(verified_net_assets_usd_e8, "verified_net_assets_usd_e8")
    _u128(valid_global_supply_atoms, "valid_global_supply_atoms")
    _u128(floor_factor_bps, "floor_factor_bps")
    _u128(unit_scale, "unit_scale")
    check_bps(floor_factor_bps)  # L432
    if valid_global_supply_atoms == 0 or unit_scale == 0:  # L433-435
        raise DivisionByZero()
    # L436-440: net_assets * unit_scale (u128, checked) // supply.
    nav_per_unit_usd_e8 = mul_div_floor(verified_net_assets_usd_e8, unit_scale,
                                        valid_global_supply_atoms)
    # L441: nav_per_unit * floor_factor_bps (u128, checked) // BPS.
    nav_floor_usd_e8 = mul_div_floor(nav_per_unit_usd_e8, floor_factor_bps, BPS)
    return NavFloor(nav_per_unit_usd_e8=nav_per_unit_usd_e8,
                    nav_floor_usd_e8=nav_floor_usd_e8)


# Rust L448-459 (VaultSafeV1 rounding, through L493-506)
def compute_backing_capacity(verified_net_assets_usd_e8, valid_global_supply_atoms,
                             nav_floor_usd_e8):
    return compute_backing_capacity_with_unit_scale(
        verified_net_assets_usd_e8,
        valid_global_supply_atoms,
        nav_floor_usd_e8,
        DEFAULT_UNIT_SCALE,
    )


# Rust L491-506 (hard-codes RequirementRounding::VaultSafeV1 at L504)
def compute_backing_capacity_with_unit_scale(verified_net_assets_usd_e8,
                                             valid_global_supply_atoms,
                                             nav_floor_usd_e8, unit_scale):
    return compute_backing_capacity_with_rounding(
        verified_net_assets_usd_e8,
        valid_global_supply_atoms,
        nav_floor_usd_e8,
        unit_scale,
        RequirementRounding.VaultSafeV1,
    )


# Rust L508-532
def compute_backing_capacity_with_rounding(verified_net_assets_usd_e8,
                                           valid_global_supply_atoms,
                                           nav_floor_usd_e8, unit_scale, rounding):
    _u128(verified_net_assets_usd_e8, "verified_net_assets_usd_e8")
    _u128(valid_global_supply_atoms, "valid_global_supply_atoms")
    _u128(nav_floor_usd_e8, "nav_floor_usd_e8")
    _u128(unit_scale, "unit_scale")
    _expect(rounding, RequirementRounding, "rounding")
    if nav_floor_usd_e8 == 0 or unit_scale == 0:  # L515-517
        raise DivisionByZero()
    # L518-519: supply * nav_floor (u128, checked) / unit_scale, floor (Legacy) or ceil (VaultSafeV1).
    backing_required_usd_e8 = rounding.requirement(valid_global_supply_atoms,
                                                   nav_floor_usd_e8, unit_scale)
    # L520-521: u128 saturating_sub.
    verified_capacity_remaining_usd_e8 = _saturating_sub(verified_net_assets_usd_e8,
                                                         backing_required_usd_e8)
    # L522-526: remaining * unit_scale (u128, checked) // nav_floor; always floor.
    verified_capacity_remaining_atoms = mul_div_floor(
        verified_capacity_remaining_usd_e8, unit_scale, nav_floor_usd_e8)
    return BackingCapacity(
        backing_required_usd_e8=backing_required_usd_e8,
        verified_capacity_remaining_usd_e8=verified_capacity_remaining_usd_e8,
        verified_capacity_remaining_atoms=verified_capacity_remaining_atoms,
    )


# Rust L534-543
def compute_portfolio_floor_value_usd_e8(valid_global_supply_atoms, nav_floor_usd_e8,
                                         unit_scale, rounding):
    _expect(rounding, RequirementRounding, "rounding")
    # L542: supply * nav_floor (u128, checked) / unit_scale, floor or ceil.
    return rounding.requirement(valid_global_supply_atoms, nav_floor_usd_e8, unit_scale)


# Rust L545-556
def post_mint_backing_invariant_holds(verified_net_assets_after_usd_e8,
                                      valid_global_supply_after_atoms,
                                      nav_floor_usd_e8):
    return post_mint_backing_invariant_holds_with_unit_scale(
        verified_net_assets_after_usd_e8,
        valid_global_supply_after_atoms,
        nav_floor_usd_e8,
        DEFAULT_UNIT_SCALE,
    )


# Rust L558-571
def post_mint_backing_invariant_holds_with_unit_scale(verified_net_assets_after_usd_e8,
                                                      valid_global_supply_after_atoms,
                                                      nav_floor_usd_e8, unit_scale):
    _u128(verified_net_assets_after_usd_e8, "verified_net_assets_after_usd_e8")
    _u128(valid_global_supply_after_atoms, "valid_global_supply_after_atoms")
    _u128(nav_floor_usd_e8, "nav_floor_usd_e8")
    _u128(unit_scale, "unit_scale")
    # L564-566: net_assets * unit_scale, u128 checked_mul.
    lhs = _checked_mul(verified_net_assets_after_usd_e8, unit_scale)
    # L567-569: supply * nav_floor, u128 checked_mul.
    rhs = _checked_mul(valid_global_supply_after_atoms, nav_floor_usd_e8)
    return lhs >= rhs  # L570


# ---------------------------------------------------------------------------
# Boundaries and venue metrics: Rust L573-709, L966-1036
# ---------------------------------------------------------------------------

# Rust L573-579
def compute_discount_boundary(nav_floor_usd_e8, discount_trigger_bps):
    _u128(nav_floor_usd_e8, "nav_floor_usd_e8")
    _u128(discount_trigger_bps, "discount_trigger_bps")
    check_bps(discount_trigger_bps)  # L577
    # L578: plain u128 `BPS - trigger` (guarded by L577), then nav * that (u128, checked) // BPS.
    return mul_div_floor(nav_floor_usd_e8, _sub_guarded(BPS, discount_trigger_bps), BPS)


# Rust L581-587
def compute_premium_boundary(nav_floor_usd_e8, premium_trigger_bps):
    _u128(nav_floor_usd_e8, "nav_floor_usd_e8")
    _u128(premium_trigger_bps, "premium_trigger_bps")
    check_bps(premium_trigger_bps)  # L585
    # L586: plain u128 `BPS + trigger` (at most 20,000), then nav * that (u128, checked) // BPS.
    return mul_div_floor(nav_floor_usd_e8, _add_guarded(BPS, premium_trigger_bps), BPS)


# Rust L589-602
def discount_frequency_time_bps(observations, nav_floor_usd_e8, discount_trigger_bps,
                                window_seconds):
    return compute_discount_metrics(observations, nav_floor_usd_e8,
                                    discount_trigger_bps, window_seconds).frequency_time_bps


# Rust L604-617
def discount_frequency_volume_bps(observations, nav_floor_usd_e8, discount_trigger_bps,
                                  window_seconds):
    return compute_discount_metrics(observations, nav_floor_usd_e8,
                                    discount_trigger_bps, window_seconds).frequency_volume_bps


# Rust L619-632
def discount_severity_bps(observations, nav_floor_usd_e8, discount_trigger_bps,
                          window_seconds):
    return compute_discount_metrics(observations, nav_floor_usd_e8,
                                    discount_trigger_bps, window_seconds).severity_bps


# Rust L634-647
def premium_frequency_time_bps(observations, nav_floor_usd_e8, premium_trigger_bps,
                               window_seconds):
    return compute_premium_metrics(observations, nav_floor_usd_e8,
                                   premium_trigger_bps, window_seconds).frequency_time_bps


# Rust L649-662
def premium_frequency_volume_bps(observations, nav_floor_usd_e8, premium_trigger_bps,
                                 window_seconds):
    return compute_premium_metrics(observations, nav_floor_usd_e8,
                                   premium_trigger_bps, window_seconds).frequency_volume_bps


# Rust L664-677
def premium_severity_bps(observations, nav_floor_usd_e8, premium_trigger_bps,
                         window_seconds):
    return compute_premium_metrics(observations, nav_floor_usd_e8,
                                   premium_trigger_bps, window_seconds).severity_bps


# Rust L679-693
def compute_discount_metrics(observations, nav_floor_usd_e8, discount_trigger_bps,
                             window_seconds):
    # L685: boundary first, so InvalidBps / Overflow here precede L973's DivisionByZero.
    discount_boundary = compute_discount_boundary(nav_floor_usd_e8, discount_trigger_bps)
    return compute_venue_metrics(observations, nav_floor_usd_e8, discount_boundary,
                                 window_seconds, VenueSide.Discount)


# Rust L695-709
def compute_premium_metrics(observations, nav_floor_usd_e8, premium_trigger_bps,
                            window_seconds):
    premium_boundary = compute_premium_boundary(nav_floor_usd_e8, premium_trigger_bps)  # L701
    return compute_venue_metrics(observations, nav_floor_usd_e8, premium_boundary,
                                 window_seconds, VenueSide.Premium)


# Rust L966-1036 (private in Rust)
def compute_venue_metrics(observations, nav_floor_usd_e8, boundary_usd_e8,
                          window_seconds, side):
    observations = [_expect(o, VenueObservation, "observations[]") for o in observations]
    _u128(nav_floor_usd_e8, "nav_floor_usd_e8")
    _u128(boundary_usd_e8, "boundary_usd_e8")
    _u128(window_seconds, "window_seconds")
    _expect(side, VenueSide, "side")
    if nav_floor_usd_e8 == 0 or window_seconds == 0:  # L973-975
        raise DivisionByZero()

    total_time_seconds = 0  # L977, u128
    breach_time_seconds = 0  # L978, u128
    total_volume_usd_e8 = 0  # L979, u128
    breach_volume_usd_e8 = 0  # L980, u128
    severity_time_weighted_bps = 0  # L981, u128

    for observation in observations:  # L983
        # L984-989: totals count every observation, before the side test.
        total_time_seconds = _checked_add(total_time_seconds, observation.dt_seconds)
        total_volume_usd_e8 = _checked_add(total_volume_usd_e8, observation.volume_usd_e8)

        if side is VenueSide.Discount and observation.price_usd_e8 < boundary_usd_e8:
            # L992-994: plain u128 `-`, guarded by the strict < in the match guard.
            excess_usd_e8 = _sub_guarded(boundary_usd_e8, observation.price_usd_e8)
        elif side is VenueSide.Premium and observation.price_usd_e8 > boundary_usd_e8:
            # L995-997: plain u128 `-`, guarded by the strict >.
            excess_usd_e8 = _sub_guarded(observation.price_usd_e8, boundary_usd_e8)
        else:
            continue  # L998: price at the boundary is not a breach

        breach_time_seconds = _checked_add(breach_time_seconds,
                                           observation.dt_seconds)  # L1001-1003
        breach_volume_usd_e8 = _checked_add(breach_volume_usd_e8,
                                            observation.volume_usd_e8)  # L1004-1006
        # L1007: excess * BPS (u128, checked) // nav_floor.
        excess_bps = mul_div_floor(excess_usd_e8, BPS, nav_floor_usd_e8)
        weighted_severity = _checked_mul(observation.dt_seconds, excess_bps)  # L1008-1011
        severity_time_weighted_bps = _checked_add(severity_time_weighted_bps,
                                                  weighted_severity)  # L1012-1014

    if total_time_seconds > window_seconds:  # L1017-1019: after the loop
        raise InvalidWindow()

    # L1021: breach_time * BPS (u128, checked) // window_seconds.
    frequency_time_bps = mul_div_floor(breach_time_seconds, BPS, window_seconds)
    # L1022-1023: breach_volume * BPS (u128, checked) // max(total_volume, 1).
    frequency_volume_bps = mul_div_floor(breach_volume_usd_e8, BPS,
                                         max(total_volume_usd_e8, 1))
    if breach_time_seconds == 0:  # L1024-1028
        severity_bps = 0
    else:
        # L1027: plain u128 `/`, guarded by the == 0 test; floor.
        severity_bps = _div_guarded(severity_time_weighted_bps, breach_time_seconds)

    return VenueMetrics(
        breach_time_seconds=breach_time_seconds,
        frequency_time_bps=frequency_time_bps,
        frequency_volume_bps=frequency_volume_bps,
        severity_bps=severity_bps,
    )


# ---------------------------------------------------------------------------
# Percentile and alignment reserve: Rust L711-802
# ---------------------------------------------------------------------------

# Rust L711-727
def pct_bps(values, q_bps):
    values = [_u128(v, "values[]") for v in values]
    _u128(q_bps, "q_bps")
    check_bps(q_bps)  # L712: before the empty check
    if not values:  # L713-715
        raise EmptyValues()
    sorted_values = sorted(values)  # L716-717: to_vec + sort_unstable (same result for integers)
    if q_bps == 0:  # L718-719
        one_based = 1
    else:
        # L721: `len() as u128` (usize -> u128, lossless), then ceil(q_bps * len / BPS) in u128.
        one_based = mul_div_ceil(q_bps, len(sorted_values), BPS)
    # L723-725: u128 checked_sub(1) -> Overflow, then `as usize` keeps the low
    # 64 bits (64-bit target assumed). one_based <= len here, so nothing is cut.
    index = _checked_sub(one_based, 1, Overflow) & USIZE_MAX
    # L726: plain usize `len - 1`, guarded by the empty check at L713.
    return sorted_values[min(index, _sub_guarded(len(sorted_values), 1))]


# Rust L729-747 (hard-codes RequirementRounding::VaultSafeV1 at L745)
def compute_alignment_reserve_requirement(portfolio_floor_value_usd_e8,
                                          cost_to_restore_14d_usd_e8,
                                          cost_to_restore_90d_usd_e8, params,
                                          previous_required_alignment_reserve_usd_e8):
    return compute_alignment_reserve_requirement_with_rounding(
        portfolio_floor_value_usd_e8,
        cost_to_restore_14d_usd_e8,
        cost_to_restore_90d_usd_e8,
        params,
        previous_required_alignment_reserve_usd_e8,
        RequirementRounding.VaultSafeV1,
    )


# Rust L749-802
def compute_alignment_reserve_requirement_with_rounding(
        portfolio_floor_value_usd_e8, cost_to_restore_14d_usd_e8,
        cost_to_restore_90d_usd_e8, params,
        previous_required_alignment_reserve_usd_e8, rounding):
    _u128(portfolio_floor_value_usd_e8, "portfolio_floor_value_usd_e8")
    _expect(params, AlignmentReserveParams, "params")
    _u128(previous_required_alignment_reserve_usd_e8,
          "previous_required_alignment_reserve_usd_e8")
    _expect(rounding, RequirementRounding, "rounding")
    cost_14d = list(cost_to_restore_14d_usd_e8)
    cost_90d = list(cost_to_restore_90d_usd_e8)
    check_bps(params.min_alignment_bps)  # L757
    check_bps(params.max_decay_per_epoch_bps)  # L758

    # L760-761: portfolio * min_alignment_bps (u128, checked) / BPS, floor or ceil.
    minimum_from_portfolio = rounding.requirement(portfolio_floor_value_usd_e8,
                                                  params.min_alignment_bps, BPS)
    # L762: u128 max.
    minimum_alignment_reserve_usd_e8 = max(params.policy_min_usd_e8, minimum_from_portfolio)

    # L764-767: pct_bps runs first (it is the argument), then u128 checked_mul.
    stress_support_need_14d_usd_e8 = _checked_mul(params.stress_repeat_factor_14d,
                                                  pct_bps(cost_14d, 9_900))
    # L768-771
    stress_support_need_90d_usd_e8 = _checked_mul(params.stress_repeat_factor_90d,
                                                  pct_bps(cost_90d, 9_500))
    # L772-775: the 14-day series again, at the 95th percentile.
    latency_buffer_usd_e8 = _checked_mul(params.stale_epochs_allowed,
                                         pct_bps(cost_14d, 9_500))

    # L777-780: u128 max chain.
    raw_required_alignment_reserve_usd_e8 = max(minimum_alignment_reserve_usd_e8,
                                                stress_support_need_14d_usd_e8,
                                                stress_support_need_90d_usd_e8,
                                                latency_buffer_usd_e8)

    # L782-792
    if raw_required_alignment_reserve_usd_e8 >= previous_required_alignment_reserve_usd_e8:
        required_alignment_reserve_next_usd_e8 = raw_required_alignment_reserve_usd_e8
    else:
        # L786-790: plain u128 `BPS - max_decay` (guarded by L758), then
        # previous * that (u128, checked) / BPS, floor or ceil.
        decayed_previous = rounding.requirement(
            previous_required_alignment_reserve_usd_e8,
            _sub_guarded(BPS, params.max_decay_per_epoch_bps),
            BPS,
        )
        required_alignment_reserve_next_usd_e8 = max(raw_required_alignment_reserve_usd_e8,
                                                     decayed_previous)  # L791

    return AlignmentReserveRequirement(
        minimum_alignment_reserve_usd_e8=minimum_alignment_reserve_usd_e8,
        stress_support_need_14d_usd_e8=stress_support_need_14d_usd_e8,
        stress_support_need_90d_usd_e8=stress_support_need_90d_usd_e8,
        latency_buffer_usd_e8=latency_buffer_usd_e8,
        raw_required_alignment_reserve_usd_e8=raw_required_alignment_reserve_usd_e8,
        required_alignment_reserve_next_usd_e8=required_alignment_reserve_next_usd_e8,
    )


# ---------------------------------------------------------------------------
# Response curve and caps: Rust L804-897
# ---------------------------------------------------------------------------

# Rust L804-826
def compute_response_curve(metrics, weights):
    _expect(metrics, ResponseCurveMetrics, "metrics")
    _expect(weights, ResponseCurveWeights, "weights")
    check_bps(weights.max_response_bps)  # L808 (the metric inputs are not bps-checked)
    time_component = _checked_mul(weights.time_weight,
                                  metrics.frequency_time_bps)  # L809-812, u128
    volume_component = _checked_mul(weights.volume_weight,
                                    metrics.frequency_volume_bps)  # L813-816, u128
    severity_component = _checked_mul(weights.severity_weight,
                                      metrics.severity_bps)  # L817-820, u128
    # L821-824: (time + volume) + severity, each a u128 checked_add.
    weighted_sum = _checked_add(_checked_add(time_component, volume_component),
                                severity_component)
    # L825: plain u128 `/ WEIGHT_DENOM` (floor, constant non-zero), then min with the cap.
    return min(_div_guarded(weighted_sum, WEIGHT_DENOM), weights.max_response_bps)


# Rust L828-835
def bootstrap_discount_response_weights():
    return ResponseCurveWeights(
        time_weight=DISCOUNT_TIME_WEIGHT,
        volume_weight=DISCOUNT_VOLUME_WEIGHT,
        severity_weight=DISCOUNT_SEVERITY_WEIGHT,
        max_response_bps=MAX_DISCOUNT_RESPONSE_BPS,
    )


# Rust L837-844
def bootstrap_premium_response_weights():
    return ResponseCurveWeights(
        time_weight=PREMIUM_TIME_WEIGHT,
        volume_weight=PREMIUM_VOLUME_WEIGHT,
        severity_weight=PREMIUM_SEVERITY_WEIGHT,
        max_response_bps=MAX_PREMIUM_RESPONSE_BPS,
    )


# Rust L846-850
def compute_discount_response_bps(metrics):
    return compute_response_curve(metrics, bootstrap_discount_response_weights())


# Rust L852-856
def compute_premium_response_bps(metrics):
    return compute_response_curve(metrics, bootstrap_premium_response_weights())


# Rust L858-876
def compute_reserve_deploy_cap(funded_alignment_reserve_usd_e8, discount_response_bps,
                               limits):
    _u128(funded_alignment_reserve_usd_e8, "funded_alignment_reserve_usd_e8")
    _u128(discount_response_bps, "discount_response_bps")
    _expect(limits, ReserveDeployLimits, "limits")
    check_bps(discount_response_bps)  # L863
    # L864-865: funded * response_bps (u128, checked) // BPS.
    response_cap_usd_e8 = mul_div_floor(funded_alignment_reserve_usd_e8,
                                        discount_response_bps, BPS)
    # L866-871: u128 min chain, in Rust's order.
    reserve_deploy_cap_usd_e8 = min(limits.available_alignment_reserve_usd_e8,
                                    limits.venue_policy_cap_usd_e8,
                                    response_cap_usd_e8,
                                    limits.depth_limited_cap_usd_e8,
                                    limits.cooldown_limited_cap_usd_e8)
    return ReserveDeployCap(response_cap_usd_e8=response_cap_usd_e8,
                            reserve_deploy_cap_usd_e8=reserve_deploy_cap_usd_e8)


# Rust L878-897
def compute_mint_cap(valid_global_supply_atoms, premium_response_bps,
                     verified_capacity_remaining_atoms, limits):
    _u128(valid_global_supply_atoms, "valid_global_supply_atoms")
    _u128(premium_response_bps, "premium_response_bps")
    _u128(verified_capacity_remaining_atoms, "verified_capacity_remaining_atoms")
    _expect(limits, MintCapLimits, "limits")
    check_bps(premium_response_bps)  # L884
    # L885-886: supply * response_bps (u128, checked) // BPS.
    market_response_mint_atoms = mul_div_floor(valid_global_supply_atoms,
                                               premium_response_bps, BPS)
    # L887-892: u128 min chain, in Rust's order.
    mint_cap_atoms = min(limits.policy_max_mint_atoms,
                         verified_capacity_remaining_atoms,
                         market_response_mint_atoms,
                         limits.venue_bid_depth_atoms,
                         limits.cooldown_mint_atoms)
    return MintCap(market_response_mint_atoms=market_response_mint_atoms,
                   mint_cap_atoms=mint_cap_atoms)


# ---------------------------------------------------------------------------
# Integer square roots and bps check: Rust L930-958, L1038-1043
# ---------------------------------------------------------------------------

# Rust L930-941 (private in Rust)
def integer_sqrt_ceil(value):
    _u128(value, "value")
    floor = integer_sqrt_floor(value)  # L931
    if _checked_mul(floor, floor) == value:  # L932-936: u128 checked_mul (floor < 2**64, never fails)
        return floor
    return _checked_add(floor, 1)  # L939: u128 checked_add


# Rust L943-958 (private in Rust): the binary search as written, not math.isqrt.
def integer_sqrt_floor(value):
    _u128(value, "value")
    if value < 2:  # L944-946
        return value
    low = 1  # L947, u128
    high = 1 << 64  # L948: `1u128 << 64`
    while low < high:  # L949
        # L950: plain u128 + and -; high <= 2**64, so no overflow; low < high, so no underflow.
        mid = _add_guarded(low, _div_guarded(_add_guarded(_sub_guarded(high, low), 1), 2))
        if mid <= _div_guarded(value, mid):  # L951: mid >= 2, u128 floor division
            low = mid  # L952
        else:
            high = _sub_guarded(mid, 1)  # L954: mid >= 2
    return low  # L957


# Rust L1038-1043 (private in Rust)
def check_bps(value):
    _u128(value, "value")
    if value > BPS:  # L1039-1041
        raise InvalidBps()
    return None  # L1042: Ok(())


# ---------------------------------------------------------------------------
# Slippage-limit rule of replay_evm_venue_evidence, on its own
# ---------------------------------------------------------------------------

# Rust L347, L349, L353-355, L361-365 (inside quote_cost_to_reach_price_usd_e8), as applied at L261-269 and L270-278
def slippage_limit_rule(current_price_usd_e8, target_price_usd_e8, slippage_limit_bps):
    """The slippage-limit rule that replay_evm_venue_evidence applies, on its own.

    Where it lives in Rust (market_policy.rs at 2449b304): L261-269 (discount
    side) and L270-278 (premium side) of replay_evm_venue_evidence call
    quote_cost_to_reach_price_usd_e8(pool, boundary, slippage_limit_bps) for an
    observation priced below the discount boundary or above the premium
    boundary, and skip the observation as ineligible when that call returns any
    Err (`.is_err()` at L263 and L272). The slippage part of that call is
    L361-365:

        price_delta = |current - target|                        L361, u128 abs_diff
        move_bps    = ceil(price_delta * 10_000 / current)      L362, mul_div_ceil, u128 checked
        move_bps > slippage_limit_bps -> SlippageLimitExceeded  L363-365, strict >

    The denominator is the current (observed) price, not the target and not
    the NAV floor. This function also keeps the checks of
    quote_cost_to_reach_price_usd_e8 that come before L361 and need no pool:
    check_bps(slippage_limit_bps) at L347 (InvalidBps), target == 0 at L349
    (DivisionByZero), and current == target at L353-355 (returns 0 with no
    slippage test). A current price of 0 raises DivisionByZero from
    mul_div_ceil (L401-403).

    It leaves out check_bps(pool.fee_bps) (L348), the spot-price computation
    (L352) and the reserve math after L365, which can still fail (for example
    Overflow at L367-371). Under `.is_err()` those failures also make an
    observation ineligible, so passing this rule is necessary but not
    sufficient for eligibility in the replay. For the whole L261-278 test on a
    constant-product pool, use slippage_rule_excludes_observation.

    Returns move_bps (0 when current == target). Raises SlippageLimitExceeded
    when move_bps > slippage_limit_bps.
    """
    _u128(current_price_usd_e8, "current_price_usd_e8")
    _u128(target_price_usd_e8, "target_price_usd_e8")
    _u128(slippage_limit_bps, "slippage_limit_bps")
    check_bps(slippage_limit_bps)  # L347
    if target_price_usd_e8 == 0:  # L349-351
        raise DivisionByZero()
    if current_price_usd_e8 == target_price_usd_e8:  # L353-355
        return 0
    price_delta = _abs_diff(current_price_usd_e8, target_price_usd_e8)  # L361
    move_bps = mul_div_ceil(price_delta, BPS, current_price_usd_e8)  # L362
    if move_bps > slippage_limit_bps:  # L363-365
        raise SlippageLimitExceeded()
    return move_bps


# Rust L261-278 (the two slippage branches of replay_evm_venue_evidence)
def slippage_rule_excludes_observation(pool, observed_price_usd_e8,
                                       discount_boundary_usd_e8,
                                       premium_boundary_usd_e8, slippage_limit_bps):
    """True when replay_evm_venue_evidence would skip this observation at L261-278.

    Rust L261-269: if price < discount_boundary and
    quote_cost_to_reach_price_usd_e8(pool, discount_boundary, slippage_limit_bps)
    is any Err, the observation is ineligible. L270-278: the same with
    price > premium_boundary and the premium boundary. In Rust,
    observed_price_usd_e8 is pool_state.price_usd_e8, which L255 has already
    required to equal the pool's replayed spot price, so the caller should pass
    that same value. The earlier replay filters (L233-260: data window,
    checkpoint coverage, replayable flag, fee and reserve checks, price match)
    are not applied here. Every MarketPolicyError counts, not only
    SlippageLimitExceeded.
    """
    _expect(pool, ConstantProductPoolState, "pool")
    _u128(observed_price_usd_e8, "observed_price_usd_e8")
    _u128(discount_boundary_usd_e8, "discount_boundary_usd_e8")
    _u128(premium_boundary_usd_e8, "premium_boundary_usd_e8")
    _u128(slippage_limit_bps, "slippage_limit_bps")
    if observed_price_usd_e8 < discount_boundary_usd_e8:  # L261
        try:
            quote_cost_to_reach_price_usd_e8(pool, discount_boundary_usd_e8,
                                             slippage_limit_bps)  # L262
        except MarketPolicyError:  # L263: .is_err()
            return True  # L265-268: counted ineligible, `continue`
    if observed_price_usd_e8 > premium_boundary_usd_e8:  # L270
        try:
            quote_cost_to_reach_price_usd_e8(pool, premium_boundary_usd_e8,
                                             slippage_limit_bps)  # L271
        except MarketPolicyError:  # L272: .is_err()
            return True  # L274-277
    return False
