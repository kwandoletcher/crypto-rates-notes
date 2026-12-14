# NAVCoin reserve checker: a rerunnable epoch check for leverage, the composition gate and the facility timing option

A command-line tool for Post Fiat engineers and NAVCoin issuers to run against each reserve-proof epoch. Point it at a postfiatl1v2 nav-reserve-proof Aave leg file and a profile. It reports, at the leg's checkpoint block, each metric below with PASS or FLAG against the profile's thresholds. It also reconciles the published Aave assets and liabilities against a fresh chain read, to the unit.

**Epoch-8 result (A666, `a666-public-successor-20260802`):** chain reads at Arbitrum block 490442989 reproduce the published `gross_assets` 56466228620 and `total_liabilities` 20094965843 exactly; the difference is 0 on both.

## Run

```
python navcoin_reserve_check.py --profile profiles/a666_example.json --archive reads_epoch-8.json --report sample_report_epoch-8_example.md
python navcoin_reserve_check.py --profile profiles/a666_stress.json --archive reads_epoch-8.json --report sample_report_epoch-8_stress.md
python -m unittest test_navcoin_reserve_check -v
```

- **Replays need no network.** They read the archived chain reads, the Treasury bill row, the candle file, and `reads_epoch-8_leg.json`, a byte copy of Post Fiat's leg file (its sha256 is checked).
- **For a new epoch,** add `--fetch --leg <path or URL of an aave-arbitrum.json>`. The checker then reads the chain from a keyless Arbitrum archive node, takes Treasury's bill CSV and Coinbase 5-minute candles, copies the leg file, and writes a new archive.
- **Requirements:** Python 3.9+, standard library only, no API keys.
- **Exit code:** non-zero if any reconciliation or data check fails.

## What it checks

| Section | Metric | Source at the checkpoint block | Profile threshold |
|---|---|---|---|
| Reconciliation | Chain collateral and debt vs the leg's `gross_assets` / `total_liabilities` | `getUserAccountData(owner)` on the leg's pool | Equal to the unit |
| Leverage | Health factor | `getUserAccountData(owner)` | `min_health_factor` |
| Leverage | ETH liquidation price and the drop to reach it | Aave oracle `getAssetPrice(collateral)` | `min_eth_drop_to_liquidation` |
| Leverage | USDC borrow APY against the 3-month bill | data provider `getReserveData(debt asset)`; Treasury CSV, latest row before the checkpoint | `max_borrow_spread_bp` |
| Composition | V_liq / V_NAV (white paper sec. 1.2 gate) | The profile's non-cash, cash, liabilities, `h_core` | ≥ `rho_min` |
| Composition | Instant cash cap r_max as a share of V_NAV | (V_liq − rho_min × V_NAV) / (1 − rho_min) | `min_r_max_share`, and the on-chain sleeve must cover r_max |
| Composition | In-kind subscription cap | (V_liq − rho_min × V_NAV) / (rho_min − h_core) | Reported |
| Composition | Sleeve yearly drag | On-chain sleeve share × (bill − sleeve yield; the Aave USDC supply rate if `sleeve_yield` is `aave_supply`) | `max_sleeve_drag_bp` |
| Facility | Timing option per order, redeem and issue, floor and upper bound | Reserve-redemption spec sec. 11 payoffs on Coinbase 5-minute closes, at the profile's price age and reservation window | Redeem upper bound ≤ `max_option_bp` (null means the redeem spread) |

The block check confirms that the leg's `source_height` has the leg's `source_block_hash` and `source_timestamp_ms` on Arbitrum.

**The sleeve:** `cash_usd` counts all cash toward V_liq. `sleeve_usd` is the part held on-chain for instant redemptions, and the drag is charged on that part only (in the paper's example, $700,000 of the $3,200,000 cash).

## Inputs

- **Leg file:** a nav-reserve-proof `aave-arbitrum.json` (kind `aave_v3`, chain 42161). The checker uses:
  - `quantity_evidence.proof.owner`
  - `policy.pool_address`, `policy.oracle_address` and `policy.positions` (one collateral, one variable debt)
  - `checkpoint_certificate.checkpoint.source_height`, `source_block_hash` and `source_timestamp_ms`
  - the top-level `gross_assets` and `total_liabilities`

  The epoch-8 file comes from postfiatl1v2 at db159c4: <https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/tools/nav-reserve-proof/qualifications/a666-public-successor-20260802/epoch-8/inputs/aave-arbitrum.json> (sha256 `943af797…53e1`).
- **Profile:** `leverage`, `composition` and `facility` blocks; see `profiles/a666_example.json`.
- **The sample profile's assumptions:** Post Fiat publishes no `rho_min`, haircut or facility spreads for A666, so the sample uses:
  - the white paper's worked NAV-epoch example for composition: E $7,000,000 at h 0.80, C $3,200,000 of which $700,000 is the on-chain sleeve, L $200,000, rho_min 0.85;
  - the reserve-redemption spec's pfBTC example multipliers (issue 1.005, redeem 0.9995);
  - illustrative thresholds.

  The Aave leg itself is A666's real published position. `profiles/a666_stress.json` tightens every threshold and uses a 1-hour price age with a 1-hour reservation window, so the FLAG paths run on real data.

## Epoch-8 results

| Metric | Example profile | Stress profile |
|---|---|---|
| Reconciliation (assets, liabilities) | difference 0, 0 | difference 0, 0 |
| Health factor 2.3604 | PASS (min 1.5) | FLAG (min 2.5) |
| ETH drop to liquidation 57.63% ($796.32 from $1,879.61) | PASS (min 40%) | FLAG (min 60%) |
| USDC borrow 3.5956% vs bill 3.8237% (07/31/2026 row) = −22.8 bp | PASS (max 100) | FLAG (max −50) |
| V_liq / V_NAV 86.00% | PASS (rho_min 85%) | PASS |
| r_max $666,666.67 = 6.67% of NAV | PASS (min 5%) | FLAG (min 10%) |
| Sleeve $700,000 covers r_max | PASS | PASS |
| Sleeve drag 8.9 bp (7.00% of NAV earning 2.5590%) | PASS (max 25) | FLAG (max 5) |
| Timing option, ETH-USD | 3.12 bp at a 5 min age, PASS (≤ 5.0) | 22.44 / 33.87 bp at a 1 h age with a 1 h window, FLAG |

The full reports are in `sample_report_epoch-8_example.md` and `sample_report_epoch-8_stress.md`.

## Tests (`test_output.txt`)

There are 26 unit tests, all passing, run with warnings as errors. Reference vectors:

- **White paper sec. 1.5 worked example:**
  - V_NAV $10,000,000 and V_liq $8,600,000, a ratio of 86.00%;
  - r_max $666,666.67, which stops before the $700,000 sleeve runs out;
  - in-kind cap $2,000,000;
  - 84.95% after draining the full sleeve.
- **Known keccak-256 selectors** and the empty-input hash.
- **The Aave v3 kinked rate model** reproduces the live 4.2247% APR at the Dec 11, 2026 close, and the slope above the kink.
- **The health factor and liquidation price** of the 2026-12-08 row in [`2026-12-11-a666-aave-leg`](../2026-12-11-a666-aave-leg/).
- **Timing option:**
  - a flat path has no value;
  - the redeem payoff breaks even at exactly the spread;
  - a hand-computed path;
  - floor ≤ upper bound;
  - too-short input is rejected.
- **Threshold boundaries:** equal counts as PASS, and one tick past is FLAG.
- **Input validation:** a malformed leg file, rho_min ≤ h_core, a sleeve larger than cash, and a redeem multiplier above 10000.
- **The epoch-8 reconciliation** from `reads_epoch-8.json`. The independent proof is the curl in RAW_PROOF.

## Rerun

`clean_clone_rerun.txt` records a fresh LF clone of 8113758 running the tests and both replays. All 26 tests pass, and both sample reports and run outputs reproduce byte for byte.

## Archive and provenance

- **`reads_epoch-8.json`:**
  - every eth_call, with label, block, contract, calldata and raw hex;
  - the block's hash and time;
  - the Treasury bill row with its source URL;
  - the leg file's URL, local copy and sha256;
  - the node (`arbitrum-one.public.blastapi.io`) and pull time.
- **`reads_epoch-8_leg.json`:** Post Fiat's leg file, byte for byte.
- **`reads_epoch-8_ETH-USD.csv.gz`:** 25,921 Coinbase 5-minute closes, sha256 `38f03d96…8759`. A second fetch produced the same file.

## Limits

- Supports Aave v3 legs on Arbitrum with WETH-style collateral and one variable-debt asset, as A666's leg is.
- The liquidation price moves only the collateral price.
- Five-minute closes understate the timing option, and the upper bound assumes hindsight.
- The composition metrics are only as good as the profile's holdings and haircut.

This tool was built with AI assistance (Claude) and checked by hand. Not investment advice.
