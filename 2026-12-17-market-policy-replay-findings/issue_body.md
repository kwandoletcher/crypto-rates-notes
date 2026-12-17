All references are to main `8df902e9`. This is the venue-control path that [`docs/navcoins/uniswap-pool.md` L158](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/docs/navcoins/uniswap-pool.md#L158) describes as "Controlled-launch/follow-up work", and the example parameters are `observe_only`, so nothing live depends on it. I'm raising three behaviours now, before reserve-deploy caps leave `observe_only`. Each has a characterization test that asserts current behaviour, in [`crates/execution/tests/market_policy_replay_findings.rs`](https://github.com/kwandoletcher/postfiatl1v2/blob/4524fbfb72954f2b3b166e54cf2b1a1d5ea153ad/crates/execution/tests/market_policy_replay_findings.rs) on a fork branch cut from `8df902e9` (the test commit adds only that file; a second commit adds the fork's CI workflow). `market_policy.rs` is unchanged. CI on the fork: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49956630250. No fix is proposed.

**1. `replay_evm_venue_evidence` and its slippage limit have no caller**

Outside `crates/execution/src/market_policy.rs`, `git grep -n -I` at `8df902e9` finds no use of `replay_evm_venue_evidence`, `VenueEvidenceReplayConfig` or `quote_cost_to_reach_price_usd_e8`. `slippage_limit_bps` appears only in `docs/examples/navcoin-market-ops-initial-parameters.json`.

The cold-start runbook lists a "1 percent slippage limit for replay quotes" ([L45](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/docs/runbooks/navcoin-market-ops-cold-start.md#L45)). It also says to stop and leave caps at zero if "route or pool state cannot be replayed exactly" ([L199](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/docs/runbooks/navcoin-market-ops-cold-start.md#L199)). Step 13 ([L172-L175](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/docs/runbooks/navcoin-market-ops-cold-start.md#L172-L175)) runs `postfiat-node replay-envelope`, which goes:
- `group_04.rs` [L2645](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/node/src/main_parts/cli_dispatch_parts/group_04.rs#L2645);
- `replay_market_ops_bundle`, then `replay_market_ops_bundle_data` ([L3715](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/node/src/vault_bridge_workflows.rs#L3715));
- `recompute_market_ops_replay_envelope` ([L3780](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/node/src/vault_bridge_workflows.rs#L3780)).

That function calls `compute_discount_metrics`, `compute_discount_response_bps` and `compute_reserve_deploy_cap` on operator-supplied observations, with an operator-supplied depth limit ([L3860-L3879](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/node/src/vault_bridge_workflows.rs#L3860-L3879)). Its evidence root is `market_ops_evidence_root` over those observations ([L3833](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/node/src/vault_bridge_workflows.rs#L3833)), not `market_ops_evm_evidence_root` over an EVM bundle. The execution-side `recompute_market_ops_envelope` ([`nav_vault_asset_execution.rs` L10198](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/execution/src/nav_vault_asset_execution.rs#L10198)) does the same.

Test `replay_refuses_evidence_that_the_recompute_path_caps` uses a pool held 400 bps under NAV for the whole window. `replay_evm_venue_evidence` returns `IneligibleEvidence`, because reaching the 0.97 boundary is a 105 bps move against a 100 bps limit. The same observation through those three calls gives a response of 2,500 bps and a reserve-deploy cap of $1,000, set by the depth figure the caller supplies. The node function is `pub(super)`, so the test makes the three calls itself rather than calling it.

Another reading: the replay may be meant to run off-node, as a reviewer's check before an operator signs the envelope. If so, step 13 doesn't run it, and the runbook could say who does.

**2. `quote_cost_to_reach_price_usd_e8` overflows u128 at the crate's default unit scale**

[L371](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/execution/src/market_policy.rs#L371) computes `target_price × base_atoms × quote_reserve` before dividing by `unit_scale`. At `DEFAULT_UNIT_SCALE` (1e18), a pool of 190 tokens at 0.965 USD fits, and 200 tokens returns `Overflow`. The replay treats any error from that call as an ineligible observation ([L261-L269](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/execution/src/market_policy.rs#L261-L269)). So for an 18-decimal pool of that size or larger near 1 USD, every state under the discount boundary is counted ineligible, with no sign that the cause is arithmetic: the discount response reads 0, or the replay returns `IneligibleEvidence` when no other state is left. Test `quote_cost_overflow_at_default_unit_scale_counts_as_ineligible` pins both sizes, in a direct call and in a replay.

The pool doc lists the a651 token as 18 decimals ([L70](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/docs/navcoins/uniswap-pool.md#L70)), and `decimals()` on `0x1e55EDa7ce0788E8b624456C4d401A33bD83b62e` returns 18. I have not read that pool's reserves. L158 says this path is not the live a651 pool hook, so this matters only if the replay is later pointed at an 18-decimal pool with `unit_scale` 1e18. wA666 (`0xee4c92edb03efdd9b519339edc19ad70c69a9be5`) returns 6, and at the 1e6 scale its pool is far below the limit. Both reads were at block 26646750:
```
curl -s -X POST -H 'Content-Type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x1e55EDa7ce0788E8b624456C4d401A33bD83b62e","data":"0x313ce567"},"0x19698de"]}' https://gateway.tenderly.co/public/mainnet
```

**3. The slippage gate drops the observations furthest under the boundary**

An observation under the boundary is eligible only if the pool can be moved to the boundary within the slippage limit ([L261-L269](https://github.com/postfiatorg/postfiatl1v2/blob/8df902e9c1a1bbdfd8d298290a5a68b0d1153a1c/crates/execution/src/market_policy.rs#L261-L269)). So the deepest discounts are the ones excluded. Test `slippage_gate_drops_the_deepest_discount_observations` uses NAV 1.00, trigger 300 bps, limit 100 bps and a 14-day window, as in the example parameters:

| pool over the window | replayed discount response | same observations, no gate |
|---|---:|---:|
| all at 0.965 (52 bps from the boundary) | 2,500 | 2,500 |
| 10% at 0.965, 90% at 0.95 | 1,825 | 2,500 |
| 10% at 1.00, 90% at 0.90 | 0 | 2,500 |
| all at 0.96 (test 1) | `IneligibleEvidence` | 2,500 |

Another reading: excluding states that can't be moved to the boundary within the limit may be the intended fail-closed rule. Even so, the response falls as the discount deepens.

These are observations against the code at `8df902e9`, with tests. They aren't vulnerability reports, and I'm not asking for a particular fix.
