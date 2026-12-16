# wA666 under Post Fiat's market policy, 14-day windows to the Dec 14, 2026 close

**What-if.** The parameters are docs/examples/navcoin-market-ops-initial-parameters.json at postfiatl1v2 2449b304, an example file in mode `observe_only`. They are not claimed to govern the wA666 pool, A666 or any reserve deployment. Nothing upstream changed.

`EVIDENCE.md` is the self-contained file: result rows, raw reads with curl replays, all seven test comparisons, the observations and every source file. `RAW_PROOF.md` is EVIDENCE.md up to "Our mapping", plus a Pinned section.

**Result.** We ran Post Fiat's market-policy code (crates/execution/src/market_policy.rs, ported to standard-library Python) over all 10 windows of the wA666/USDC Uniswap v4 trace, under two fixed NAV cases. Under the evidence replay's 100 bps slippage gate the policy sets no automatic cap: windows 2 to 10 keep no eligible observation and window 1 caps at $0. On the node's envelope recompute path, which has no gate, the discount response sits at its 2,500 bps cap in every window and the depth limit binds. Rust takes depth as an operator input. With the exact v4 cost to lift the pool to the discount boundary as that input, the deployment at the Dec 14 close is $756.51 against the latest published NAV (epoch 9) and $368.56 against the lowest (epoch 2). Rust's own depth function rejects a move that size under the 100 bps limit.

For Post Fiat reviewers: a window spent wholly under the boundary saturates the response on time alone, so the volume and severity weights do nothing; the 100 bps gate keeps a pool this far under NAV ineligible indefinitely; the node recompute path has no such gate.

Who uses it: a network treasury or route operator sizing an alignment-reserve deployment for wA666, and Post Fiat reviewers checking how market_policy.rs behaves on a live pool before any parameters leave observe_only.

## Our mapping (not in the Rust)

- Observations: one per block-end pool state; dt runs to the next state or the window end; volume is the USDC swapped in that block. The state carried into a window counts with volume 0. Windows 4, 5, 6, 7 and 10 had no swaps: one carried-in observation each.
- Limits: available = the funded $25,000; `venue_policy_cap` = the example's per-epoch $2,500 (not a Rust field); depth = the v4 cost to the discount boundary with the pool's 625-pip fee; cooldown = funded (the example gives 3,600 s and no USD figure).
- NAV cases are fixed for every window. Epoch 9 was final by Nov 10, so for windows 1 to 7 it is a case, not the NAV then in force.
- Reading B uses `fee_bps` 6: 625 pips is 6.25 bps, and the slippage test runs before any fee math.
- The seven Rust tests never call `quote_cost_to_reach_price_usd_e8`, which reading B uses. EVIDENCE.md section R2 checks it against v4 on 20 window-end states, within one USDC atom.
- Not applied: the example's `replay_bundle_required_before_caps` and NAV-guard hook requirements, and the replay's data-window, checkpoint, replayable and hash gates.

## Files

| File | What it is |
|---|---|
| `market_policy.py` | Port of the pure functions of market_policy.rs at 2449b304, one Rust line range per function |
| `test_market_policy.py` | The seven Rust tests that need no EVM evidence bundle, every assertion with its Rust line |
| `compare_tests.py` | Prints both sides of all 59 asserted values |
| `wa666_policy_windows.py` | Builds the observations and both readings for each window; `fetch` re-reads the window ends |
| `reads_windows.jsonl` | Block headers and StateView `getSlot0`/`getLiquidity` at each window-end block (40 reads) |
| `windows.csv`, `observations.csv` | The 20 result rows and 91 observations |
| `run_output_2026-12-14.txt`, `test_output.txt` | Saved output of the run and the tests |
| `EVIDENCE.md`, `RAW_PROOF.md` | The evidence file and its core with the pinned commit |
| `clean_clone_rerun.txt` | A fresh clone of the results commit from GitHub, rerun on Linux |
| `SHA256SUMS` | Hashes of the code, the reads, the two CSVs and the run output (not test_output.txt, whose timing line varies) |

## Rerun

```
git clone https://github.com/kwandoletcher/crypto-rates-notes.git
cd crypto-rates-notes/2026-12-16-wa666-market-policy-windows
python3 wa666_policy_windows.py run      # fetches the pinned inputs, checks their sha256, rewrites the two CSVs
python3 -m unittest discover -v -s . -p test_market_policy.py
python3 compare_tests.py
sha256sum -c SHA256SUMS
git status --short --untracked-files=no   # empty: the rerun reproduced every committed byte
```

Standard-library Python 3, no keys.
