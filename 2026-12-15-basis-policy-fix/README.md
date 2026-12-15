# Post Fiat basis NAVCoin policy counted a Solana stake account twice: fix, tests and before/after replay

**Pull request:** [postfiatorg/postfiatl1v2#757](https://github.com/postfiatorg/postfiatl1v2/pull/757), from `kwandoletcher/postfiatl1v2` branch `fix/basis-policy-stake-double-count`, commit `8c9bc2715afef59bde0275a6829edc62eede07cd`. The archived patch is `pr757.patch`.

## What was wrong

Post Fiat's Python reference policy for basis NAVCoins (`python/postfiat_rpc/basis_policy.py`) values the staked leg of a long-staked / short-perp book. `solana.observe()` reads one address twice: `getBalance` gives `balance_lamports`, and `getAccountInfo` gives the parsed stake. `evaluate()` then added the two. A stake account's delegated stake is part of its balance, so the staked SOL was counted about twice. That roughly doubled the staked value in NAV and inverted the hedge check: a 1:1 hedged book failed the hedge band, and a book short twice its stake passed.

The repository's own on-chain stake reader (`tools/nav-reserve-proof/contracts/solana-stake-reader`) already refuses delegation above the balance. The Python test that should have caught the error used a balance of 0 with 100 SOL delegated, an observation that reader would refuse.

## The fix

Value each account once, at its balance, and refuse an observation whose delegation exceeds its balance (`ValueError`), as the stake reader does. The impossible fixture is corrected, with its assertions unchanged, and five regression tests are added, one built from a real mainnet stake account. The policy hash and descriptor are unchanged. The module has no caller in the repository outside tests and docs.

**Who uses it:** a NAVCoin issuer or reserve observer marking a staked SOL / short-perp sleeve, to get the staked leg, NAV and hedge verdict right.

## Before and after, on a mainnet stake account

Account `2oZ8LtZeDqRfr4f1L9BTxPP25bEXzZSVnmsZ68szqa51`, finalized reads from `api.mainnet-beta.solana.com`:
- `getBalance`, slot 481646624: 5,893,341,625 lamports.
- `getAccountInfo` jsonParsed, slot 481646629: `delegation.stake` 5,892,461,134; owner the Stake program.

The book is this one account, short 5.893341625 SOL on Hyperliquid (1:1), with a mark of 150, equity 5,000 and margin used 1,500. **The mark and the Hyperliquid leg are illustrative inputs.**

| | Before (upstream `63184dc`) | After (fork `8c9bc27`) |
| --- | --- | --- |
| Staked SOL | 11.785802759 | 5.893341625 |
| Staked value | 1,767.870413850 | 884.001243750 |
| NAV | 6,767.870413850 | 5,884.001243750 |
| Hedge gap | 4,999.6265 bp, outside the 500 bp band | 0 bp, inside |
| Strategy verdict | fail | pass |
| Balance 0 with 5,892,461,134 lamports delegated | valued at 5.892461134 SOL | refused (`ValueError`) |

`replay_output_archived.txt` runs both versions on the archived reads. `replay_output_live.txt` reran the reads at slots 481649636 and 481649637 and got the same figures. The account's balance and delegation change at epoch boundaries as rewards accrue, so a later live run can differ from the archived one.

## Tests

`test_transcript.txt`, Python 3.13.14, standard-library `unittest` on the PR commit:
- the 5 new tests pass;
- `test_navcoin.test_basis_policy_nav_and_invariants` passes with the corrected fixture;
- against the upstream `basis_policy.py`, 4 of the 5 new tests fail (the plain-wallet test passes, as it should).

The repository's full `pytest python/tests` suite with its hash-locked requirements was not run. The fork's GitHub Actions are off.

## Reproduce

```
python replay_basis_fix.py            # both versions on the archived reads (fetches the two pinned basis_policy.py files)
python replay_basis_fix.py --live     # reads the account again first
```
Python 3.9+, standard library only. The script fetches both versions from Post Fiat's repository, checks each against the archived copy's sha256 (`basis_policy_before.py`, `basis_policy_after.py`; see `NOTICE.md` for their licence), and uses the archived copy if the fetch fails or differs. Each run prints 5 PASS/FAIL checks and exits non-zero on any FAIL. `SHA256SUMS` covers the archived inputs and the test transcript.
