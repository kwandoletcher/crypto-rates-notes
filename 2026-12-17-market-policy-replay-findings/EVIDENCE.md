# NAVCoin market-policy venue-evidence replay: three behaviours with characterization tests (postfiatl1v2 #793)

Issue: https://github.com/postfiatorg/postfiatl1v2/issues/793 (body sha256 99c6b70232d34a345db82419cb5bfe7ec4a3b0d4ca9558fc1008f5618e2d531b; `issue_body.md` here is the posted body)
Test commit on the fork, cut from main 8df902e9: https://github.com/kwandoletcher/postfiatl1v2/commit/4524fbfb72954f2b3b166e54cf2b1a1d5ea153ad (adds only `crates/execution/tests/market_policy_replay_findings.rs`; `market_policy_replay_findings.rs` here is that file)
Fork CI: https://github.com/kwandoletcher/postfiatl1v2/actions/runs/49956630250 (branch `ci/market-policy-replay-findings` = the test commit plus workflow commit 6170883e; `ci_workflow.yml` here is that workflow)

Characterization tests: they assert current behaviour at main 8df902e9 and propose no fix. `market_policy.rs` is unchanged (its sha256 9103b360... is the value upstream pins in `formal/lean/navcoin-vault/lean-check.toml`). This path is described upstream as future work (`docs/navcoins/uniswap-pool.md` L158) and the example parameters are `observe_only`.

## 1. Behaviour to test, with results

| behaviour (issue section) | test | fork CI result |
|---|---|---|
| 1. replay has no caller; the runbook's recompute path caps what the replay refuses | `replay_refuses_evidence_that_the_recompute_path_caps` | ci_results.txt L20: `... ok` |
| 2. quote cost overflows u128 at the default unit scale; the replay counts it as ineligible | `quote_cost_overflow_at_default_unit_scale_counts_as_ineligible` | ci_results.txt L21: `... ok` |
| 3. slippage gate drops the deepest-discount observations | `slippage_gate_drops_the_deepest_discount_observations` | ci_results.txt L22: `... ok` |

```
ci_results.txt L23: [The three characterization tests] test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
clean_clone_transcript.txt L35: test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```
`clean_clone_transcript.txt` is a fresh `git clone` of the fork branch in WSL, checked out at the test commit; it also runs `rustfmt --check` and `clippy -D warnings` (both EXIT=0).

## 2. No caller at 8df902e9 (`clean_clone_transcript.txt`, HEAD~1 = 8df902e9)

```
clean_clone_transcript.txt L13: $ git grep -n -I replay_evm_venue_evidence HEAD~1 -- . ':!crates/execution/src/market_policy.rs'
clean_clone_transcript.txt L14: (no match)
clean_clone_transcript.txt L15: $ git grep -n -I VenueEvidenceReplayConfig HEAD~1 -- . ':!crates/execution/src/market_policy.rs'
clean_clone_transcript.txt L16: (no match)
clean_clone_transcript.txt L17: $ git grep -n -I quote_cost_to_reach_price_usd_e8 HEAD~1 -- . ':!crates/execution/src/market_policy.rs'
clean_clone_transcript.txt L18: (no match)
clean_clone_transcript.txt L19: $ git grep -n -I slippage_limit_bps HEAD~1 -- . ':!crates/execution/src/market_policy.rs'
clean_clone_transcript.txt L20: HEAD~1:docs/examples/navcoin-market-ops-initial-parameters.json:31:    "slippage_limit_bps": 100,
clean_clone_transcript.txt L22: 9103b3607f4582d59aca3c66da69ec183f71a0289646c32eca4989e4ed814b42  crates/execution/src/market_policy.rs
```
In the transcript, "(no match)" is printed by the transcript script when git grep exits 1 with no output, and EXIT=n is each command's exit status.
The fork CI asserts the first three greps return no match (ci_results.txt L7-L12; the step fails on any match).

## 3. The assertions (`crates/execution/tests/market_policy_replay_findings.rs` at 4524fbfb)

Behaviour 1:
```
L174:     assert_eq!(
L175:         replay(pool_states, SMALL_SCALE),
L176:         Err(MarketPolicyError::IneligibleEvidence)
L177:     );
L189:     assert_eq!(MAX_DISCOUNT_RESPONSE_BPS, response);
L203:     assert_eq!(usd(1_000), cap.reserve_deploy_cap_usd_e8);
```
Behaviour 2 (L211-L222):
```
fn quote_cost_overflow_at_default_unit_scale_counts_as_ineligible() {
    let pool = |tokens: u128| ConstantProductPoolState {
        base_reserve_atoms: tokens * DEFAULT_UNIT_SCALE,
        quote_reserve_usd_e8: tokens * 96_500_000,
        unit_scale: DEFAULT_UNIT_SCALE,
        fee_bps: 30,
    };
    assert!(quote_cost_to_reach_price_usd_e8(pool(190), BOUNDARY_USD_E8, 100).is_ok());
    assert_eq!(
        quote_cost_to_reach_price_usd_e8(pool(200), BOUNDARY_USD_E8, 100),
        Err(MarketPolicyError::Overflow)
    );
```
In a replay (L246, L251):
```
test L246:     assert_eq!(0, fits.ineligible_observation_count);
test L251:     assert_eq!(1, overflows.ineligible_observation_count);
```
Behaviour 3:
```
L281:     assert_eq!(1_825, report.discount_response_bps);
L282:     assert_eq!(2_500, ungated_response(&deeper));
L291:     assert_eq!(0, report.discount_response_bps);
L292:     assert_eq!(2_500, ungated_response(&deepest));
```

## 4. Venue token decimals (`token_reads_output.txt`)

```
token_reads_output.txt L1: Run at 2026-12-17T02:11:58Z: python token_reads.py (keyless eth_call at block 26646750 = 0x19698de, https://gateway.tenderly.co/public/mainnet)
token_reads_output.txt L2: wA666 0xee4c92edb03efdd9b519339edc19ad70c69a9be5 block 26646750 decimals() 0x0000000000000000000000000000000000000000000000000000000000000006 = 6; symbol() = wA666
token_reads_output.txt L3: a651 0x1e55EDa7ce0788E8b624456C4d401A33bD83b62e block 26646750 decimals() 0x0000000000000000000000000000000000000000000000000000000000000012 = 18; symbol() = a651
```
Replay (a651):
```
curl -s -X POST -H 'Content-Type: application/json' --data '{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"0x1e55EDa7ce0788E8b624456C4d401A33bD83b62e","data":"0x313ce567"},"0x19698de"]}' https://gateway.tenderly.co/public/mainnet
```
Expected `0x0000000000000000000000000000000000000000000000000000000000000012` (18). For wA666 use `0xee4c92edb03efdd9b519339edc19ad70c69a9be5`; expected `...06` (6). The a651 pool's reserves were not read.

## 5. Files

- `market_policy_replay_findings.rs`: the test file at the test commit.
- `ci_workflow.yml`, `ci_results.txt`: the fork workflow and the result lines of the cited run (Actions logs need a GitHub login and expire).
- `clean_clone_transcript.txt`: fresh clone, grep, sha256, tests, rustfmt, clippy.
- `token_reads.py`, `token_reads_output.txt`: `decimals()` and `symbol()` at block 26646750.
- `issue_body.md`: the issue body as posted.

## 6. The test file (`crates/execution/tests/market_policy_replay_findings.rs` at 4524fbfb)

```rust
//! Characterization tests for the NAVCoin market-policy venue-evidence replay,
//! written against main 8df902e9. They assert current behaviour; they do not
//! propose a fix. `market_policy.rs` is not modified (its hash is pinned in
//! `formal/lean/navcoin-vault/lean-check.toml`).
//!
//! Shared setup: NAV 1.00 USD, discount trigger 300 bps (boundary 0.97 USD),
//! premium trigger 1,000 bps, slippage limit 100 bps and a 14-day window, as in
//! `docs/examples/navcoin-market-ops-initial-parameters.json`.

use postfiat_execution::market_policy::{
    compute_discount_metrics, compute_discount_response_bps, compute_reserve_deploy_cap,
    quote_cost_to_reach_price_usd_e8, replay_evm_venue_evidence, ConstantProductPoolState,
    MarketPolicyError, ReserveDeployLimits, VenueEvidenceReplayConfig, VenueObservation,
    DEFAULT_UNIT_SCALE, MAX_DISCOUNT_RESPONSE_BPS, USD_SCALE,
};
use postfiat_types::{
    market_ops_evm_evidence_root, MarketOpsEvmEvidenceBundle, MarketOpsEvmHeaderEvidence,
    MarketOpsEvmLogEvidence, MarketOpsEvmPoolStateEvidence, MarketOpsEvmReceiptEvidence,
    MarketOpsHookCheckpointEvidence,
};

const START: u64 = 1_000;
const WINDOW: u64 = 1_209_600;
const NAV_USD_E8: u128 = USD_SCALE;
const BOUNDARY_USD_E8: u128 = 97_000_000;
const SMALL_SCALE: u128 = 100;

fn usd(amount: u128) -> u128 {
    amount * USD_SCALE
}

fn config(unit_scale: u128) -> VenueEvidenceReplayConfig {
    VenueEvidenceReplayConfig {
        expected_venue_id: [0x37; 32],
        expected_pool_config_hash: [0x38; 32],
        expected_hook_code_hash: [0x39; 32],
        unit_scale,
        nav_floor_usd_e8: NAV_USD_E8,
        discount_trigger_bps: 300,
        premium_trigger_bps: 1_000,
        slippage_limit_bps: 100,
        data_window_start: START,
        data_window_end: START + WINDOW,
    }
}

/// One pool state; `price_usd_e8` must equal quote * unit_scale / base (the replay checks it).
fn state(
    sequence: u64,
    timestamp: u64,
    dt_seconds: u64,
    base_reserve_atoms: u128,
    quote_reserve_usd_e8: u128,
    price_usd_e8: u128,
) -> MarketOpsEvmPoolStateEvidence {
    MarketOpsEvmPoolStateEvidence {
        block_number: 1,
        observation_sequence: sequence,
        timestamp,
        dt_seconds,
        checkpoint_count: 1,
        price_usd_e8,
        volume_usd_e8: usd(1_000),
        zero_for_one: true,
        fee_bps: 30,
        liquidity: 100,
        base_reserve_atoms,
        quote_reserve_usd_e8,
        replayable: true,
    }
}

/// Same shape as `evm_evidence_bundle()` in market_policy.rs's own tests.
fn bundle(pool_states: Vec<MarketOpsEvmPoolStateEvidence>) -> MarketOpsEvmEvidenceBundle {
    let swap_count = pool_states.len() as u64;
    MarketOpsEvmEvidenceBundle {
        encoding_version: 1,
        chain_id: 1,
        venue_id: [0x37; 32],
        pool_id: [0xab; 32],
        pool_manager: [0x11; 20],
        hook_address: [0x22; 20],
        pool_config_hash: [0x38; 32],
        hook_code_hash: [0x39; 32],
        headers: vec![MarketOpsEvmHeaderEvidence {
            block_number: 1,
            block_hash: [0x01; 32],
            parent_hash: [0x02; 32],
            state_root: [0x03; 32],
            receipts_root: [0x04; 32],
            timestamp: START,
        }],
        receipts: vec![MarketOpsEvmReceiptEvidence {
            block_number: 1,
            transaction_index: 0,
            receipt_hash: [0x05; 32],
            status: true,
            logs_root: [0x06; 32],
        }],
        logs: vec![MarketOpsEvmLogEvidence {
            block_number: 1,
            transaction_index: 0,
            log_index: 0,
            address: [0x22; 20],
            topics: vec![[0x07; 32], [0xab; 32]],
            data_hash: [0x08; 32],
        }],
        hook_checkpoints: vec![MarketOpsHookCheckpointEvidence {
            block_number: 1,
            log_index: 0,
            pool_id: [0xab; 32],
            checkpoint_count: 1,
            swap_count,
            depth_count: 1,
            swap_root: [0x09; 32],
            depth_root: [0x0a; 32],
            pftl_state_hash: [0x0b; 32],
        }],
        pool_states,
    }
}

fn replay(
    pool_states: Vec<MarketOpsEvmPoolStateEvidence>,
    unit_scale: u128,
) -> Result<postfiat_execution::market_policy::VenueEvidenceReplayReport, MarketPolicyError> {
    let bundle = bundle(pool_states);
    let root = market_ops_evm_evidence_root(&bundle).expect("evidence root");
    replay_evm_venue_evidence(&bundle, root, config(unit_scale))
}

/// The response the replay would give with its slippage gate removed: every
/// observation, through the same metric and curve functions.
fn ungated_response(pool_states: &[MarketOpsEvmPoolStateEvidence]) -> u128 {
    let observations: Vec<VenueObservation> = pool_states
        .iter()
        .map(|state| VenueObservation {
            dt_seconds: u128::from(state.dt_seconds),
            price_usd_e8: state.price_usd_e8,
            volume_usd_e8: state.volume_usd_e8,
        })
        .collect();
    let metrics = compute_discount_metrics(&observations, NAV_USD_E8, 300, u128::from(WINDOW))
        .expect("discount metrics");
    compute_discount_response_bps(metrics.response_curve_metrics()).expect("response")
}

/// Behaviour 1. `replay_evm_venue_evidence` has no caller outside market_policy.rs
/// at 8df902e9. The runbook's `postfiat-node replay-envelope` step reaches
/// `recompute_market_ops_replay_envelope` (crates/node/src/vault_bridge_workflows.rs
/// L3780, `pub(super)`), which calls `compute_discount_metrics` (L3860),
/// `compute_discount_response_bps` (L3867) and `compute_reserve_deploy_cap` (L3871)
/// on operator-supplied observations, with an operator-supplied depth limit (L3879).
/// That function is not reachable from this crate, so the second half of this test
/// makes the same three calls itself. The execution-side twin is
/// `recompute_market_ops_envelope` (nav_vault_asset_execution.rs L10198).
#[test]
fn replay_refuses_evidence_that_the_recompute_path_caps() {
    // The pool sits 400 bps under NAV for the whole window.
    let pool_states = vec![state(1, START, WINDOW, 100, 96_000_000, 96_000_000)];

    // Replay: moving 0.96 to the 0.97 boundary is 105 bps, over the 100 bps limit,
    // so the only observation is ineligible and the replay refuses the evidence.
    let pool = ConstantProductPoolState {
        base_reserve_atoms: 100,
        quote_reserve_usd_e8: 96_000_000,
        unit_scale: SMALL_SCALE,
        fee_bps: 30,
    };
    assert_eq!(
        quote_cost_to_reach_price_usd_e8(pool, BOUNDARY_USD_E8, 100),
        Err(MarketPolicyError::SlippageLimitExceeded)
    );
    assert_eq!(
        replay(pool_states, SMALL_SCALE),
        Err(MarketPolicyError::IneligibleEvidence)
    );

    // Recompute path: the same observation through the node's three calls.
    let observations = [VenueObservation {
        dt_seconds: u128::from(WINDOW),
        price_usd_e8: 96_000_000,
        volume_usd_e8: usd(1_000),
    }];
    let metrics = compute_discount_metrics(&observations, NAV_USD_E8, 300, u128::from(WINDOW))
        .expect("discount metrics");
    let response =
        compute_discount_response_bps(metrics.response_curve_metrics()).expect("response");
    assert_eq!(MAX_DISCOUNT_RESPONSE_BPS, response);
    let cap = compute_reserve_deploy_cap(
        usd(25_000),
        response,
        ReserveDeployLimits {
            available_alignment_reserve_usd_e8: usd(25_000),
            venue_policy_cap_usd_e8: usd(2_500),
            // Operator-supplied, as at vault_bridge_workflows.rs L3879.
            depth_limited_cap_usd_e8: usd(1_000),
            cooldown_limited_cap_usd_e8: usd(25_000),
        },
    )
    .expect("reserve deploy cap");
    assert_eq!(usd(6_250), cap.response_cap_usd_e8);
    assert_eq!(usd(1_000), cap.reserve_deploy_cap_usd_e8);
}

/// Behaviour 2. At the crate's DEFAULT_UNIT_SCALE (1e18 atoms per token),
/// `quote_cost_to_reach_price_usd_e8` overflows u128 at L371 for a pool of 200
/// tokens priced at 0.965 USD (190 tokens still fit), and the replay counts that
/// error as an ineligible observation (L261-L269).
#[test]
fn quote_cost_overflow_at_default_unit_scale_counts_as_ineligible() {
    let pool = |tokens: u128| ConstantProductPoolState {
        base_reserve_atoms: tokens * DEFAULT_UNIT_SCALE,
        quote_reserve_usd_e8: tokens * 96_500_000,
        unit_scale: DEFAULT_UNIT_SCALE,
        fee_bps: 30,
    };
    assert!(quote_cost_to_reach_price_usd_e8(pool(190), BOUNDARY_USD_E8, 100).is_ok());
    assert_eq!(
        quote_cost_to_reach_price_usd_e8(pool(200), BOUNDARY_USD_E8, 100),
        Err(MarketPolicyError::Overflow)
    );

    // In a replay, one state at 0.965 (inside the slippage limit) and one at par.
    let states = |tokens: u128| {
        vec![
            state(
                1,
                START,
                WINDOW / 2,
                tokens * DEFAULT_UNIT_SCALE,
                tokens * 96_500_000,
                96_500_000,
            ),
            state(
                2,
                START + WINDOW / 2,
                WINDOW / 2,
                100 * DEFAULT_UNIT_SCALE,
                usd(100),
                NAV_USD_E8,
            ),
        ]
    };
    let fits = replay(states(190), DEFAULT_UNIT_SCALE).expect("190-token replay");
    assert_eq!(0, fits.ineligible_observation_count);
    assert_eq!(2, fits.eligible_observations.len());
    assert!(fits.discount_response_bps > 0);

    let overflows = replay(states(200), DEFAULT_UNIT_SCALE).expect("200-token replay");
    assert_eq!(1, overflows.ineligible_observation_count);
    assert_eq!(1, overflows.eligible_observations.len());
    assert_eq!(0, overflows.discount_response_bps);
}

/// Behaviour 3. The slippage gate drops the observations furthest under the
/// boundary, so a pool further under NAV replays to a lower discount response
/// than a pool just under the boundary, or to none.
#[test]
fn slippage_gate_drops_the_deepest_discount_observations() {
    let tenth = WINDOW / 10;
    let rest = WINDOW - tenth;

    // All window at 0.965 (350 bps under NAV, 52 bps from the boundary).
    let shallow = vec![state(1, START, WINDOW, 100, 96_500_000, 96_500_000)];
    assert_eq!(
        2_500,
        replay(shallow.clone(), SMALL_SCALE)
            .expect("shallow")
            .discount_response_bps
    );
    assert_eq!(2_500, ungated_response(&shallow));

    // 10% of the window at 0.965, 90% at 0.95 (211 bps from the boundary).
    let deeper = vec![
        state(1, START, tenth, 100, 96_500_000, 96_500_000),
        state(2, START + tenth, rest, 100, 95_000_000, 95_000_000),
    ];
    let report = replay(deeper.clone(), SMALL_SCALE).expect("deeper");
    assert_eq!(1, report.ineligible_observation_count);
    assert_eq!(1_825, report.discount_response_bps);
    assert_eq!(2_500, ungated_response(&deeper));

    // 10% of the window at par, 90% at 0.90 (778 bps from the boundary).
    let deepest = vec![
        state(1, START, tenth, 100, NAV_USD_E8, NAV_USD_E8),
        state(2, START + tenth, rest, 100, 90_000_000, 90_000_000),
    ];
    let report = replay(deepest.clone(), SMALL_SCALE).expect("deepest");
    assert_eq!(1, report.ineligible_observation_count);
    assert_eq!(0, report.discount_response_bps);
    assert_eq!(2_500, ungated_response(&deepest));
}
```
