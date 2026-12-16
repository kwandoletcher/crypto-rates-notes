# wA666 under Post Fiat's market policy, per 14-day window to the Dec 14, 2026 close

**What-if.** Parameters: docs/examples/navcoin-market-ops-initial-parameters.json (postfiatl1v2 2449b304), an example in mode `observe_only`, not claimed to govern the wA666 pool, A666 or any deployment. Nothing upstream changed. "L" means a line of `reads_windows.jsonl`; other line numbers are Rust at 2449b304.

**For a treasury.** Under the replay's slippage gate (reading B, lines 261-278) the policy sets no automatic cap: an observation more than 100 bps from the boundary (move measured against its own price) fails with SlippageLimitExceeded, windows 2-10 keep none (IneligibleEvidence, lines 292-294) and window 1 caps at $0. Reading A, the node's envelope recompute (vault_bridge_workflows.rs lines 3780-3905, no gate): the response sits at its 2,500 bps cap in every window and NAV case, the response cap is $6,250.00, and the depth limit binds. Rust takes that limit as an operator input (line 3879); ours is the exact v4 USDC cost to lift the pool to the discount boundary, $756.51 on Dec 14 at the epoch 9 NAV and $368.56 at epoch 2. Rust's own depth function rejects that move (7,170 and 3,253 bps against 100). Not applied: the example's `replay_bundle_required_before_caps: true` and its NAV-guard hook (hooks 0x0 here).

**For Post Fiat reviewers.** A window spent wholly under the boundary saturates the curve on time alone (25 x 10,000 / 100), so the volume and severity weights do nothing; the 100 bps gate keeps a pool this far under NAV IneligibleEvidence indefinitely; the node recompute path has no such gate.

| # | end 21:00Z | swaps | response bps (uncapped), lowest / latest NAV | deploy cap $, lowest / latest | binding | reading B eligible, lowest, latest |
|---|---|---:|---|---|---|---|
| 1 | Aug 10 | 82 | 2500 (4661) / 2500 (7685) | 235.39 / 623.35 | depth | 5/74, 4/74 |
| 2 | Aug 24 | 4 | 2500 (5780) / 2500 (8693) | 175.40 / 563.36 | depth | 0/5, 0/5 |
| 3 | Sep 7 | 2 | 2500 (5761) / 2500 (8678) | 175.40 / 563.36 | depth | 0/3, 0/3 |
| 4 | Sep 21 | 0 | 2500 (4261) / 2500 (7178) | 175.40 / 563.36 | depth | 0/1, 0/1 |
| 5 | Oct 5 | 0 | 2500 (4261) / 2500 (7178) | 175.40 / 563.36 | depth | 0/1, 0/1 |
| 6 | Oct 19 | 0 | 2500 (4261) / 2500 (7178) | 175.40 / 563.36 | depth | 0/1, 0/1 |
| 7 | Nov 2 | 0 | 2500 (4261) / 2500 (7178) | 175.40 / 563.36 | depth | 0/1, 0/1 |
| 8 | Nov 16 | 1 | 2500 (5981) / 2500 (8849) | 368.74 / 756.70 | depth | 0/2, 0/2 |
| 9 | Nov 30 | 1 | 2500 (7570) / 2500 (10075) | 368.56 / 756.51 | depth | 0/2, 0/2 |
| 10 | Dec 14 | 0 | 2500 (6070) / 2500 (8575) | 368.56 / 756.51 | depth | 0/1, 0/1 |

Fixed NAV cases for every window: epoch 2 (0.90103113, lowest published) and epoch 9 (1.16736912, latest), recomputed by compute_nav_floor_with_unit_scale. Uncapped = (25 x time + 15 x volume + 150 x severity) / 100. Windows 4, 5, 6, 7 and 10 are empty (0 swaps): one carried-in observation, volume 0.

## Dec 14 row: block 26631068 (2026-12-14T20:59:59Z; next block 21:00:11Z), `reads_windows.jsonl` L39-L40
```
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"data":"0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98","to":"0x7ffe42c4a5deea5b0fec41c94c136cf115597227"},"0x1965b9c"]}'
{"id":1,"jsonrpc":"2.0","result":"0x00000000000000000000000000000000000000013b3af462418ff68159e75adb0000000000000000000000000000000000000000000000000000000000001042000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}
curl -s https://gateway.tenderly.co/public/mainnet -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"data":"0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98","to":"0x7ffe42c4a5deea5b0fec41c94c136cf115597227"},"0x1965b9c"]}'
{"id":1,"jsonrpc":"2.0","result":"0x00000000000000000000000000000000000000000000000000000000b2d05e00"}
```
Decode: sqrtPriceX96 97559049861188350126961679067, tick 4162, protocolFee 0x7d07d (125 pips each way), lpFee 500: USDC in pays 625 pips. Liquidity 3,000,000,000. Price 2^192 x 10^8 / sqrtP^2 = 65951403 (USD 1e-8). Epoch 9: boundary 116736912 x 9,700 / 10,000 = 113234804; target sqrtP isqrt(2^192 x 10^8 / 113234804) = 74454271289778762097791799999; USDC in = getAmount0Delta(target, sqrtP, L, up) = 756041213 atoms, fee ceil(756041213 x 625 / 999375) = 472822; total 756514035 atoms = $756.51. Limits: available $25,000, per-epoch $2,500, response $6,250, depth $756.51, cooldown $25,000; depth is the minimum.

## Tests (`test_output.txt`)
```
Ran 7 tests in 0.001s

OK
7 tests, 59 recorded assertions, 59 same, failures 0, errors 0
```
One value: (25 x 4,200 + 15 x 2,500 + 150 x 200) / 100 = 1725 at line 1110; the port gives 1725. All 59: section T. R2 checks quote_cost_to_reach_price_usd_e8, which the tests skip.

## Provenance and rerun
- The script fetches and sha256-checks market_policy.rs, the example parameters, the routes fixture and the 4da24d1 trace files (Swap logs: reads_key.jsonl line 19).
- `python3 wa666_policy_windows.py run`: 67 PASS, 0 FAIL; a fresh clone reproduces every row byte for byte (`clean_clone_rerun.txt`).

## Our mapping (not in the Rust)
- Observations: one per block-end pool state, dt = seconds to the next state or the window end, volume = USDC swapped in that block; the state carried into a window counts with volume 0. They start at the first liquidity (2026-07-28T00:17:59Z, 8,568 s after Initialize), so window 1 covers 1,197,721 s. The raw Swap logs sit in reads_key.jsonl line 19 at 4da24d1, which the script fetches, hashes and matches log by log; each row of section O carries its tx#logIndex and sqrtPriceX96.
- Price: Rust's constant_product_spot_price_usd_e8 on the full-range position's virtual reserves (within 1e-8 USD of the sqrtPrice price); USDC = $1; unit_scale 10^6 (wA666 has 6 decimals).
- Limits: available = funded = $25,000; venue_policy_cap = the JSON's per-epoch cap ("per-epoch" is not a Rust field); depth = v4 cost to the boundary with the 625-pip fee (an operator input in Rust, vault_bridge_workflows.rs line 3879); cooldown = funded (the JSON gives 3,600 s, no USD figure). Rust's own depth formula gives the same pre-fee figure within one USDC atom once its 100 bps limit is lifted (section R2); with the limit it fails on all 20 rows.
- NAV cases are fixed for every window; epoch 9 was final by Nov 10, so for windows 1-7 it is a case, not the NAV then in force.
- Reading B: fee_bps 6 (625 pips is 6.25 bps; the slippage test runs before any fee math). Its depth input is the latest eligible observation's quote cost, as market_policy.rs lines 280-284 compute it: in window 1 at the epoch 9 NAV, four eligible observations give 469 bps, but the last of them is not under the boundary, so its depth and the cap are 0. quote_cost_to_reach_price_usd_e8 is not called by the seven Rust tests; section R2 is its numeric check. Replay gates we cannot apply: data window, checkpoint coverage, replayable flag, pool config and hook hashes; also not applied, the example's replay_bundle_required_before_caps and NAV-guard hook requirements.

## R. All 20 rows (windows.csv, verbatim)
```
window,start_utc,end_utc,end_block,swaps,observations,nav_case,nav_floor_usd_e8,discount_boundary_usd_e8,end_price_usd_e8,breach_time_seconds,frequency_time_bps,frequency_volume_bps,severity_bps,response_uncapped_bps,response_bps,response_cap_usd_e8,per_epoch_cap_usd_e8,depth_v4_usdc_atoms_before_fee,depth_v4_fee_atoms,depth_limited_cap_usd_e8,rust_depth_no_fee_no_limit_usd_e8,rust_depth_with_limit,available_usd_e8,cooldown_cap_usd_e8,reserve_deploy_cap_usd_e8,binding,readingB_eligible,readingB_excluded,readingB,swap_fee_pips
1,2026-07-27T21:00:00Z,2026-08-10T21:00:00Z,25727145,82,74,lowest (epoch 2),90103113,87400019,73353048,1137373,9402,649,1476,4661,2500,625000000000,250000000000,235247491,147122,23539461300,23524749040,SlippageLimitExceeded,2500000000000,2500000000000,23539461300,depth_limited_cap,5,69 SlippageLimitExceeded,eligible 5/74; response 0 bps; cap $0.00,625
1,2026-07-27T21:00:00Z,2026-08-10T21:00:00Z,25727145,82,74,latest (epoch 9),116736912,113234804,73353048,1185241,9798,2329,3258,7685,2500,625000000000,250000000000,622963471,389596,62335306700,62296347103,SlippageLimitExceeded,2500000000000,2500000000000,62335306700,depth_limited_cap,4,70 SlippageLimitExceeded,eligible 4/74; response 469 bps; cap $0.00,625
2,2026-08-10T21:00:00Z,2026-08-24T21:00:00Z,25827590,4,5,lowest (epoch 2),90103113,87400019,76816405,1209600,10000,10000,1187,5780,2500,625000000000,250000000000,175290258,109625,17539988300,17529025724,SlippageLimitExceeded,2500000000000,2500000000000,17539988300,depth_limited_cap,0,5 SlippageLimitExceeded,"eligible 0/5: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
2,2026-08-10T21:00:00Z,2026-08-24T21:00:00Z,25827590,4,5,latest (epoch 9),116736912,113234804,76816405,1209600,10000,10000,3129,8693,2500,625000000000,250000000000,563006238,352099,56335833700,56300623784,SlippageLimitExceeded,2500000000000,2500000000000,56335833700,depth_limited_cap,0,5 SlippageLimitExceeded,"eligible 0/5: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
3,2026-08-24T21:00:00Z,2026-09-07T21:00:00Z,25928023,2,3,lowest (epoch 2),90103113,87400019,76816136,1209600,10000,10000,1174,5761,2500,625000000000,250000000000,175294857,109628,17540448500,17529485664,SlippageLimitExceeded,2500000000000,2500000000000,17540448500,depth_limited_cap,0,3 SlippageLimitExceeded,"eligible 0/3: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
3,2026-08-24T21:00:00Z,2026-09-07T21:00:00Z,25928023,2,3,latest (epoch 9),116736912,113234804,76816136,1209600,10000,10000,3119,8678,2500,625000000000,250000000000,563010838,352102,56336294000,56301083730,SlippageLimitExceeded,2500000000000,2500000000000,56336294000,depth_limited_cap,0,3 SlippageLimitExceeded,"eligible 0/3: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
4,2026-09-07T21:00:00Z,2026-09-21T21:00:00Z,26028422,0,1,lowest (epoch 2),90103113,87400019,76816136,1209600,10000,0,1174,4261,2500,625000000000,250000000000,175294857,109628,17540448500,17529485664,SlippageLimitExceeded,2500000000000,2500000000000,17540448500,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
4,2026-09-07T21:00:00Z,2026-09-21T21:00:00Z,26028422,0,1,latest (epoch 9),116736912,113234804,76816136,1209600,10000,0,3119,7178,2500,625000000000,250000000000,563010838,352102,56336294000,56301083730,SlippageLimitExceeded,2500000000000,2500000000000,56336294000,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
5,2026-09-21T21:00:00Z,2026-10-05T21:00:00Z,26128717,0,1,lowest (epoch 2),90103113,87400019,76816136,1209600,10000,0,1174,4261,2500,625000000000,250000000000,175294857,109628,17540448500,17529485664,SlippageLimitExceeded,2500000000000,2500000000000,17540448500,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
5,2026-09-21T21:00:00Z,2026-10-05T21:00:00Z,26128717,0,1,latest (epoch 9),116736912,113234804,76816136,1209600,10000,0,3119,7178,2500,625000000000,250000000000,563010838,352102,56336294000,56301083730,SlippageLimitExceeded,2500000000000,2500000000000,56336294000,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
6,2026-10-05T21:00:00Z,2026-10-19T21:00:00Z,26229167,0,1,lowest (epoch 2),90103113,87400019,76816136,1209600,10000,0,1174,4261,2500,625000000000,250000000000,175294857,109628,17540448500,17529485664,SlippageLimitExceeded,2500000000000,2500000000000,17540448500,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
6,2026-10-05T21:00:00Z,2026-10-19T21:00:00Z,26229167,0,1,latest (epoch 9),116736912,113234804,76816136,1209600,10000,0,3119,7178,2500,625000000000,250000000000,563010838,352102,56336294000,56301083730,SlippageLimitExceeded,2500000000000,2500000000000,56336294000,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
7,2026-10-19T21:00:00Z,2026-11-02T21:00:00Z,26329642,0,1,lowest (epoch 2),90103113,87400019,76816136,1209600,10000,0,1174,4261,2500,625000000000,250000000000,175294857,109628,17540448500,17529485664,SlippageLimitExceeded,2500000000000,2500000000000,17540448500,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
7,2026-10-19T21:00:00Z,2026-11-02T21:00:00Z,26329642,0,1,latest (epoch 9),116736912,113234804,76816136,1209600,10000,0,3119,7178,2500,625000000000,250000000000,563010838,352102,56336294000,56301083730,SlippageLimitExceeded,2500000000000,2500000000000,56336294000,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
8,2026-11-02T21:00:00Z,2026-11-16T21:00:00Z,26430140,1,2,lowest (epoch 2),90103113,87400019,65941469,1209600,10000,10000,1321,5981,2500,625000000000,250000000000,368508731,230462,36873919300,36850873070,SlippageLimitExceeded,2500000000000,2500000000000,36873919300,depth_limited_cap,0,2 SlippageLimitExceeded,"eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
8,2026-11-02T21:00:00Z,2026-11-16T21:00:00Z,26430140,1,2,latest (epoch 9),116736912,113234804,65941469,1209600,10000,10000,3233,8849,2500,625000000000,250000000000,756224712,472937,75669764900,75622471137,SlippageLimitExceeded,2500000000000,2500000000000,75669764900,depth_limited_cap,0,2 SlippageLimitExceeded,"eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
9,2026-11-16T21:00:00Z,2026-11-30T21:00:00Z,26530644,1,2,lowest (epoch 2),90103113,87400019,65951403,1209600,10000,10000,2380,7570,2500,625000000000,250000000000,368325232,230348,36855558000,36832523156,SlippageLimitExceeded,2500000000000,2500000000000,36855558000,depth_limited_cap,0,2 SlippageLimitExceeded,"eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
9,2026-11-16T21:00:00Z,2026-11-30T21:00:00Z,26530644,1,2,latest (epoch 9),116736912,113234804,65951403,1209600,10000,10000,4050,10075,2500,625000000000,250000000000,756041213,472822,75651403500,75604121220,SlippageLimitExceeded,2500000000000,2500000000000,75651403500,depth_limited_cap,0,2 SlippageLimitExceeded,"eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
10,2026-11-30T21:00:00Z,2026-12-14T21:00:00Z,26631068,0,1,lowest (epoch 2),90103113,87400019,65951403,1209600,10000,0,2380,6070,2500,625000000000,250000000000,368325232,230348,36855558000,36832523156,SlippageLimitExceeded,2500000000000,2500000000000,36855558000,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
10,2026-11-30T21:00:00Z,2026-12-14T21:00:00Z,26631068,0,1,latest (epoch 9),116736912,113234804,65951403,1209600,10000,0,4050,8575,2500,625000000000,250000000000,756041213,472822,75651403500,75604121220,SlippageLimitExceeded,2500000000000,2500000000000,75651403500,depth_limited_cap,0,1 SlippageLimitExceeded,"eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap",625
```

## R2. Rust depth formula vs v4 on each window-end state (run_output_2026-12-14.txt)
```
== Rust depth function on each window-end state (fee 0, slippage limit lifted) vs v4 before fee
  1 lowest (epoch 2)  rust 23524749040  v4 23524749100  with the 100 bps limit: SlippageLimitExceeded
  1 latest (epoch 9)  rust 62296347103  v4 62296347100  with the 100 bps limit: SlippageLimitExceeded
  2 lowest (epoch 2)  rust 17529025724  v4 17529025800  with the 100 bps limit: SlippageLimitExceeded
  2 latest (epoch 9)  rust 56300623784  v4 56300623800  with the 100 bps limit: SlippageLimitExceeded
  3 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  3 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  4 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  4 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  5 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  5 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  6 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  6 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  7 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  7 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  8 lowest (epoch 2)  rust 36850873070  v4 36850873100  with the 100 bps limit: SlippageLimitExceeded
  8 latest (epoch 9)  rust 75622471137  v4 75622471200  with the 100 bps limit: SlippageLimitExceeded
  9 lowest (epoch 2)  rust 36832523156  v4 36832523200  with the 100 bps limit: SlippageLimitExceeded
  9 latest (epoch 9)  rust 75604121220  v4 75604121300  with the 100 bps limit: SlippageLimitExceeded
 10 lowest (epoch 2)  rust 36832523156  v4 36832523200  with the 100 bps limit: SlippageLimitExceeded
 10 latest (epoch 9)  rust 75604121220  v4 75604121300  with the 100 bps limit: SlippageLimitExceeded
```

## T. The seven Rust tests (test_output.txt, verbatim)
```
$ python3 -m unittest discover -v -s . -p test_market_policy.py
nominal_example_reproduces_bootstrap_caps (test_market_policy.MarketPolicyRustTests.nominal_example_reproduces_bootstrap_caps) ... ok
venue_observations_reproduce_bootstrap_responses (test_market_policy.MarketPolicyRustTests.venue_observations_reproduce_bootstrap_responses) ... ok
adversarial_sustained_discount_increases_cap_only_within_policy_bounds (test_market_policy.MarketPolicyRustTests.adversarial_sustained_discount_increases_cap_only_within_policy_bounds) ... ok
adversarial_operator_non_funding_drives_reserve_cap_to_zero (test_market_policy.MarketPolicyRustTests.adversarial_operator_non_funding_drives_reserve_cap_to_zero) ... ok
arithmetic_errors_fail_closed (test_market_policy.MarketPolicyRustTests.arithmetic_errors_fail_closed) ... ok
compute_backing_capacity_never_violates_post_mint_invariant (test_market_policy.MarketPolicyRustTests.compute_backing_capacity_never_violates_post_mint_invariant) ... ok
alignment_reserve_requirement_rounds_up_from_vault_safety_v1 (test_market_policy.MarketPolicyRustTests.alignment_reserve_requirement_rounds_up_from_vault_safety_v1) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.001s

OK

$ python3 compare_tests.py

nominal_example_reproduces_bootstrap_caps
  L1068        eq                                   500000000 | 500000000                                same
  L1076        eq                             500000000000000 | 500000000000000                          same
  L1077        eq                              20000000000000 | 20000000000000                           same
  L1078        eq                     40000000000000000000000 | 40000000000000000000000                  same
  L1095        eq                               5000000000000 | 5000000000000                            same
  L1096        eq                              13500000000000 | 13500000000000                           same
  L1097        eq                              12000000000000 | 12000000000000                           same
  L1098        eq                               4500000000000 | 4500000000000                            same
  L1099-1102   eq                              13500000000000 | 13500000000000                           same
  L1110        eq                                        1725 | 1725                                     same
  L1123        eq                               2587500000000 | 2587500000000                            same
  L1124        eq                               2587500000000 | 2587500000000                            same
  L1132        eq                                          83 | 83                                       same
  L1145        eq                      8300000000000000000000 | 8300000000000000000000                   same
  L1146        eq                      8300000000000000000000 | 8300000000000000000000                   same

venue_observations_reproduce_bootstrap_responses
  L1172        eq                                        4200 | 4200                                     same
  L1173        eq                                        4200 | 4200                                     same
  L1174        eq                                        2500 | 2500                                     same
  L1175        eq                                         200 | 200                                      same
  L1176-1185   eq                                        4200 | 4200                                     same
  L1186-1195   eq                                        2500 | 2500                                     same
  L1196-1205   eq                                         200 | 200                                      same
  L1206-1210   eq                                        1725 | 1725                                     same
  L1231        eq                                        1800 | 1800                                     same
  L1232        eq                                        1800 | 1800                                     same
  L1233        eq                                        2200 | 2200                                     same
  L1234        eq                                         250 | 250                                      same
  L1235-1244   eq                                        1800 | 1800                                     same
  L1245-1254   eq                                        2200 | 2200                                     same
  L1255-1264   eq                                         250 | 250                                      same
  L1265-1269   eq                                          83 | 83                                       same

adversarial_sustained_discount_increases_cap_only_within_policy_bounds
  L1403        eq                                        2500 | 2500                                     same
  L1415        eq                               3750000000000 | 3750000000000                            same
  L1416        eq                               2000000000000 | 2000000000000                            same

adversarial_operator_non_funding_drives_reserve_cap_to_zero
  L1433        eq                                           0 | 0                                        same

arithmetic_errors_fail_closed
  L1438-1441   err                        Err(DivisionByZero) | Err(DivisionByZero)                      same
  L1442-1445   err                              Err(Overflow) | Err(Overflow)                            same
  L1446        err                           Err(EmptyValues) | Err(EmptyValues)                         same
  L1447-1450   err                            Err(InvalidBps) | Err(InvalidBps)                          same
  L1451-1463   err                         Err(InvalidWindow) | Err(InvalidWindow)                       same

compute_backing_capacity_never_violates_post_mint_invariant
  L1592-1597   true                                      True | True                                     same
  L1600        eq                                   100000000 | 100000000                                same
  L1601        eq                                           0 | 0                                        same
  L1602        eq                                           0 | 0                                        same
  L1603-1608   true                                      True | True                                     same
  L1620        eq                                    99999999 | 99999999                                 same
  L1621        eq                                 10000000000 | 10000000000                              same
  L1622-1627   false                                    False | False                                    same
  L1642-1648   true                                      True | True                                     same
  L1642-1648   true                                      True | True                                     same
  L1642-1648   true                                      True | True                                     same

alignment_reserve_requirement_rounds_up_from_vault_safety_v1
  L1661-1664   eq                                        3330 | 3330                                     same
  L1665-1668   eq                                           0 | 0                                        same
  L1686        eq                                       10000 | 10000                                    same
  L1687        eq                                      899999 | 899999                                   same
  L1661-1664   eq                                        3330 | 3330                                     same
  L1665-1668   eq                                           1 | 1                                        same
  L1686        eq                                       10001 | 10001                                    same
  L1687        eq                                      900000 | 900000                                   same

7 tests, 59 recorded assertions, 59 same, failures 0, errors 0
```

## W. Window-end reads (reads_windows.jsonl, all 40 lines, verbatim)
```
{"label": "block 25727145 header (window end 2026-08-10T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:06Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18890a9", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x6cd303cc176eb379df98497fa61c05fb30ce7f9e9cb7a5b1e3a7d8730e24b3aa", "number": "0x18890a9", "parentHash": "0x1c6ebe4d014034c18d90b14d453438d0b6d9ec5abd50b7e048ce2c54c2478fc1", "timestamp": "0x6a7a3bcf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 25727146 header (window end 2026-08-10T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:06Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18890aa", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x554e3e32a4eb761bb01f3c3e15b0ab880244d43fe31fd5bfc2285e3d126a1829", "number": "0x18890aa", "parentHash": "0x6cd303cc176eb379df98497fa61c05fb30ce7f9e9cb7a5b1e3a7d8730e24b3aa", "timestamp": "0x6a7a3bdb"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @25727145 (window end 2026-08-10T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:06Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18890a9"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000012ae746681dd4c0c0bc4532fe0000000000000000000000000000000000000000000000000000000000000c1b000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @25727145 (window end 2026-08-10T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:06Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18890a9"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 25827590 header (window end 2026-08-24T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:10Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18a1906", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0xd5f36d5da648576c831541a1e162dc96e65bb0a78aa744a129883341d6220525", "number": "0x18a1906", "parentHash": "0x4b5a5179ce45ad76140063d135a04020446392158a8ed67d031532e252349043", "timestamp": "0x6a8cb0cf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 25827591 header (window end 2026-08-24T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:10Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18a1907", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x831d3ad6259974d31545263f637490e0d3874ccb9d69c1b76d427d36b5172908", "number": "0x18a1907", "parentHash": "0xd5f36d5da648576c831541a1e162dc96e65bb0a78aa744a129883341d6220525", "timestamp": "0x6a8cb0db"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @25827590 (window end 2026-08-24T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:10Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18a1906"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000012416668c12bb07c44e8ff9230000000000000000000000000000000000000000000000000000000000000a4d000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @25827590 (window end 2026-08-24T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:10Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18a1906"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 25928023 header (window end 2026-09-07T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:13Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18ba157", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x1544fe1141440403056101bfa23005c4e975536fa4c33c900bec0d9a59774079", "number": "0x18ba157", "parentHash": "0xad21139e0c35f2b42050a131caf23bf88b8cd5ede424ae4d6ec4fbeb7f518b4f", "timestamp": "0x6a9f25cf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 25928024 header (window end 2026-09-07T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:13Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18ba158", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0xdef89adab0b9af477395c1e571fff3b127ce93aa662ef4915ad25e35c4f8e62b", "number": "0x18ba158", "parentHash": "0x1544fe1141440403056101bfa23005c4e975536fa4c33c900bec0d9a59774079", "timestamp": "0x6a9f25db"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @25928023 (window end 2026-09-07T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:14Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18ba157"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x000000000000000000000000000000000000000124168807ae994fd1d32a5dcc0000000000000000000000000000000000000000000000000000000000000a4d000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @25928023 (window end 2026-09-07T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:14Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18ba157"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26028422 header (window end 2026-09-21T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:17Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18d2986", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x1dd7a520f72bef35b623baae45e3d39be24f5f43a60084156aa5dca61c66016c", "number": "0x18d2986", "parentHash": "0xb8d8799c849ef150f1f6491393644a8a4955adf2c4331cfa753b372cf07b9a33", "timestamp": "0x6ab19acf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26028423 header (window end 2026-09-21T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:17Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18d2987", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x6d70dd22dd879417c4cd3a098d8bac72ade685e511c660132d02cc98135af824", "number": "0x18d2987", "parentHash": "0x1dd7a520f72bef35b623baae45e3d39be24f5f43a60084156aa5dca61c66016c", "timestamp": "0x6ab19adb"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26028422 (window end 2026-09-21T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:17Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18d2986"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x000000000000000000000000000000000000000124168807ae994fd1d32a5dcc0000000000000000000000000000000000000000000000000000000000000a4d000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26028422 (window end 2026-09-21T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:17Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18d2986"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26128717 header (window end 2026-10-05T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:21Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18eb14d", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x1c7f11940cdf998e8fa55a91560c9fadb5692273b2a48b0e4bede6e4427b535a", "number": "0x18eb14d", "parentHash": "0x057b68dc9f69881290257281ddb8eeb381efb644b47d4672b351b33c58835b9a", "timestamp": "0x6ac40fcf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26128718 header (window end 2026-10-05T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:21Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x18eb14e", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x28b27bef63a1739e5375985c6a8f767dfbd7964d9a4d88bc05320aa82ff73e5b", "number": "0x18eb14e", "parentHash": "0x1c7f11940cdf998e8fa55a91560c9fadb5692273b2a48b0e4bede6e4427b535a", "timestamp": "0x6ac40fdb"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26128717 (window end 2026-10-05T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:21Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18eb14d"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x000000000000000000000000000000000000000124168807ae994fd1d32a5dcc0000000000000000000000000000000000000000000000000000000000000a4d000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26128717 (window end 2026-10-05T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:21Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x18eb14d"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26229167 header (window end 2026-10-19T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:24Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x19039af", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0xc9a63a4c977e5a7c5a241df9de0878156219e33a49af218aec30b7341a12134f", "number": "0x19039af", "parentHash": "0x2ca806c042f17f3dab391cb97de457a5c44c8c694aa2a0212adb8f950356f6b7", "timestamp": "0x6ad684cf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26229168 header (window end 2026-10-19T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:24Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x19039b0", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x74f4e49e0f7e4b60ad9ff1079a2f9296d9dced207bd3d7c08b13d6351ea0306c", "number": "0x19039b0", "parentHash": "0xc9a63a4c977e5a7c5a241df9de0878156219e33a49af218aec30b7341a12134f", "timestamp": "0x6ad684db"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26229167 (window end 2026-10-19T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:25Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x19039af"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x000000000000000000000000000000000000000124168807ae994fd1d32a5dcc0000000000000000000000000000000000000000000000000000000000000a4d000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26229167 (window end 2026-10-19T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:25Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x19039af"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26329642 header (window end 2026-11-02T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:28Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x191c22a", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0xb2ead5410d0b9dfc40a7d6bf879424a90769ffb24f3966fcbe3b989521c87a9b", "number": "0x191c22a", "parentHash": "0x43691102e6e5a457661f25477e457c9c392f2ed9b7c6460f8116e6ad8f144ce3", "timestamp": "0x6ae8f9cf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26329643 header (window end 2026-11-02T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:28Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x191c22b", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x76de0f75c72f3c61c1209a5820d63f10e78aad327e155c4d5157d54692fa751d", "number": "0x191c22b", "parentHash": "0xb2ead5410d0b9dfc40a7d6bf879424a90769ffb24f3966fcbe3b989521c87a9b", "timestamp": "0x6ae8f9db"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26329642 (window end 2026-11-02T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:28Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x191c22a"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x000000000000000000000000000000000000000124168807ae994fd1d32a5dcc0000000000000000000000000000000000000000000000000000000000000a4d000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26329642 (window end 2026-11-02T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:28Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x191c22a"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26430140 header (window end 2026-11-16T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:31Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x1934abc", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x5eb856805bd03e5f6fe7dd1f61c68b11fc1004ebb478b2a8691f019826292862", "number": "0x1934abc", "parentHash": "0x246a399ef5e16f889e5e9811f86aba3f9f7b431db4f3f95c28ce08d7eda2dd52", "timestamp": "0x6afb6ecf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26430141 header (window end 2026-11-16T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:31Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x1934abd", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x572716711a4272dde5fb4fd9b24a9bee7a96ad3c9bc83432193a67950f85e398", "number": "0x1934abd", "parentHash": "0x5eb856805bd03e5f6fe7dd1f61c68b11fc1004ebb478b2a8691f019826292862", "timestamp": "0x6afb6edb"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26430140 (window end 2026-11-16T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:32Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x1934abc"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000013b41087f13048f15bb9241650000000000000000000000000000000000000000000000000000000000001044000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26430140 (window end 2026-11-16T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:32Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x1934abc"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26530644 header (window end 2026-11-30T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x194d354", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0xba69770afee8a35da447f1eba2e85bd923b6c3afffa74ca3930c3eb5c763caa5", "number": "0x194d354", "parentHash": "0x4f17898f91268827a9e93b2e0b861af2f6873ca0c81dd874bcae9318db4793fb", "timestamp": "0x6b0de3cf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26530645 header (window end 2026-11-30T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x194d355", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x156206164bc0ea6438fab793fdbbe4cfb5d3304d0701e7dcfaf3745692b52538", "number": "0x194d355", "parentHash": "0xba69770afee8a35da447f1eba2e85bd923b6c3afffa74ca3930c3eb5c763caa5", "timestamp": "0x6b0de3db"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26530644 (window end 2026-11-30T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x194d354"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000013b3af462418ff68159e75adb0000000000000000000000000000000000000000000000000000000000001042000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26530644 (window end 2026-11-30T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x194d354"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26631068 header (window end 2026-12-14T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x1965b9c", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x2df8115718d60689fd8de73842b694a78901e3dc17723770991cd553276b77f5", "number": "0x1965b9c", "parentHash": "0xf6b28bd82021bd676fd7f17dc82624b72af5c6574543a074cea173f048416413", "timestamp": "0x6b2058cf"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "block 26631069 header (window end 2026-12-14T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": ["0x1965b9d", false]}, "response": {"id": 1, "jsonrpc": "2.0", "result": {"hash": "0x165f792cc2ae6846196572debe0afff5f233cdc8ebc7e6e41bd9cd71527f5230", "number": "0x1965b9d", "parentHash": "0x2df8115718d60689fd8de73842b694a78901e3dc17723770991cd553276b77f5", "timestamp": "0x6b2058db"}}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getSlot0 wA666 @26631068 (window end 2026-12-14T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:35Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xc815641cc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x1965b9c"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000013b3af462418ff68159e75adb0000000000000000000000000000000000000000000000000000000000001042000000000000000000000000000000000000000000000000000000000007d07d00000000000000000000000000000000000000000000000000000000000001f4"}, "url": "https://gateway.tenderly.co/public/mainnet"}
{"label": "StateView.getLiquidity wA666 @26631068 (window end 2026-12-14T21:00:00Z)", "pulled_utc": "2026-12-16T16:39:36Z", "request": {"id": 1, "jsonrpc": "2.0", "method": "eth_call", "params": [{"data": "0xfa6793d5c5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98", "to": "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"}, "0x1965b9c"]}, "response": {"id": 1, "jsonrpc": "2.0", "result": "0x00000000000000000000000000000000000000000000000000000000b2d05e00"}, "url": "https://gateway.tenderly.co/public/mainnet"}
```

## O. Observations (observations.csv, verbatim; source = tx#logIndex of each Swap log, archived in reads_key.jsonl L19 at 4da24d1)
```
window,state_ts_utc,block,dt_seconds,sqrt_price_x96,price_usd_e8,volume_usd_e8,base_reserve_atoms,quote_reserve_usd_e8,source
1,2026-07-28T00:17:59Z,25627679,36,79228162514264337593543950336,100000000,0,3000000000,300000000000,seed 25627679
1,2026-07-28T00:18:35Z,25627682,24,74554445052148906419244452533,112930716,18818356300,2823028176,318806594700,0x4c024cb0005d758355ec33528dc5602174fee77d37db8db7b64695ee24391bca#108
1,2026-07-28T00:18:59Z,25627684,24,79225241395549392981499154135,100007374,18795533300,2999889390,300011061300,0xebaeeb320686c93548bee53eb13403b6932c33eeb2a6438d2c5ba5fbd463cfbb#3
1,2026-07-28T00:19:23Z,25627686,12,75933864488720073209293564904,108864971,13012205200,2875260339,313015133800,0x229cdea94a6fe28c24e397de1484c2ddb273eae5338ba4d5a00ace68a1dcb2d6#19
1,2026-07-28T00:19:35Z,25627687,12,73719385106445721168841937573,115503663,9408638700,2791408361,322417892100,0x5c55a87a131f290e6bf8d743e547aa481215d7ae259d83fd584417d3b552ba6c#1
1,2026-07-28T00:19:47Z,25627688,36,69685175906159222975263334923,129264230,18677066700,2638651725,341083285500,0xd72260695154320adf8b2f1f70a50d0f81ed03077964d3101e3fec1dfae00cb3#4
1,2026-07-28T00:20:23Z,25627691,12,73716863716752755597415015172,115511564,18654365500,2791312888,322428920000,0xb5cc5abe8b32afc9f7bbe9324642045ff2511bf54cfe3396714140eb7581ad78#57
1,2026-07-28T00:20:35Z,25627692,24,65525710983796548867268191748,146196065,59132231200,2481152240,362734694400,0x150ab1a4e00469f540f5ff8339137fefdc76e5c467076203ecab69829e32e819#3;0xf842ca37bfe0c71dd198ed33dabd84c63a1344063dfc8cd3e028d2cd2f8b8ea9#319
1,2026-07-28T00:20:59Z,25627694,96,54979674992664088560054581738,207660947,69622192800,2081823176,432313373200,0x4c146444493edc670b2c80e5f3d494f40259edb49e80a569b71beb788ca95ab3#392;0x162ec708bdab7948182a49619d90f3176bf39df6890ff7b0754e5bf6fab7b29a#410
1,2026-07-28T00:22:35Z,25627702,12,55606920852105766319452144983,203002540,136555513900,2105574044,427436879900,0x478f4870a39d547bd625cc28b48b29fcf350c0f2331f32e32fca278997bc5aa4#22;0x414b90f74da76760bfaf7038592d92c478870fb4773fe00c6b53f03a5080daed#858
1,2026-07-28T00:22:47Z,25627703,24,54305993470315806141725858196,212845092,10245869100,2056314008,437676345300,0xa947b8099b83bfc83baff648e6682ac9006736cdd88087e950d1f0bb98bb87ab#62
1,2026-07-28T00:23:11Z,25627705,24,52954528611635496702485721613,223847864,11177025700,2005140354,448846385300,0x9520e739c531e7a412380b7771fbaef0c0d97edb4ad6f16d522458dfa0a56794#449
1,2026-07-28T00:23:35Z,25627707,12,46182431986211081721510945732,294310372,65859070700,1748712724,514664294000,0x84237547b05c633b625c2723253f717e6930eea1669d5ed865628be5dd54125c#243
1,2026-07-28T00:23:47Z,25627708,36,39050759666550109812815872199,411623531,94049708200,1478669645,608655220900,0xe524ab73915ec198296e995d3cb5089d69cca08b6eceda022076ef7ab3a4324f#187
1,2026-07-28T00:24:23Z,25627711,12,40401379820811014656720299280,384562358,20347374500,1529811314,588307846400,0xc65ea8ec7f8aa1b33ac35c224f3977173838b7764b88288bd3e8d7d1ccc5f52b#172
1,2026-07-28T00:24:35Z,25627712,12,45746791023342641860438699903,299942424,68742468600,1732217038,519565377600,0x6fcc6f1902ce26e37f7cbeead6d33c29625251bd62c7f53deeecaebd648a8047#75
1,2026-07-28T00:24:47Z,25627713,24,44165380856627996705257444560,321806793,18615481300,1672336431,538169224200,0xbddee9f95b47d9476b53414bfb9f74096d8a75c1d008f7079fad2f379d5ae8d8#220
1,2026-07-28T00:25:11Z,25627715,24,43825336157259075720182681117,326820022,107325356200,1659460528,542344927300,0x000f859f595e557cdc4ab531e3e79dd630e1d46ce5a4e6c6f300c19d0e097806#120;0xf9bcb1fa0571e74e71c0edc95f266065895205ff6ac97d4c9ce4e3ab42a8797f#138;0xb033c95684223ff89716cff3c0ccf113b34635a1c87539727df97600a8d535b7#144
1,2026-07-28T00:25:35Z,25627717,24,57853202390171777160500221082,187544511,131504251600,2190630221,410840675500,0xe78d91dc4bb01f28300d2bdbcf462ed1f6c0d4fafd2dc1b7c1d750cdc1a89af2#77
1,2026-07-28T00:25:59Z,25627719,24,58203572474641369877755358352,185293371,40064007600,2203897097,408367523500,0xf6ca43d9a9621aec28b8b7e04c6da2cc0e882a77bfcc60cd43ff233945983489#105;0xf6406b94622980c6592b89b31f11f3c7629b3c8509cc3b81caa111a342e47145#108;0x082cfc214d68bfb07d5074ac79a6041c203c1021b71f13972e635bd59d15b5a0#232
1,2026-07-28T00:26:23Z,25627721,12,56907473256315403703749981992,193829806,9306613200,2154819881,417668320000,0x984228e8c3c7fc00b2b8e179602a48a3429505907b7628508b39a282b05c999a#188
1,2026-07-28T00:26:35Z,25627722,36,59555129445777816039661986553,176978627,18568377200,2255074239,399099942700,0x1fd4ee8ba1ec32d13d3c53381b742dd438f467d04f4054a8fdf41fd2e82258b5#522
1,2026-07-28T00:27:11Z,25627725,192,59510680493139836112396172624,177243098,298277100,2253391165,399398033300,0x4934d696ba8619e3727954209b5d9862f62d856db422cca5d880e2f2807c55fa#682
1,2026-07-28T00:30:23Z,25627741,300,58779565153138610205951094935,181679710,4970922300,2225707246,404365848700,0xbbd0090143a83b473307e37f0515b7fb1b6db4afca56e53b7b82edc6900fb4e5#741
1,2026-07-28T00:35:23Z,25627766,48,68155212076148264522878309933,135132876,55625847300,2580719150,348740001300,0xc3602ca44e18b2c886f2f19b35ad6ba830bf399fa0b26d74b66df08f71216643#205
1,2026-07-28T00:36:11Z,25627770,12,68116375546466088853912410755,135287012,198958400,2579248592,348938835300,0xbba2e223a16790fb221fd9eb2fdc97f130a9cff1008a6bfb6560d11df5d42ee8#734
1,2026-07-28T00:36:23Z,25627771,36,67754349493692768043601027473,136736609,1865621300,2565540358,350803290500,0x8a75a5430b3fcd9c62fc40f401cb5a877a2c1cba491b981cfa09d02901c6cb3c#4
1,2026-07-28T00:36:59Z,25627774,36,67739098414324387823035466313,136798187,79030800,2564962871,350882271900,0x64c1ff375a42553cc206e38e458c9699b9a215b8f44c1d986777d4fb639affae#202
1,2026-07-28T00:37:35Z,25627777,24,55870970426868639898099526891,201088270,74581128900,2115572366,425416787500,0x21752236c78771a969f89650b40644b3bae115473b6540448154de5446b79c90#25
1,2026-07-28T00:37:59Z,25627779,12,56232770188538966280259012985,198509003,2737117300,2129272031,422679670100,0x3a2a8470868cfd0c927c56f15637c7fbb38b0e743f8c82cbdce230399f198f4f#1
1,2026-07-28T00:38:11Z,25627780,24,53858190678630913452181251310,216399198,18647380700,2039357810,441315396100,0x73a31cd74b1e09a57b93aed9408545463bb7134507db3f8a6c3702957d0d2f8f#52
1,2026-07-28T00:38:35Z,25627782,24,52743956133415180797612780721,225638791,9328772800,1997166959,450638338400,0x5030cca7fa3d90c17205704bd846a8ee472c425d09c8059c752af1db65030866#41
1,2026-07-28T00:38:59Z,25627784,48,52095553175133764488780027546,231290534,5612340300,1972614971,456247170900,0xd5e0d94d234f7a9d51af8e92a0f7b4b834d026ddef33fa0259c688c95c4bf979#639;0xc769e76cdd8aa323232e455fe7260be2437b84458cad32d56c0ec58e76aaaf0a#673
1,2026-07-28T00:39:47Z,25627788,12,54468648520793955343506739156,211575788,19877820700,2062472994,436369350000,0x7719f156e8f4e925cca708cc7893481601aff55245c95f7d4b13adce6140fe7d#0
1,2026-07-28T00:39:59Z,25627789,72,50179487851067744383684587780,249291068,37322596500,1900062538,473668619800,0x413e8df93137f83673b8ed98fa2e46b10a51dc89c646df46a3a208448e02f769#90
1,2026-07-28T00:41:11Z,25627795,420,50910146207547605529161456766,242186805,6798054200,1927729153,466870565500,0xcb4a092206e272535087e6e2d5e8dfeebd361cef108e5d7692b9331fcefb99fc#380
1,2026-07-28T00:48:11Z,25627830,1428,56840501361748799199175184451,194286832,48710130900,2152283969,418160434600,0x5d1fe22c340d81f3381f56f5ff2c72a19eb7ee1817ddb8d12700ea420b848260#30
1,2026-07-28T01:11:59Z,25627949,1572,57954039479414669496322040989,186892443,8034600900,2194448450,410125833600,0x3bbfee0b4e432e38911455ade3ee23d77e32f954c3291c941a008103863c6869#18
1,2026-07-28T01:38:11Z,25628078,48,54071395820091263660432236235,214696026,29467860100,2047430892,439575276200,0xae899f8c59fcbd5436e8058ad2ae4f8a08cd3d3e5a6e29178119c80f5fbc8303#181
1,2026-07-28T01:38:59Z,25628082,48,49857868265143661898411642390,252517659,37172084000,1887884308,476724127600,0xdd619ce3abd26e2dee56769eb583ada08a55f4f7bbbbd8aae3e4ed3bb504875d#4
1,2026-07-28T01:39:47Z,25628086,24,48905556204342148323136176087,262447694,9288802700,1851824704,486007124700,0x68c2d0ddfbeca3dd918597589aa4f65e9c19709fbec155055415f1bab728d980#120
1,2026-07-28T01:40:11Z,25628088,24,47105820629493919282220431264,282885065,18580110200,1783677134,504575622200,0x80b9abe8e74c4ee63b8d76b8c73957f17b97348315abce1638a3861557361706#11
1,2026-07-28T01:40:35Z,25628090,168,45437910689179487679211390751,304034214,18593457800,1720521185,523097307800,0xdb1c5c2b349e12b697a32d464df465d9023cf552db05a5a2c137d24f7bb8592b#23;0xa4a8cebfb32a37ef7b8321712a8b5213fd0472158259b0ca6a3a43ab4a320c5d#872
1,2026-07-28T01:43:23Z,25628104,2028,47107389654081450262678641447,282866221,18538491600,1783736546,504558816100,0x3ccca0fe107b9387fd2b57ff56b8cc4aa3e29e5690e435ac9f86b12c8cb8de20#50
1,2026-07-28T02:17:11Z,25628273,5424,48059106487795616994737130260,271773922,9991802800,1819773611,494567013200,0x7a4d66354cb40321365ed2a925faa652e844ad2233079ffe678e7906277b6ab1#54
1,2026-07-28T03:47:35Z,25628723,8820,76557444746442759485822576586,107098726,184101468700,2898872407,310465544300,0x15c66f90acce4982d2cc20a0c3facf1ffecc8b695babe8d59f04b5ff814295f3#8
1,2026-07-28T06:14:35Z,25629453,3816,76554992988722025537020122412,107105586,9949300,2898779571,310475487300,0xbd257acd5e7c47493126c798521a70ef45c31a9ad41d39d7e9b0c3df7b906940#100
1,2026-07-28T07:18:11Z,25629771,7920,77200793414325071254357504599,105321161,2597190900,2923233013,307878296300,0x4168dbbdf2c2db762bc2feedc2d3deb0dc536a0bbd0d383b77a18cc9386393b5#2
1,2026-07-28T09:30:11Z,25630430,780,87496778106665648309105742654,81992673,36228879300,3313093803,271649416900,0x36c744873538deddb2633d0c99b3637c8ff3066fbc2ae9a528f81a1c7f05b47c#544
1,2026-07-28T09:43:11Z,25630495,14280,81884403356704582162269899573,93617446,18630554000,3100579418,290268326800,0x8a8200207463569dd2f39d5249ac6a268be3867eb74d988d14c4875fbbb4271b#44
1,2026-07-28T13:41:11Z,25631683,48,79342865635824083057352535747,99711076,9303788900,3004343270,299566300800,0x6bfb6bc707a26ead73acc5f71f71f37793cb4e683883f8d4a183e5961336b883#157
1,2026-07-28T13:41:59Z,25631687,9576,77427366931350923511044743795,104705666,7415694900,2931812292,306977360700,0x55e24d15401707cc5aec931a1f8a1594ef83e8784cddcafae9b8aa0aef714ac6#265
1,2026-07-28T16:21:35Z,25632481,3312,83357722059661747475217497898,90337380,21839425400,3156367107,285137935200,0xe6e2ecb9b1c4ff42a700b90cb1c2655963cd99d40928619dae0eccd0862a033c#71
1,2026-07-28T17:16:47Z,25632753,16068,88966589055794237412976338858,79305861,17976419800,3368748670,267161515400,0x273907538a58959fa3be083349b158d7dc70ec3b743ad679cf5feced250984ea#22
1,2026-07-28T21:44:35Z,25634088,8520,88961704914075976721947066493,79314569,14676800,3368563731,267176183000,0x6b33e0b4d2ba7f8b63708c1736dfdbe4d05dd3023cf703577e6dcc67c637056c#711
1,2026-07-29T00:06:35Z,25634796,65508,90876006354967234494497749867,76008244,5628061400,3441049374,261548121500,0xe95183ad3bbcac45114fda550954baf780d77a96af6858482ed37694521bbc90#92
1,2026-07-29T18:18:23Z,25640237,249456,91213554983507857172279773708,75446726,967895700,3453830762,260580225800,0x1dda8806f361e8342512fd32221105fd6edf8795431ca1b6aecc88bf86515db4#1202
1,2026-08-01T15:35:59Z,25660961,601488,92508844116954087649907751137,73348740,3648588800,3502877304,256931636900,0x339562d3bc01a5ec27bc721b1729695c5cba99f104f2bfdebbdf8f6a0fd8ecce#248
1,2026-08-08T14:40:47Z,25710903,84,86133606385227803768026760268,84608482,19028863900,3261476865,275948607600,0xafe7537ac1c2b88414e113ae0307fefd4273c1611fc2bd2d65841b510bc6ecc7#253
1,2026-08-08T14:42:11Z,25710910,1764,92504859521386145258331938230,73355059,19005903400,3502726426,256942704100,0xc39c2fc95e26b18be2de2b0df1dedd8ab012a2a14c8f8838a910ec228c4edb78#57
1,2026-08-08T15:11:35Z,25711056,11928,92795513106172124893711460198,72896254,804794400,3513732118,256137909600,0xe27fdb5d3bf482ecaf179545f30332a1fde8d034cf4809fffd33492588e0d2fa#680
1,2026-08-08T18:30:23Z,25712046,162780,92505040646461412479395677902,73354771,804794400,3502733284,256942201000,0xc303336ac11f056a4b1049e42926607e8c40488b381ad4707765d8024dfa393f#886
1,2026-08-10T15:43:23Z,25725566,12,92795694231247392114775199870,72895969,804791300,3513738976,256137409700,0x4341f01a08c7e9c21b58850efb8fd14f7be4f54e412edc5eeef07437e17bddf2#547
1,2026-08-10T15:43:35Z,25725567,2460,92505221755454415096750635597,73354484,804791300,3502740142,256941698000,0x4c69226477f29ffd933d74c46ea7b60983661346730560ab899d1a16f7dbe665#193
1,2026-08-10T16:24:35Z,25725772,12,92795875340240394732130157565,72895685,804788200,3513745834,256136909800,0x8cc6ef43e23167a793d408c6a19039d53e5e3cfe91c1b31a35bf5aa3fe7b5af3#1233
1,2026-08-10T16:24:47Z,25725773,3372,92505402848472191864171535005,73354197,804788200,3502746999,256941195000,0x4e4d8283c8896ecd427b83de2938dbd94d0df897ef1495bb27f0a44aae472967#853
1,2026-08-10T17:20:59Z,25726054,12,92796056433258171499551056973,72895400,804785000,3513752691,256136409900,0xf5b62082f422ece401380ff094bc82f2fa60b7ddae6a6998a9aac7cefc51afe1#681
1,2026-08-10T17:21:11Z,25726055,2412,92505583961623810922992400511,73353910,804785000,3502753857,256940691900,0x620d6f781b4bee0e00dca94bbeb1af76ec5db53339b54dc66e2fdd5c6e4f40c0#18
1,2026-08-10T18:01:23Z,25726256,12,92796237546409790558371922479,72895116,804781900,3513759549,256135910000,0xaf5c2815afa7b8cdba98054bb225aac7522306e488bede81982772e43d8951be#16
1,2026-08-10T18:01:35Z,25726257,2664,92505765058787378088904843638,73353623,804781900,3502760714,256940188900,0xa24933a42ab35a14ea483a9cf5fba429a6180984eb8f3c2ffcbf6531958441ce#658
1,2026-08-10T18:45:59Z,25726478,12,92796418643573357724284365606,72894831,804778700,3513766406,256135410100,0xecd36bc280bbb3b926131a8b7e06d05f171ed35ff049d478666369026f65f94e#1899
1,2026-08-10T18:46:11Z,25726479,2736,92505946176072323378177216191,73353335,804778700,3502767573,256939685800,0x27904d89fecf33b02533c7be9c2908110cfc38200342742ce5f6d80b9e3f2f43#1696
1,2026-08-10T19:31:47Z,25726707,12,92796599760858303013556738159,72894546,804775600,3513773265,256134910200,0x9f73ddc44a4d752ec6b35cee4c2f56d56e266f79dca2a404c335d28e76ada181#911
1,2026-08-10T19:31:59Z,25726708,5281,92506127277356549216487682814,73353048,804775600,3502774430,256939182800,0x7ea6974c3c1bfe7fbb4e006292b7c9acdd8654fb1d026fb3ed7bd24cb49695d3#537
2,2026-08-10T21:00:00Z,25726708,1787,92506127277356549216487682814,73353048,0,3502774430,256939182800,carried in
2,2026-08-10T21:29:47Z,25727293,50412,92147715135694968247828748729,73924777,1000000000,3489203038,257938557800,0x1ec72e97fa8927aaf86e8799887673f6da0080aecabc747341124f67e5f0382c#30
2,2026-08-11T11:29:59Z,25731465,53676,90396522422637397382869278003,76816713,5000000000,3422893560,262935432800,0xa06d4bb290914c3197f6ad567f1eab95241d1802bde73c3883b3019f52da2612#598
2,2026-08-12T02:24:35Z,25735918,36,90687176007423377018248799971,76325105,842711500,3433899252,262092721300,0x2a9574c3b9881bc8b3f0676ef5030d4e58bb4cc0c15d7b6d0f082f7b630614a6#116
2,2026-08-12T02:25:11Z,25735921,1103689,90396703501139385985669265699,76816405,842711500,3422900416,262934906100,0xfcaa4c140918e9895b46fc7846579712d8693fba0022e329c5d403296d3ff616#17
3,2026-08-24T21:00:00Z,25735921,1156475,90396703501139385985669265699,76816405,0,3422900416,262934906100,carried in
3,2026-09-07T06:14:35Z,25923617,36,90650380378151395788276608781,76387079,735799500,3432505973,262199106600,0x95b1dafdb8bd9a04691257f80b4620e3a210443fc444459a9e39df9271acfbe6#644
3,2026-09-07T06:15:11Z,25923620,53089,90396861619414335493841247692,76816136,735799500,3422906404,262934446200,0xfc0cdd8f7df48ec7a5221604943967ad27b1a09973701e4325b41720e4c1eba1#288
4,2026-09-07T21:00:00Z,25923620,1209600,90396861619414335493841247692,76816136,0,3422906404,262934446200,carried in
5,2026-09-21T21:00:00Z,25923620,1209600,90396861619414335493841247692,76816136,0,3422906404,262934446200,carried in
6,2026-10-05T21:00:00Z,25923620,1209600,90396861619414335493841247692,76816136,0,3422906404,262934446200,carried in
7,2026-10-19T21:00:00Z,25923620,1209600,90396861619414335493841247692,76816136,0,3422906404,262934446200,carried in
8,2026-11-02T21:00:00Z,25923620,1061483,90396861619414335493841247692,76816136,0,3422906404,262934446200,carried in
8,2026-11-15T03:51:23Z,26417823,148117,97566398395037385373068181861,65941469,19321387400,3694383233,243613058800,0x137d912800123af439a82ca92c3206af67483cb513dc7174d206d59a3b95f2e9#88
9,2026-11-16T21:00:00Z,26417823,212195,97566398395037385373068181861,65941469,0,3694383233,243613058800,carried in
9,2026-11-19T07:56:35Z,26447772,997405,97559049861188350126961679067,65951403,18361400,3694104978,243631408700,0x1cf76c2d4123bc36a558c5cf299c20ee53b69fea82834cbc81cbc32f5035f494#48
10,2026-11-30T21:00:00Z,26447772,1209600,97559049861188350126961679067,65951403,0,3694104978,243631408700,carried in
```

## Run output (run_output_2026-12-14.txt, verbatim)
```
wA666 market-policy windows (what-if: example parameters, observe_only)

== pinned inputs
  PASS  pinned rust: sha256 9103b3607f4582d5..: https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/2449b304bb087eac56c1e31291bc5eea5d4d7a68/crates/execution/src/market_policy.rs
  PASS  pinned params: sha256 ee9feb60c31fcbf1..: https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/2449b304bb087eac56c1e31291bc5eea5d4d7a68/docs/examples/navcoin-market-ops-initial-parameters.json
  PASS  pinned routes: sha256 435dab6ec4d60d8b..: https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/2449b304bb087eac56c1e31291bc5eea5d4d7a68/tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json
  PASS  pinned reads: sha256 ba6a67342d8efdeb..: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/reads_key.jsonl
  PASS  pinned swaps: sha256 27adc52da64079f6..: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/swaps_2026-12-14.csv
  reads_windows.jsonl sha256 d511b7d8cc821938a4ec78abf5d491b1d869c894d430713b037fc1be3d072012

== example parameters (docs/examples/navcoin-market-ops-initial-parameters.json @2449b304)
  PASS  mode is observe_only: observe_only
  PASS  observation window 1,209,600 s (14 days)
  PASS  JSON discount weights and cap equal the Rust bootstrap weights (25/15/150, 2,500 bps)
  PASS  per-epoch cap = 1,000 bps of the funded reserve: 2,500.00
  discount trigger 300 bps, premium trigger 1000 bps, slippage limit 100 bps, floor factor 10000 bps; funded reserve $25,000.00, per-epoch cap $2,500.00, cooldown 3600 s
  venue: kind uniswap_v4, nav_guard_hook_required True, hook_code_hash_required True

== NAV floor per published epoch (routes-live-20261110T1950Z.json, A666 packets)
  PASS  route 0 is A666: A666
  epoch 1: verified_net_assets 3138619745591, circulating_supply 31386197455 -> nav_floor_usd_e8 100000000 (published nav_per_unit 100000000)
  epoch 2: verified_net_assets 2846375143580, circulating_supply 31590197455 -> nav_floor_usd_e8 90103113 (published nav_per_unit 90103113)
  epoch 3: verified_net_assets 2837672662306, circulating_supply 31489197455 -> nav_floor_usd_e8 90115750 (published nav_per_unit 90115750)
  epoch 4: verified_net_assets 2846684237306, circulating_supply 31589197455 -> nav_floor_usd_e8 90115750 (published nav_per_unit 90115750)
  epoch 5: verified_net_assets 2850787131092, circulating_supply 31593197455 -> nav_floor_usd_e8 90234207 (published nav_per_unit 90234207)
  epoch 6: verified_net_assets 2854917567674, circulating_supply 31597197455 -> nav_floor_usd_e8 90353505 (published nav_per_unit 90353505)
  epoch 7: verified_net_assets 2845377338474, circulating_supply 31528425350 -> nav_floor_usd_e8 90248000 (published nav_per_unit 90248000)
  epoch 8: verified_net_assets 3262800417390, circulating_supply 31517426515 -> nav_floor_usd_e8 103523693 (published nav_per_unit 103523693)
  epoch 9: verified_net_assets 3679481931346, circulating_supply 31519438511 -> nav_floor_usd_e8 116736912 (published nav_per_unit 116736912)
  PASS  every recomputed floor equals the published nav_per_unit
  case lowest: epoch 2, NAV floor 90103113 (USD 0.90103113); discount boundary 87400019, premium boundary 99113424
  case latest: epoch 9, NAV floor 116736912 (USD 1.16736912); discount boundary 113234804, premium boundary 128410603

== raw trace (reads_key.jsonl @4da24d1)
  PASS  wA666 decimals = 6 (L129)
  PASS  one Initialize log, hooks 0x0, sqrtPrice 2^96 (L12)
  PASS  90 Swap logs (L19) and 3 ModifyLiquidity logs (L18)
  PASS  each Swap log matches its row in swaps_2026-12-14.csv (block, log index, tx, sqrtPriceX96, tick): 90 rows
  PASS  liquidity after every block = the one full-range position (-887270..887270), 3,000,000,000
  Initialize 2026-07-27T21:55:11Z (block 25626970); first liquidity 2026-07-28T00:17:59Z (block 25627679); no liquidity for 8568 s in between, so the observations start at the first liquidity
  82 block-end states from 90 swaps and 1 seed (7 blocks hold more than one swap; each such block is one state with the summed USDC volume)

== window-end reads (reads_windows.jsonl)
  PASS  window 1 end 2026-08-10T21:00:00Z: block 25727145 (2026-08-10T20:59:59Z; next 2026-08-10T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L3, L4) equal the trace's state after block 25726708
  PASS  window 2 end 2026-08-24T21:00:00Z: block 25827590 (2026-08-24T20:59:59Z; next 2026-08-24T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L7, L8) equal the trace's state after block 25735921
  PASS  window 3 end 2026-09-07T21:00:00Z: block 25928023 (2026-09-07T20:59:59Z; next 2026-09-07T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L11, L12) equal the trace's state after block 25923620
  PASS  window 4 end 2026-09-21T21:00:00Z: block 26028422 (2026-09-21T20:59:59Z; next 2026-09-21T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L15, L16) equal the trace's state after block 25923620
  PASS  window 5 end 2026-10-05T21:00:00Z: block 26128717 (2026-10-05T20:59:59Z; next 2026-10-05T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L19, L20) equal the trace's state after block 25923620
  PASS  window 6 end 2026-10-19T21:00:00Z: block 26229167 (2026-10-19T20:59:59Z; next 2026-10-19T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L23, L24) equal the trace's state after block 25923620
  PASS  window 7 end 2026-11-02T21:00:00Z: block 26329642 (2026-11-02T20:59:59Z; next 2026-11-02T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L27, L28) equal the trace's state after block 25923620
  PASS  window 8 end 2026-11-16T21:00:00Z: block 26430140 (2026-11-16T20:59:59Z; next 2026-11-16T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L31, L32) equal the trace's state after block 26417823
  PASS  window 9 end 2026-11-30T21:00:00Z: block 26530644 (2026-11-30T20:59:59Z; next 2026-11-30T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L35, L36) equal the trace's state after block 26447772
  PASS  window 10 end 2026-12-14T21:00:00Z: block 26631068 (2026-12-14T20:59:59Z; next 2026-12-14T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L39, L40) equal the trace's state after block 26447772

== observations (our mapping; full table in observations.csv)
  one observation per block-end pool state: dt = seconds until the next state or the window end;
  price_usd_e8 = constant_product_spot_price_usd_e8 of the full-range position's virtual reserves
  (base = L*sqrtP/2^96 wA666 atoms, quote = L*2^96/sqrtP USDC atoms x 100); volume = USDC swapped in
  that block x 100; the state carried into a window counts with volume 0. USDC is taken at 1 USD.
  PASS  window 1: sum of dt = 1197721 s = end - max(start, first liquidity), <= 1209600
  PASS  window 2: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 3: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 4: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 5: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 6: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 7: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 8: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 9: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  window 10: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
  PASS  reserve-based price vs exact sqrtPrice price: largest gap over every observation (USD 1e-8 units): 1

== per window and NAV case
  PASS  window 1: last observation's price is the window-end read's price
  PASS  window 1 lowest: Rust depth formula (no fee, limit lifted) 23524749040 vs v4 23524749100 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 1 latest: Rust depth formula (no fee, limit lifted) 62296347103 vs v4 62296347100 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 2: last observation's price is the window-end read's price
  PASS  window 2 lowest: Rust depth formula (no fee, limit lifted) 17529025724 vs v4 17529025800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 2 latest: Rust depth formula (no fee, limit lifted) 56300623784 vs v4 56300623800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 3: last observation's price is the window-end read's price
  PASS  window 3 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 3 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 4: last observation's price is the window-end read's price
  PASS  window 4 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 4 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 5: last observation's price is the window-end read's price
  PASS  window 5 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 5 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 6: last observation's price is the window-end read's price
  PASS  window 6 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 6 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 7: last observation's price is the window-end read's price
  PASS  window 7 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 7 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 8: last observation's price is the window-end read's price
  PASS  window 8 lowest: Rust depth formula (no fee, limit lifted) 36850873070 vs v4 36850873100 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 8 latest: Rust depth formula (no fee, limit lifted) 75622471137 vs v4 75622471200 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 9: last observation's price is the window-end read's price
  PASS  window 9 lowest: Rust depth formula (no fee, limit lifted) 36832523156 vs v4 36832523200 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 9 latest: Rust depth formula (no fee, limit lifted) 75604121220 vs v4 75604121300 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 10: last observation's price is the window-end read's price
  PASS  window 10 lowest: Rust depth formula (no fee, limit lifted) 36832523156 vs v4 36832523200 USD 1e-8 before fee: within one USDC atom (100)
  PASS  window 10 latest: Rust depth formula (no fee, limit lifted) 75604121220 vs v4 75604121300 USD 1e-8 before fee: within one USDC atom (100)

== reading A (node envelope recompute path: every observation, no slippage gate)
win end (UTC)          swaps obs NAV case          end price  ft_bps fv_bps sev_bps uncapped resp   response cap  depth (v4+fee)  deploy cap  binding
  1 2026-08-10T21:00:00Z    82  74 lowest (epoch 2)    0.733530   9402    649    1476     4661  2500     6,250.00          235.39      235.39  depth_limited_cap
  1 2026-08-10T21:00:00Z    82  74 latest (epoch 9)    0.733530   9798   2329    3258     7685  2500     6,250.00          623.35      623.35  depth_limited_cap
  2 2026-08-24T21:00:00Z     4   5 lowest (epoch 2)    0.768164  10000  10000    1187     5780  2500     6,250.00          175.40      175.40  depth_limited_cap
  2 2026-08-24T21:00:00Z     4   5 latest (epoch 9)    0.768164  10000  10000    3129     8693  2500     6,250.00          563.36      563.36  depth_limited_cap
  3 2026-09-07T21:00:00Z     2   3 lowest (epoch 2)    0.768161  10000  10000    1174     5761  2500     6,250.00          175.40      175.40  depth_limited_cap
  3 2026-09-07T21:00:00Z     2   3 latest (epoch 9)    0.768161  10000  10000    3119     8678  2500     6,250.00          563.36      563.36  depth_limited_cap
  4 2026-09-21T21:00:00Z     0   1 lowest (epoch 2)    0.768161  10000      0    1174     4261  2500     6,250.00          175.40      175.40  depth_limited_cap
  4 2026-09-21T21:00:00Z     0   1 latest (epoch 9)    0.768161  10000      0    3119     7178  2500     6,250.00          563.36      563.36  depth_limited_cap
  5 2026-10-05T21:00:00Z     0   1 lowest (epoch 2)    0.768161  10000      0    1174     4261  2500     6,250.00          175.40      175.40  depth_limited_cap
  5 2026-10-05T21:00:00Z     0   1 latest (epoch 9)    0.768161  10000      0    3119     7178  2500     6,250.00          563.36      563.36  depth_limited_cap
  6 2026-10-19T21:00:00Z     0   1 lowest (epoch 2)    0.768161  10000      0    1174     4261  2500     6,250.00          175.40      175.40  depth_limited_cap
  6 2026-10-19T21:00:00Z     0   1 latest (epoch 9)    0.768161  10000      0    3119     7178  2500     6,250.00          563.36      563.36  depth_limited_cap
  7 2026-11-02T21:00:00Z     0   1 lowest (epoch 2)    0.768161  10000      0    1174     4261  2500     6,250.00          175.40      175.40  depth_limited_cap
  7 2026-11-02T21:00:00Z     0   1 latest (epoch 9)    0.768161  10000      0    3119     7178  2500     6,250.00          563.36      563.36  depth_limited_cap
  8 2026-11-16T21:00:00Z     1   2 lowest (epoch 2)    0.659415  10000  10000    1321     5981  2500     6,250.00          368.74      368.74  depth_limited_cap
  8 2026-11-16T21:00:00Z     1   2 latest (epoch 9)    0.659415  10000  10000    3233     8849  2500     6,250.00          756.70      756.70  depth_limited_cap
  9 2026-11-30T21:00:00Z     1   2 lowest (epoch 2)    0.659514  10000  10000    2380     7570  2500     6,250.00          368.56      368.56  depth_limited_cap
  9 2026-11-30T21:00:00Z     1   2 latest (epoch 9)    0.659514  10000  10000    4050    10075  2500     6,250.00          756.51      756.51  depth_limited_cap
 10 2026-12-14T21:00:00Z     0   1 lowest (epoch 2)    0.659514  10000      0    2380     6070  2500     6,250.00          368.56      368.56  depth_limited_cap
 10 2026-12-14T21:00:00Z     0   1 latest (epoch 9)    0.659514  10000      0    4050     8575  2500     6,250.00          756.51      756.51  depth_limited_cap

== reading B (replay_evm_venue_evidence L261-278: an observation more than the slippage limit from a
   boundary is ineligible; any Err from quote_cost_to_reach_price_usd_e8 excludes it)
  1 lowest (epoch 2)  eligible 5/74; response 0 bps; cap $0.00; excluded: 69 SlippageLimitExceeded
  1 latest (epoch 9)  eligible 4/74; response 469 bps; cap $0.00; excluded: 70 SlippageLimitExceeded
  2 lowest (epoch 2)  eligible 0/5: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 5 SlippageLimitExceeded
  2 latest (epoch 9)  eligible 0/5: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 5 SlippageLimitExceeded
  3 lowest (epoch 2)  eligible 0/3: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 3 SlippageLimitExceeded
  3 latest (epoch 9)  eligible 0/3: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 3 SlippageLimitExceeded
  4 lowest (epoch 2)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  4 latest (epoch 9)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  5 lowest (epoch 2)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  5 latest (epoch 9)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  6 lowest (epoch 2)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  6 latest (epoch 9)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  7 lowest (epoch 2)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  7 latest (epoch 9)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
  8 lowest (epoch 2)  eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 2 SlippageLimitExceeded
  8 latest (epoch 9)  eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 2 SlippageLimitExceeded
  9 lowest (epoch 2)  eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 2 SlippageLimitExceeded
  9 latest (epoch 9)  eligible 0/2: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 2 SlippageLimitExceeded
 10 lowest (epoch 2)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded
 10 latest (epoch 9)  eligible 0/1: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap; excluded: 1 SlippageLimitExceeded

== Rust depth function on each window-end state (fee 0, slippage limit lifted) vs v4 before fee
  1 lowest (epoch 2)  rust 23524749040  v4 23524749100  with the 100 bps limit: SlippageLimitExceeded
  1 latest (epoch 9)  rust 62296347103  v4 62296347100  with the 100 bps limit: SlippageLimitExceeded
  2 lowest (epoch 2)  rust 17529025724  v4 17529025800  with the 100 bps limit: SlippageLimitExceeded
  2 latest (epoch 9)  rust 56300623784  v4 56300623800  with the 100 bps limit: SlippageLimitExceeded
  3 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  3 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  4 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  4 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  5 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  5 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  6 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  6 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  7 lowest (epoch 2)  rust 17529485664  v4 17529485700  with the 100 bps limit: SlippageLimitExceeded
  7 latest (epoch 9)  rust 56301083730  v4 56301083800  with the 100 bps limit: SlippageLimitExceeded
  8 lowest (epoch 2)  rust 36850873070  v4 36850873100  with the 100 bps limit: SlippageLimitExceeded
  8 latest (epoch 9)  rust 75622471137  v4 75622471200  with the 100 bps limit: SlippageLimitExceeded
  9 lowest (epoch 2)  rust 36832523156  v4 36832523200  with the 100 bps limit: SlippageLimitExceeded
  9 latest (epoch 9)  rust 75604121220  v4 75604121300  with the 100 bps limit: SlippageLimitExceeded
 10 lowest (epoch 2)  rust 36832523156  v4 36832523200  with the 100 bps limit: SlippageLimitExceeded
 10 latest (epoch 9)  rust 75604121220  v4 75604121300  with the 100 bps limit: SlippageLimitExceeded

wrote windows.csv (20 rows) and observations.csv (91 rows)

Checks:
- PASS  pinned rust: sha256 9103b3607f4582d5..: https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/2449b304bb087eac56c1e31291bc5eea5d4d7a68/crates/execution/src/market_policy.rs
- PASS  pinned params: sha256 ee9feb60c31fcbf1..: https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/2449b304bb087eac56c1e31291bc5eea5d4d7a68/docs/examples/navcoin-market-ops-initial-parameters.json
- PASS  pinned routes: sha256 435dab6ec4d60d8b..: https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/2449b304bb087eac56c1e31291bc5eea5d4d7a68/tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json
- PASS  pinned reads: sha256 ba6a67342d8efdeb..: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/reads_key.jsonl
- PASS  pinned swaps: sha256 27adc52da64079f6..: https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/4da24d1f70ad3f4e7b25e285ab8cca416e0452bb/2026-12-15-wa666-pool-discount/swaps_2026-12-14.csv
- PASS  mode is observe_only: observe_only
- PASS  observation window 1,209,600 s (14 days)
- PASS  JSON discount weights and cap equal the Rust bootstrap weights (25/15/150, 2,500 bps)
- PASS  per-epoch cap = 1,000 bps of the funded reserve: 2,500.00
- PASS  route 0 is A666: A666
- PASS  every recomputed floor equals the published nav_per_unit
- PASS  wA666 decimals = 6 (L129)
- PASS  one Initialize log, hooks 0x0, sqrtPrice 2^96 (L12)
- PASS  90 Swap logs (L19) and 3 ModifyLiquidity logs (L18)
- PASS  each Swap log matches its row in swaps_2026-12-14.csv (block, log index, tx, sqrtPriceX96, tick): 90 rows
- PASS  liquidity after every block = the one full-range position (-887270..887270), 3,000,000,000
- PASS  window 1 end 2026-08-10T21:00:00Z: block 25727145 (2026-08-10T20:59:59Z; next 2026-08-10T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L3, L4) equal the trace's state after block 25726708
- PASS  window 2 end 2026-08-24T21:00:00Z: block 25827590 (2026-08-24T20:59:59Z; next 2026-08-24T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L7, L8) equal the trace's state after block 25735921
- PASS  window 3 end 2026-09-07T21:00:00Z: block 25928023 (2026-09-07T20:59:59Z; next 2026-09-07T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L11, L12) equal the trace's state after block 25923620
- PASS  window 4 end 2026-09-21T21:00:00Z: block 26028422 (2026-09-21T20:59:59Z; next 2026-09-21T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L15, L16) equal the trace's state after block 25923620
- PASS  window 5 end 2026-10-05T21:00:00Z: block 26128717 (2026-10-05T20:59:59Z; next 2026-10-05T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L19, L20) equal the trace's state after block 25923620
- PASS  window 6 end 2026-10-19T21:00:00Z: block 26229167 (2026-10-19T20:59:59Z; next 2026-10-19T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L23, L24) equal the trace's state after block 25923620
- PASS  window 7 end 2026-11-02T21:00:00Z: block 26329642 (2026-11-02T20:59:59Z; next 2026-11-02T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L27, L28) equal the trace's state after block 25923620
- PASS  window 8 end 2026-11-16T21:00:00Z: block 26430140 (2026-11-16T20:59:59Z; next 2026-11-16T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L31, L32) equal the trace's state after block 26417823
- PASS  window 9 end 2026-11-30T21:00:00Z: block 26530644 (2026-11-30T20:59:59Z; next 2026-11-30T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L35, L36) equal the trace's state after block 26447772
- PASS  window 10 end 2026-12-14T21:00:00Z: block 26631068 (2026-12-14T20:59:59Z; next 2026-12-14T21:00:11Z) is the last at or before the end, and getSlot0/getLiquidity (L39, L40) equal the trace's state after block 26447772
- PASS  window 1: sum of dt = 1197721 s = end - max(start, first liquidity), <= 1209600
- PASS  window 2: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 3: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 4: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 5: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 6: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 7: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 8: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 9: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  window 10: sum of dt = 1209600 s = end - max(start, first liquidity), <= 1209600
- PASS  reserve-based price vs exact sqrtPrice price: largest gap over every observation (USD 1e-8 units): 1
- PASS  window 1: last observation's price is the window-end read's price
- PASS  window 1 lowest: Rust depth formula (no fee, limit lifted) 23524749040 vs v4 23524749100 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 1 latest: Rust depth formula (no fee, limit lifted) 62296347103 vs v4 62296347100 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 2: last observation's price is the window-end read's price
- PASS  window 2 lowest: Rust depth formula (no fee, limit lifted) 17529025724 vs v4 17529025800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 2 latest: Rust depth formula (no fee, limit lifted) 56300623784 vs v4 56300623800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 3: last observation's price is the window-end read's price
- PASS  window 3 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 3 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 4: last observation's price is the window-end read's price
- PASS  window 4 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 4 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 5: last observation's price is the window-end read's price
- PASS  window 5 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 5 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 6: last observation's price is the window-end read's price
- PASS  window 6 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 6 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 7: last observation's price is the window-end read's price
- PASS  window 7 lowest: Rust depth formula (no fee, limit lifted) 17529485664 vs v4 17529485700 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 7 latest: Rust depth formula (no fee, limit lifted) 56301083730 vs v4 56301083800 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 8: last observation's price is the window-end read's price
- PASS  window 8 lowest: Rust depth formula (no fee, limit lifted) 36850873070 vs v4 36850873100 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 8 latest: Rust depth formula (no fee, limit lifted) 75622471137 vs v4 75622471200 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 9: last observation's price is the window-end read's price
- PASS  window 9 lowest: Rust depth formula (no fee, limit lifted) 36832523156 vs v4 36832523200 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 9 latest: Rust depth formula (no fee, limit lifted) 75604121220 vs v4 75604121300 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 10: last observation's price is the window-end read's price
- PASS  window 10 lowest: Rust depth formula (no fee, limit lifted) 36832523156 vs v4 36832523200 USD 1e-8 before fee: within one USDC atom (100)
- PASS  window 10 latest: Rust depth formula (no fee, limit lifted) 75604121220 vs v4 75604121300 USD 1e-8 before fee: within one USDC atom (100)
67 PASS, 0 FAIL
```

## wa666_policy_windows.py (full source, sha256 f66f508207c4a6ad5e952eb36bf35843efc8156740a9a1ad9c501b1dcf31b7bf)
```python
#!/usr/bin/env python3
"""wA666 market-policy windows: Post Fiat's market_policy.rs (postfiatl1v2 2449b304), ported to Python in
market_policy.py, applied to each 14-day window of the wA666/USDC Uniswap v4 trace through the Dec 14, 2026 close.

WHAT-IF ONLY. docs/examples/navcoin-market-ops-initial-parameters.json is an example file in mode "observe_only".
It does not govern the wA666 pool, A666 or any deployment; nothing upstream was changed.

  python3 wa666_policy_windows.py run     rebuild every row from pinned public files (keyless; default)
  python3 wa666_policy_windows.py fetch   re-pull the window-end block headers and StateView reads into
                                          reads_windows.jsonl from public Ethereum nodes (keyless)

Standard library only. `run` fetches five pinned files from raw.githubusercontent.com, checks each sha256,
reads reads_windows.jsonl from this folder and writes windows.csv and observations.csv here.
"""
import csv
import datetime as dt
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
from math import isqrt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I leaves the script's folder off sys.path
import market_policy as mp  # noqa: E402

# ---------------------------------------------------------------- pinned inputs
UPSTREAM_COMMIT = "2449b304bb087eac56c1e31291bc5eea5d4d7a68"
TRACE_COMMIT = "4da24d1f70ad3f4e7b25e285ab8cca416e0452bb"
UP = f"https://raw.githubusercontent.com/postfiatorg/postfiatl1v2/{UPSTREAM_COMMIT}/"
TR = f"https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/{TRACE_COMMIT}/2026-12-15-wa666-pool-discount/"
PINNED = {
    "rust": (UP + "crates/execution/src/market_policy.rs",
             "9103b3607f4582d59aca3c66da69ec183f71a0289646c32eca4989e4ed814b42"),
    "params": (UP + "docs/examples/navcoin-market-ops-initial-parameters.json",
               "ee9feb60c31fcbf16cad2d4bbda2ad183d7e105d61cade074505230384da264e"),
    "routes": (UP + "tools/nav-proof-watch/fixtures/routes-live-20261110T1950Z.json",
               "435dab6ec4d60d8b29411b3024dc0085e9b698a22e7699fdb5982946aef05dba"),
    "reads": (TR + "reads_key.jsonl",
              "ba6a67342d8efdeb22065fa3b1c73bcd931c394df47b42149a26767be3e9e9b4"),
    "swaps": (TR + "swaps_2026-12-14.csv",
              "27adc52da64079f6f6c55fa450eafa61a6bd2f715105e01377276d44e660b482"),
}
WINDOW_READS = os.path.join(HERE, "reads_windows.jsonl")

# ---------------------------------------------------------------- chain constants
POOL_ID = "0xc5f1e4b5bb07c0718eddcc3d102dc751b8953ec25bb05cdc14d95419d4d16e98"
STATEVIEW = "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"   # currency0
WA666 = "0xee4c92edb03efdd9b519339edc19ad70c69a9be5"  # currency1
SEL_SLOT0 = "0xc815641c"      # getSlot0(bytes32)
SEL_LIQ = "0xfa6793d5"        # getLiquidity(bytes32)
TOPIC_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
TOPIC_MODIFY = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"
TOPIC_INIT = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
Q96 = 1 << 96
MAX_FEE = 1_000_000
CLOSE = dt.datetime(2026, 12, 14, 21, 0, 0, tzinfo=dt.timezone.utc)  # 4:00 PM ET, the trace's close
N_WINDOWS = 10
RPC_URLS = ["https://gateway.tenderly.co/public/mainnet", "https://ethereum-rpc.publicnode.com",
            "https://eth-mainnet.public.blastapi.io"]
UA = {"User-Agent": "crypto-rates-notes/1.0", "Content-Type": "application/json"}

CHECKS = []


def check(name, ok, detail=""):
    line = f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {detail}" if detail else "")
    CHECKS.append((bool(ok), line))
    print("  " + line)


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def usd(e8, nd=2):
    return f"{e8 / 1e8:,.{nd}f}"


# ---------------------------------------------------------------- network (keyless)
def http(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def pinned(name):
    url, want = PINNED[name]
    for attempt in range(4):
        try:
            raw = http(url)
            break
        except Exception:  # transient raw.githubusercontent errors
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    got = hashlib.sha256(raw).hexdigest()
    check(f"pinned {name}: sha256 {got[:16]}..", got == want, url)
    return raw


def rpc(method, params):
    last = None
    for attempt in range(6):
        for url in RPC_URLS:
            body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
            try:
                r = json.loads(http(url, body))
                if r.get("result") is not None:
                    return url, body, r
                last = r.get("error")
            except Exception as e:  # free nodes rate-limit and time out: back off, try the next
                last = str(e)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{method} failed on every node: {last}")


# ---------------------------------------------------------------- v4 math (Uniswap v4-core SqrtPriceMath/SwapMath)
def mul_div_up(a, b, d):
    q, r = divmod(a * b, d)
    return q + (1 if r else 0)


def div_up(a, d):
    q, r = divmod(a, d)
    return q + (1 if r else 0)


def amount0_delta_up(sa, sb, liq):
    """USDC (currency0) needed to move sqrtPrice between sa and sb, rounded up (SqrtPriceMath.getAmount0Delta)."""
    if sa > sb:
        sa, sb = sb, sa
    return div_up(mul_div_up(liq << 96, sb - sa, sb), sa)


def swap_fee_pips(protocol_fee_word, lp_fee):
    """Total swap fee for a zeroForOne swap (USDC in): ProtocolFeeLibrary.calculateSwapFee."""
    pf = protocol_fee_word & 0xFFF
    return pf + lp_fee - pf * lp_fee // MAX_FEE


def v4_cost_to_reach(sqrt_cur, sqrt_target, liq, fee_pips):
    """USDC atoms in (input before fee, fee) to push the price of wA666 up to sqrt_target in one full-range step.
    SwapMath.computeSwapStep with exact input large enough to reach the target: fee = ceil(in * fee / (1e6 - fee))."""
    a_in = amount0_delta_up(sqrt_target, sqrt_cur, liq)
    return a_in, mul_div_up(a_in, fee_pips, MAX_FEE - fee_pips)


def sqrt_for_price_e8(price_e8):
    """Largest sqrtPriceX96 at or under which wA666 costs at least price_e8 USD (1e-8) per token."""
    return isqrt(Q96 * Q96 * 100_000_000 // price_e8)


def signed(v, bits):
    return v - (1 << bits) if v >> (bits - 1) else v


def words(h):
    h = h[2:] if h.startswith("0x") else h
    return [int(h[i:i + 64], 16) for i in range(0, len(h), 64)]


# ---------------------------------------------------------------- fetch: window-end reads
def window_ends():
    close = int(CLOSE.timestamp())
    return [close - (N_WINDOWS - 1 - i) * 1_209_600 for i in range(N_WINDOWS)]


def fetch():
    out = []

    def rec(label, url, body, resp):
        out.append({"label": label, "url": url, "request": body, "response": resp,
                    "pulled_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})

    def header(b):
        url, body, r = rpc("eth_getBlockByNumber", [hex(b), False])
        res = r["result"]
        reduced = {"number": res["number"], "hash": res["hash"], "parentHash": res["parentHash"],
                   "timestamp": res["timestamp"]}
        return url, body, {"jsonrpc": r.get("jsonrpc"), "id": r.get("id"), "result": reduced}

    cache = {}

    def ts_of(b):
        if b not in cache:
            cache[b] = header(b)
        return int(cache[b][2]["result"]["timestamp"], 16)

    lo_anchor, hi_anchor = 25626970, 26631068  # wA666 Initialize block; the trace's close block
    for end in window_ends():
        lo, hi = lo_anchor, hi_anchor
        if ts_of(hi) <= end:
            b = hi
        else:  # last block with timestamp <= end
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if ts_of(mid) <= end:
                    lo = mid
                else:
                    hi = mid
            b = lo
        assert ts_of(b) <= end < ts_of(b + 1)
        for x in (b, b + 1):
            url, body, resp = cache[x]
            rec(f"block {x} header (window end {iso(end)})", url, body, resp)
        for sel, name in ((SEL_SLOT0, "getSlot0"), (SEL_LIQ, "getLiquidity")):
            url, body, resp = rpc("eth_call", [{"to": STATEVIEW, "data": sel + POOL_ID[2:]}, hex(b)])
            rec(f"StateView.{name} wA666 @{b} (window end {iso(end)})", url, body, resp)
        print(f"window end {iso(end)}: block {b}")
    with open(WINDOW_READS, "w", encoding="utf-8", newline="\n") as f:
        for r in out:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print(f"wrote {len(out)} reads to reads_windows.jsonl")


# ---------------------------------------------------------------- run
def load_jsonl(raw):
    return [json.loads(x) for x in raw.decode("utf-8").splitlines()]


def find(lines, label):
    hits = [(i, r) for i, r in enumerate(lines, 1) if r.get("label") == label]
    assert len(hits) == 1, label
    return hits[0]


def run():
    print("wA666 market-policy windows (what-if: example parameters, observe_only)\n")
    print("== pinned inputs")
    pinned("rust")
    params = json.loads(pinned("params"))
    routes = json.loads(pinned("routes"))
    reads = load_jsonl(pinned("reads"))
    swaps_csv = [r for r in csv.DictReader(io.StringIO(pinned("swaps").decode("utf-8"))) if r["pool"] == "wA666"]
    with open(WINDOW_READS, "rb") as f:
        wraw = f.read()
    print(f"  reads_windows.jsonl sha256 {hashlib.sha256(wraw).hexdigest()}")
    wreads = load_jsonl(wraw)

    # -- example parameters (what-if)
    print("\n== example parameters (docs/examples/navcoin-market-ops-initial-parameters.json @2449b304)")
    mpp, ar, win, venue = params["market_policy"], params["alignment_reserve"], params["windows"], params["venue"]
    check("mode is observe_only", params["mode"] == "observe_only", params["mode"])
    window_seconds = win["minimum_observation_window_seconds"]
    check("observation window 1,209,600 s (14 days)", window_seconds == 1_209_600)
    weights = mp.bootstrap_discount_response_weights()
    check("JSON discount weights and cap equal the Rust bootstrap weights (25/15/150, 2,500 bps)",
          (mpp["discount_time_weight"], mpp["discount_volume_weight"], mpp["discount_severity_weight"],
           mpp["max_discount_response_bps"]) == (weights.time_weight, weights.volume_weight,
                                                 weights.severity_weight, weights.max_response_bps))
    funded = ar["initial_funding_usd_e8"]
    per_epoch = ar["initial_per_epoch_reserve_deploy_cap_usd_e8"]
    check("per-epoch cap = 1,000 bps of the funded reserve", per_epoch == funded * ar[
        "initial_per_epoch_reserve_deploy_cap_bps_of_funded_reserve"] // 10_000, usd(per_epoch))
    trig_d, trig_p, slip = mpp["discount_trigger_bps"], mpp["premium_trigger_bps"], mpp["slippage_limit_bps"]
    print(f"  discount trigger {trig_d} bps, premium trigger {trig_p} bps, slippage limit {slip} bps, "
          f"floor factor {mpp['floor_factor_bps']} bps; funded reserve ${usd(funded)}, per-epoch cap "
          f"${usd(per_epoch)}, cooldown {ar['cooldown_seconds']} s")
    print(f"  venue: kind {venue['kind']}, nav_guard_hook_required {venue['nav_guard_hook_required']}, "
          f"hook_code_hash_required {venue['hook_code_hash_required']}")

    # -- NAV cases from the routes fixture packets, through compute_nav_floor_with_unit_scale (node path)
    print("\n== NAV floor per published epoch (routes-live-20261110T1950Z.json, A666 packets)")
    route = routes["routes"][0]
    check("route 0 is A666", route["symbol"] == "A666", route["symbol"])
    unit_scale = 10 ** 6
    floors = {}
    for p in sorted(route["source"]["proof"]["packets"], key=lambda p: p["epoch"]):
        f = mp.compute_nav_floor_with_unit_scale(p["verified_net_assets"], p["circulating_supply"],
                                                 mpp["floor_factor_bps"], unit_scale).nav_floor_usd_e8
        floors[p["epoch"]] = (f, p)
        print(f"  epoch {p['epoch']}: verified_net_assets {p['verified_net_assets']}, circulating_supply "
              f"{p['circulating_supply']} -> nav_floor_usd_e8 {f} (published nav_per_unit {p['nav_per_unit']})")
    check("every recomputed floor equals the published nav_per_unit",
          all(f == p["nav_per_unit"] for f, p in floors.values()))
    low_epoch = min(floors, key=lambda e: (floors[e][0], e))
    latest_epoch = max(floors)
    cases = [("lowest", low_epoch, floors[low_epoch][0]), ("latest", latest_epoch, floors[latest_epoch][0])]
    for name, e, f in cases:
        print(f"  case {name}: epoch {e}, NAV floor {f} (USD {f / 1e8:.8f}); discount boundary "
              f"{mp.compute_discount_boundary(f, trig_d)}, premium boundary {mp.compute_premium_boundary(f, trig_p)}")

    # -- raw trace from the archive (reads_key.jsonl at 4da24d1)
    print("\n== raw trace (reads_key.jsonl @4da24d1)")
    li, init = find(reads, "blockscout Initialize logs wA666")
    lm, mod = find(reads, "blockscout ModifyLiquidity logs wA666")
    ls, sw = find(reads, "blockscout Swap logs wA666")
    ld, dec = find(reads, "wA666.decimals @close")
    check(f"wA666 decimals = 6 (L{ld})", int(dec["response"]["result"], 16) == 6)
    il = init["response"]["result"]
    check(f"one Initialize log, hooks 0x0, sqrtPrice 2^96 (L{li})", len(il) == 1 and
          words(il[0]["data"])[2] == 0 and words(il[0]["data"])[3] == Q96 and
          il[0]["topics"][2][-40:] == USDC[2:] and il[0]["topics"][3][-40:] == WA666[2:])
    t_init = int(il[0]["timeStamp"], 16)

    events = []  # (block, logIndex, ts, kind, payload)
    for x in mod["response"]["result"]:
        assert x["topics"][0] == TOPIC_MODIFY and x["topics"][1] == POOL_ID
        w = words(x["data"])
        events.append((int(x["blockNumber"], 16), int(x["logIndex"], 16), int(x["timeStamp"], 16), "modify",
                       {"lower": signed(w[0], 256), "upper": signed(w[1], 256), "delta": signed(w[2], 256),
                        "tx": x["transactionHash"]}))
    for x in sw["response"]["result"]:
        assert x["topics"][0] == TOPIC_SWAP and x["topics"][1] == POOL_ID
        w = words(x["data"])
        events.append((int(x["blockNumber"], 16), int(x["logIndex"], 16), int(x["timeStamp"], 16), "swap",
                       {"amount0": signed(w[0], 256), "amount1": signed(w[1], 256), "sqrtp": w[2], "liq": w[3],
                        "tick": signed(w[4], 256), "fee": w[5], "tx": x["transactionHash"]}))
    events.sort(key=lambda e: (e[0], e[1]))
    nswap = sum(1 for e in events if e[3] == "swap")
    check(f"90 Swap logs (L{ls}) and 3 ModifyLiquidity logs (L{lm})", nswap == 90 and len(events) == 93)
    trace_rows = [(int(r["block"]), int(r["log_index"]), r["tx"].lower(), int(r["sqrt_price_x96_after_event"]),
                   int(r["tick_event"])) for r in swaps_csv]
    log_rows = [(e[0], e[1], e[4]["tx"].lower(), e[4]["sqrtp"], e[4]["tick"]) for e in events if e[3] == "swap"]
    check("each Swap log matches its row in swaps_2026-12-14.csv (block, log index, tx, sqrtPriceX96, tick)",
          trace_rows == log_rows, f"{len(log_rows)} rows")

    # Pool state after each block: replay ModifyLiquidity per position; in-range liquidity at the block-end tick.
    positions = {}
    states = []  # one per block with a swap or liquidity change: (ts, block, sqrtp, L, volume_usdc_atoms, refs)
    sqrtp, tick = Q96, 0
    i = 0
    while i < len(events):
        blk = events[i][0]
        vol, refs = 0, []
        while i < len(events) and events[i][0] == blk:
            b, lx, ts, kind, p = events[i]
            if kind == "modify":
                positions[(p["lower"], p["upper"])] = positions.get((p["lower"], p["upper"]), 0) + p["delta"]
            else:
                sqrtp, tick = p["sqrtp"], p["tick"]
                vol += abs(p["amount0"])
                refs.append(f"{p['tx']}#{lx}")
            i += 1
        L = sum(v for (lo, hi), v in positions.items() if lo <= tick < hi)
        states.append((ts, blk, sqrtp, L, vol, refs))
    full_range = (-887270, 887270)
    check("liquidity after every block = the one full-range position (-887270..887270), 3,000,000,000",
          all(s[3] == 3_000_000_000 for s in states) and positions.get(full_range) == 3_000_000_000 and
          all(v == 0 for k, v in positions.items() if k != full_range))
    t_seed = states[0][0]
    print(f"  Initialize {iso(t_init)} (block {int(il[0]['blockNumber'], 16)}); first liquidity {iso(t_seed)} "
          f"(block {states[0][1]}); no liquidity for {t_seed - t_init} s in between, so the observations start "
          f"at the first liquidity")
    # one blocks-with-several-swaps note: those swaps are merged into one block-end state (sum of their volume)
    multi = [s for s in states if len(s[5]) > 1]
    print(f"  {len(states)} block-end states from {nswap} swaps and 1 seed ({len(multi)} blocks hold more than "
          f"one swap; each such block is one state with the summed USDC volume)")

    # -- window-end reads (reads_windows.jsonl)
    print("\n== window-end reads (reads_windows.jsonl)")
    ends = window_ends()
    wend = []
    for k, end in enumerate(ends, 1):
        hdr = [(n, r) for n, r in enumerate(wreads, 1) if r["label"].startswith("block ") and
               r["label"].endswith(f"(window end {iso(end)})")]
        s0 = [(n, r) for n, r in enumerate(wreads, 1) if r["label"].startswith("StateView.getSlot0") and
              r["label"].endswith(f"(window end {iso(end)})")]
        lq = [(n, r) for n, r in enumerate(wreads, 1) if r["label"].startswith("StateView.getLiquidity") and
              r["label"].endswith(f"(window end {iso(end)})")]
        (n1, h1), (n2, h2) = hdr
        b = int(h1["response"]["result"]["number"], 16)
        t1, t2 = int(h1["response"]["result"]["timestamp"], 16), int(h2["response"]["result"]["timestamp"], 16)
        ok_block = int(h2["response"]["result"]["number"], 16) == b + 1 and t1 <= end < t2 and \
            h2["response"]["result"]["parentHash"] == h1["response"]["result"]["hash"]
        (ns, rs), (nl, rl) = s0[0], lq[0]
        sw0 = words(rs["response"]["result"])
        s_sqrt, s_tick, s_pf, s_lp = sw0[0], signed(sw0[1], 256), sw0[2], sw0[3]
        s_liq = int(rl["response"]["result"], 16)
        prior = [s for s in states if s[1] <= b]
        exp = prior[-1]
        ok_state = s_sqrt == exp[2] and s_liq == exp[3] and \
            rs["request"]["params"][1] == hex(b) and rl["request"]["params"][1] == hex(b)
        check(f"window {k} end {iso(end)}: block {b} ({iso(t1)}; next {iso(t2)}) is the last at or before the end, "
              f"and getSlot0/getLiquidity (L{ns}, L{nl}) equal the trace's state after block {exp[1]}",
              ok_block and ok_state)
        wend.append({"end": end, "block": b, "block_ts": t1, "sqrtp": s_sqrt, "tick": s_tick, "liq": s_liq,
                     "fee": swap_fee_pips(s_pf, s_lp), "lines": (n1, n2, ns, nl), "pf": s_pf, "lp": s_lp})

    # -- observations per window
    def obs_for(start, end):
        """(dt, price_e8, volume_e8, pool, ref, ts) for the state carried in plus each block-end state inside."""
        carried = [s for s in states if s[0] <= start]
        inside = [s for s in states if start < s[0] <= end]
        seq = ([(start, carried[-1], True)] if carried else []) + [(s[0], s, False) for s in inside]
        out = []
        for j, (t, s, is_carried) in enumerate(seq):
            t_next = seq[j + 1][0] if j + 1 < len(seq) else end
            L, sp = s[3], s[2]
            base = L * sp // Q96                    # wA666 atoms (virtual reserve of the full-range position)
            quote = (L * Q96 // sp) * 100           # USDC atoms -> USD e8 (1 USDC = 1 USD)
            pool = mp.ConstantProductPoolState(base_reserve_atoms=base, quote_reserve_usd_e8=quote,
                                               unit_scale=unit_scale, fee_bps=6)
            price = mp.constant_product_spot_price_usd_e8(pool)
            vol = 0 if is_carried else s[4] * 100
            ref = "carried in" if is_carried else ("seed " + str(s[1]) if not s[5] else ";".join(s[5]))
            out.append((t_next - t, price, vol, pool, ref, t, s[2], s[1]))
        return out

    print("\n== observations (our mapping; full table in observations.csv)")
    print("  one observation per block-end pool state: dt = seconds until the next state or the window end;")
    print("  price_usd_e8 = constant_product_spot_price_usd_e8 of the full-range position's virtual reserves")
    print("  (base = L*sqrtP/2^96 wA666 atoms, quote = L*2^96/sqrtP USDC atoms x 100); volume = USDC swapped in")
    print("  that block x 100; the state carried into a window counts with volume 0. USDC is taken at 1 USD.")
    windows, obs_rows, maxdiff = [], [], 0
    for k, end in enumerate(ends, 1):
        start = end - window_seconds
        obs = obs_for(start, end)
        for o in obs:
            exact = Q96 * Q96 * 100_000_000 // (o[6] * o[6])
            maxdiff = max(maxdiff, abs(exact - o[1]))
        total = sum(o[0] for o in obs)
        want = end - max(start, t_seed)
        check(f"window {k}: sum of dt = {total} s = end - max(start, first liquidity), <= {window_seconds}",
              total == want and total <= window_seconds)
        windows.append((k, start, end, obs))
    check("reserve-based price vs exact sqrtPrice price: largest gap over every observation (USD 1e-8 units)",
          maxdiff <= 1, str(maxdiff))

    # -- readings
    rows = []
    print("\n== per window and NAV case")
    for (k, start, end, obs), we in zip(windows, wend):
        nswaps = sum(len(o[4].split(";")) for o in obs if o[4].startswith("0x"))
        vobs = [mp.VenueObservation(dt_seconds=o[0], price_usd_e8=o[1], volume_usd_e8=o[2]) for o in obs]
        end_price = obs[-1][1]
        check(f"window {k}: last observation's price is the window-end read's price",
              obs[-1][6] == we["sqrtp"])
        for case, epoch, floor in cases:
            db = mp.compute_discount_boundary(floor, trig_d)
            pb = mp.compute_premium_boundary(floor, trig_p)
            # Reading A: the node's envelope recompute path, every observation, no slippage gate.
            m = mp.compute_discount_metrics(vobs, floor, trig_d, window_seconds)
            resp = mp.compute_discount_response_bps(m.response_curve_metrics())
            uncapped = (weights.time_weight * m.frequency_time_bps + weights.volume_weight * m.frequency_volume_bps
                        + weights.severity_weight * m.severity_bps) // mp.WEIGHT_DENOM
            if end_price < db:
                a_in, fee = v4_cost_to_reach(we["sqrtp"], sqrt_for_price_e8(db), we["liq"], we["fee"])
            else:
                a_in, fee = 0, 0
            depth = (a_in + fee) * 100
            limits = mp.ReserveDeployLimits(available_alignment_reserve_usd_e8=funded, venue_policy_cap_usd_e8=per_epoch,
                                            depth_limited_cap_usd_e8=depth, cooldown_limited_cap_usd_e8=funded)
            cap = mp.compute_reserve_deploy_cap(funded, resp, limits)
            order = [("available_alignment_reserve", funded), ("venue_policy_cap (per-epoch)", per_epoch),
                     ("response_cap", cap.response_cap_usd_e8), ("depth_limited_cap", depth),
                     ("cooldown_limited_cap", funded)]
            binding = next(n for n, v in order if v == cap.reserve_deploy_cap_usd_e8)
            # Rust's own depth function on the same window-end state, with the slippage limit lifted and no fee,
            # as a cross-check of the v4 figure before fee.
            last_pool = obs[-1][3]
            try:
                rust_pre = mp.quote_cost_to_reach_price_usd_e8(
                    mp.ConstantProductPoolState(base_reserve_atoms=last_pool.base_reserve_atoms,
                                                quote_reserve_usd_e8=last_pool.quote_reserve_usd_e8,
                                                unit_scale=unit_scale, fee_bps=0), db, 10_000) if end_price < db else 0
            except mp.MarketPolicyError as e:
                rust_pre = type(e).__name__
            try:
                rust_limit = mp.quote_cost_to_reach_price_usd_e8(last_pool, db, slip) if end_price < db else 0
            except mp.MarketPolicyError as e:
                rust_limit = type(e).__name__
            # Reading B: replay_evm_venue_evidence's L261-278 gate on each observation.
            elig, excl, latest_depth_b = [], {}, 0
            for o in obs:
                err = None
                if o[1] < db:
                    try:
                        mp.quote_cost_to_reach_price_usd_e8(o[3], db, slip)
                    except mp.MarketPolicyError as e:
                        err = type(e).__name__
                if err is None and o[1] > pb:
                    try:
                        mp.quote_cost_to_reach_price_usd_e8(o[3], pb, slip)
                    except mp.MarketPolicyError as e:
                        err = type(e).__name__
                if err:
                    excl[err] = excl.get(err, 0) + 1
                    continue
                latest_depth_b = mp.quote_cost_to_reach_price_usd_e8(o[3], db, slip) if o[1] < db else 0
                elig.append(mp.VenueObservation(dt_seconds=o[0], price_usd_e8=o[1], volume_usd_e8=o[2]))
            if elig:
                mb = mp.compute_discount_metrics(elig, floor, trig_d, window_seconds)
                rb = mp.compute_discount_response_bps(mb.response_curve_metrics())
                capb = mp.compute_reserve_deploy_cap(funded, rb, mp.ReserveDeployLimits(
                    available_alignment_reserve_usd_e8=funded, venue_policy_cap_usd_e8=per_epoch,
                    depth_limited_cap_usd_e8=latest_depth_b, cooldown_limited_cap_usd_e8=funded))
                b_text = f"eligible {len(elig)}/{len(obs)}; response {rb} bps; cap ${usd(capb.reserve_deploy_cap_usd_e8)}"
            else:
                b_text = f"eligible 0/{len(obs)}: IneligibleEvidence (market_policy.rs lines 292-294), no automatic cap"
            excl_text = ", ".join(f"{v} {n}" for n, v in sorted(excl.items())) or "none"
            breach_dt = m.breach_time_seconds
            rows.append({
                "window": k, "start_utc": iso(start), "end_utc": iso(end), "end_block": we["block"],
                "swaps": nswaps, "observations": len(obs), "nav_case": f"{case} (epoch {epoch})",
                "nav_floor_usd_e8": floor, "discount_boundary_usd_e8": db, "end_price_usd_e8": end_price,
                "breach_time_seconds": breach_dt, "frequency_time_bps": m.frequency_time_bps,
                "frequency_volume_bps": m.frequency_volume_bps, "severity_bps": m.severity_bps,
                "response_uncapped_bps": uncapped, "response_bps": resp,
                "response_cap_usd_e8": cap.response_cap_usd_e8, "per_epoch_cap_usd_e8": per_epoch,
                "depth_v4_usdc_atoms_before_fee": a_in, "depth_v4_fee_atoms": fee, "depth_limited_cap_usd_e8": depth,
                "rust_depth_no_fee_no_limit_usd_e8": rust_pre, "rust_depth_with_limit": rust_limit,
                "available_usd_e8": funded, "cooldown_cap_usd_e8": funded,
                "reserve_deploy_cap_usd_e8": cap.reserve_deploy_cap_usd_e8, "binding": binding,
                "readingB_eligible": len(elig), "readingB_excluded": excl_text, "readingB": b_text,
                "swap_fee_pips": we["fee"]})
            if isinstance(rust_pre, int) and end_price < db:
                gap = abs(rust_pre - a_in * 100)
                check(f"window {k} {case}: Rust depth formula (no fee, limit lifted) {rust_pre} vs v4 {a_in * 100} "
                      f"USD 1e-8 before fee: within one USDC atom (100)", gap <= 100)
        for o in obs:
            obs_rows.append({"window": k, "state_ts_utc": iso(o[5]), "block": o[7], "dt_seconds": o[0],
                             "sqrt_price_x96": o[6], "price_usd_e8": o[1], "volume_usd_e8": o[2],
                             "base_reserve_atoms": o[3].base_reserve_atoms,
                             "quote_reserve_usd_e8": o[3].quote_reserve_usd_e8, "source": o[4]})

    # -- print the window table
    print("\n== reading A (node envelope recompute path: every observation, no slippage gate)")
    print("win end (UTC)          swaps obs NAV case          end price  ft_bps fv_bps sev_bps uncapped resp   "
          "response cap  depth (v4+fee)  deploy cap  binding")
    for r in rows:
        print(f"{r['window']:>3} {r['end_utc']} {r['swaps']:>5} {r['observations']:>3} {r['nav_case']:<17} "
              f"{r['end_price_usd_e8'] / 1e8:>10.6f} {r['frequency_time_bps']:>6} {r['frequency_volume_bps']:>6} "
              f"{r['severity_bps']:>7} {r['response_uncapped_bps']:>8} {r['response_bps']:>5} "
              f"{usd(r['response_cap_usd_e8']):>12} {usd(r['depth_limited_cap_usd_e8']):>15} "
              f"{usd(r['reserve_deploy_cap_usd_e8']):>11}  {r['binding']}")
    print("\n== reading B (replay_evm_venue_evidence L261-278: an observation more than the slippage limit from a")
    print("   boundary is ineligible; any Err from quote_cost_to_reach_price_usd_e8 excludes it)")
    for r in rows:
        print(f"{r['window']:>3} {r['nav_case']:<17} {r['readingB']}; excluded: {r['readingB_excluded']}")
    print("\n== Rust depth function on each window-end state (fee 0, slippage limit lifted) vs v4 before fee")
    for r in rows:
        print(f"{r['window']:>3} {r['nav_case']:<17} rust {r['rust_depth_no_fee_no_limit_usd_e8']}  "
              f"v4 {r['depth_v4_usdc_atoms_before_fee'] * 100}  with the 100 bps limit: {r['rust_depth_with_limit']}")

    with open(os.path.join(HERE, "windows.csv"), "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(HERE, "observations.csv"), "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(obs_rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(obs_rows)
    print(f"\nwrote windows.csv ({len(rows)} rows) and observations.csv ({len(obs_rows)} rows)")
    print("\nChecks:")
    for _, line in CHECKS:
        print(f"- {line}")
    n_pass = sum(ok for ok, _ in CHECKS)
    print(f"{n_pass} PASS, {len(CHECKS) - n_pass} FAIL")
    return 0 if n_pass == len(CHECKS) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")  # LF output on every OS
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "fetch":
        fetch()
    elif cmd == "run":
        sys.exit(run())
    else:
        sys.exit(__doc__)
```

## compare_tests.py (full source, sha256 7e6b35ab730546c21d646bafc3e8dcbfadccde894e2d1cedca7bb44ed5d59d1a)
```python
#!/usr/bin/env python3
"""Print every value the seven ported Rust tests assert, both sides, as market_policy.py computes them.

Runs the seven tests in test_market_policy.py with each assertion recorded: the Rust line (from the comment on
the assertion), its kind (eq = assert_eq!, true/false = assert!, err = assert_eq!(.., Err(..))), and the left
and right values in the order the assertion is written. Exits non-zero if any pair differs.
Usage: python3 compare_tests.py
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # python -I leaves the script's folder off sys.path
import test_market_policy as t  # noqa: E402

SRC = open(os.path.join(HERE, "test_market_policy.py"), encoding="utf-8").read().splitlines()
ROWS = []


def rust_line(lineno):
    """The `# L...` comment on the assertion: on its first line or the line that closes it."""
    for j in range(lineno - 1, min(lineno + 8, len(SRC))):
        if "# L" in SRC[j]:
            return SRC[j].split("# ")[-1].strip()
    return "?"


def caller_line():
    f = sys._getframe(2)
    while f and f.f_code.co_filename != t.__file__:
        f = f.f_back
    return f.f_lineno if f else 0


class Recorder(t.MarketPolicyRustTests):
    def _rec(self, kind, expected, got):
        ROWS.append((self._testMethodName, rust_line(caller_line()), kind, expected, got))

    def assertEqual(self, first, second, msg=None):
        # The ported tests follow Rust's assert_eq!(expected, actual) order where Rust does; the recorded
        # pair is (first, second) as written, both shown.
        self._rec("eq", first, second)
        super().assertEqual(first, second, msg)

    def assertTrue(self, expr, msg=None):
        self._rec("true", True, bool(expr))
        super().assertTrue(expr, msg)

    def assertFalse(self, expr, msg=None):
        self._rec("false", False, bool(expr))
        super().assertFalse(expr, msg)

    def assert_err(self, variant, func, *args):
        try:
            result = func(*args)
            got = f"Ok({result!r})"
        except t.MarketPolicyError as err:
            got = f"Err({type(err).__name__})"
        ROWS.append((self._testMethodName, rust_line(caller_line_err()), "err", f"Err({variant.__name__})", got))
        super().assert_err(variant, func, *args)


def caller_line_err():
    f = sys._getframe(2)
    return f.f_lineno


if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")  # LF output on every OS
    suite = unittest.TestSuite(Recorder(n) for n in t.RUST_TEST_NAMES)
    result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
    last = None
    for name, line, kind, exp, got in ROWS:
        if name != last:
            print(f"\n{name}")
            last = name
        same = "same" if exp == got else "DIFF"
        print(f"  {line:<12} {kind:<5} {exp!s:>40} | {got!s:<40} {same}")
    n_tests = result.testsRun
    print(f"\n{n_tests} tests, {len(ROWS)} recorded assertions, {sum(1 for r in ROWS if r[3] == r[4])} same, "
          f"failures {len(result.failures)}, errors {len(result.errors)}")
    sys.exit(0 if result.wasSuccessful() and all(r[3] == r[4] for r in ROWS) else 1)
```

## test_market_policy.py (full source, sha256 a0f0249e2150156a418c9ce07e4043907526d7cbd0b75719f3a979cd11b9897a)
```python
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
```

## market_policy.py (full source, sha256 edc6f3c5aadbe9ddea6a8ee21301fdea8456c534b43667585ca6852474feccb6)
```python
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
```
