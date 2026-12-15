# Raw proof: basis_policy stake double count, postfiatorg/postfiatl1v2#757

- **PR:** https://github.com/postfiatorg/postfiatl1v2/pull/757. Patch: https://github.com/postfiatorg/postfiatl1v2/pull/757.patch, archived as `pr757.patch`, sha256 af026fdfd40354e2b67047973f8575aaa21bb7e4ef3dc9175bedbab5998a9242. Commit `8c9bc2715afef59bde0275a6829edc62eede07cd`; parent upstream `63184dc`.
- **Evidence:** commit c826c1f5cdcb7ff28abee7b11f14f4893d31ccf9 in kwandoletcher/crypto-rates-notes, folder `2026-12-15-basis-policy-fix/`. The commit holding this file adds only RAW_PROOF.md and clean_clone_rerun.txt to c826c1f.

## The code change in `evaluate()` (from the patch)

```
-    staked_lamports = sum(
-        Decimal(obs["balance_lamports"]) + Decimal(obs["stake"]["delegated_lamports"])
-        for obs in solana_observations
-    )
+    staked_lamports = sum(_account_lamports(obs) for obs in solana_observations)
```
The new `_account_lamports(obs)` returns `balance`, and raises `ValueError` when `delegated > balance`. `solana.observe()` fills both fields from one address: `fetch_balance_lamports(address)` and `stake_summary(fetch_account_parsed(address))`.

## Mainnet reads (`solana_reads.json`, keys sorted; pulled 02:46:21-02:46:23 UTC Dec 15)

- `getBalance`, finalized: `{"id":1,"jsonrpc":"2.0","result":{"context":{"apiVersion":"4.5.0-rc.1","slot":481646624},"value":5893341625}}`
- `getAccountInfo` jsonParsed, finalized: context slot 481646629; `lamports` 5893341625; `owner` `Stake11111111111111111111111111111111111111`; `stake.delegation` `{"activationEpoch":"1110","deactivationEpoch":"18446744073709551615","stake":"5892461134","voter":"9QFvZhLvpbcFJTPkKq5wTWR2DGTXqrsP8z9igPgjSsZ1"}`.

Decode: balance 5893341625 / 1e9 = 5.893341625 SOL. The delegation, 5.892461134 SOL, is at or below the balance, as solana-stake-reader requires. Old code: 5.893341625 + 5.892461134 = **11.785802759 SOL**. Fixed: **5.893341625 SOL**.

Replay (keyless; the values change at epoch boundaries as rewards accrue):

```
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getBalance","params":["2oZ8LtZeDqRfr4f1L9BTxPP25bEXzZSVnmsZ68szqa51",{"commitment":"finalized"}]}'
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"getAccountInfo","params":["2oZ8LtZeDqRfr4f1L9BTxPP25bEXzZSVnmsZ68szqa51",{"encoding":"jsonParsed","commitment":"finalized"}]}'
```

## Before and after (`replay_output_archived.txt`, `python replay_basis_fix.py`)

The book is short 5.893341625 SOL (1:1), with mark 150, equity 5000.0, margin 1500.0 and a 500 bp band. **The mark and the Hyperliquid leg are illustrative inputs.**

| | upstream 63184dc | PR commit 8c9bc27 |
| --- | --- | --- |
| staked_qty | 11.785802759 | 5.893341625 |
| staked_value | 1767.870413850 | 884.001243750 |
| nav | 6767.870413850 | 5884.001243750 |
| hedge_gap_bp | 4999.6265 (fails) | 0.0000 (passes) |

Rejection, verbatim from the run: `balance 0 with delegation 5892461134: refused, ValueError: solana observation '2oZ8LtZeDqRfr4f1L9BTxPP25bEXzZSVnmsZ68szqa51': delegated_lamports 5892461134 exceeds balance_lamports 0`. The old code valued the same observation at `staked_qty 5.892461134 SOL`. The script's checks: `5 PASS, 0 FAIL`. A live rerun (`replay_output_live.txt`, slots 481649636-481649637) gave the same figures.

## Tests (`test_transcript.txt`, Python 3.13.14, stdlib unittest, on 8c9bc27)

```
test_delegation_above_balance_is_refused (tests.test_basis_policy.StakeAccountCountedOnceTest.test_delegation_above_balance_is_refused) ... ok
test_double_size_short_fails_the_band (tests.test_basis_policy.StakeAccountCountedOnceTest.test_double_size_short_fails_the_band) ... ok
test_mainnet_stake_account (tests.test_basis_policy.StakeAccountCountedOnceTest.test_mainnet_stake_account) ... ok
test_one_to_one_hedge_passes (tests.test_basis_policy.StakeAccountCountedOnceTest.test_one_to_one_hedge_passes) ... ok
test_plain_wallet_is_unchanged (tests.test_basis_policy.StakeAccountCountedOnceTest.test_plain_wallet_is_unchanged) ... ok
Ran 5 tests in 0.000s
OK
```
`test_navcoin.test_basis_policy_nav_and_invariants`: `pass`. The same new tests against the upstream `basis_policy.py` print `FFFF.` and `FAILED (failures=4)`; the plain-wallet test passes, as it should. The full pytest suite with the hash-locked requirements was not run.
