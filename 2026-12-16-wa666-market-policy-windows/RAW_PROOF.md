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

## Pinned
Results commit `a5023b6`; this commit adds only RAW_PROOF.md and clean_clone_rerun.txt (2026-12-16T17:15:13Z fresh clone from GitHub, Linux x86_64, Python 3.14.4) of `a5023b6`: run output byte-identical, 67 PASS, Ran 7 tests OK, 59 of 59 the same, SHA256SUMS OK, no tracked file changed.
