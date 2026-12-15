# Maple syrupUSDC and syrupUSDT over Treasury bills: 90 days of yield, losses, exits and 30-day liquidity (Dec 14, 2026 close block)

Rules for this study were committed before the 90 daily blocks were pulled: [RULES.md](RULES.md), commit 53ef74d. Every figure below is printed by `maple_credit.py` from the archived raw reads in this folder.

The script prints 104 PASS and 2 FAIL. The two failures are the pre-registered $1 reconciliation, over by $6.31 and $7.00; the cause is explained under "Notes on the rules".

## Decision

**For a network treasury deciding whether on-chain credit belongs in reserve, and at what haircut:**

- **Yield.** Over the 90 days to the December 14, 2026 4:00 PM ET close block, syrupUSDC paid 5.067% and syrupUSDT 4.914% (simple, share price only). That is +99.7 bp and +84.4 bp over the 13-week bill bought at the start (4.07%). Aave v3's realized supply rate over the same 90 days was 3.922% for USDC and 3.643% for USDT.
- **Losses.** None observed: no day-over-day share-price decline, `unrealizedLosses` at 0 on both pool managers and every strategy at all 91 daily blocks, and the exit price equal to the share price throughout.
- **First-loss cover.** $0 on both pools (`PoolDelegateCover` balances). No delegate cover stands ahead of depositors.
- **The pools shrank sharply, and exits still cleared.** syrupUSDC's total assets fell from a peak of $1,061.29M on October 15 to $602.59M at the close (−43.22%), and shares outstanding fell 43.69%. syrupUSDT fell from $336.75M on September 16 to $210.52M (−37.49%). In the same window, 2,326 syrupUSDC and 1,021 syrupUSDT withdrawals were processed. The median wait was 3.4 minutes for both; the longest were 51.68 and 86.50 hours, both between October 30 and November 2.
- **The cash came from loans, not from the liquid tiers.** syrupUSDC's open-term loans fell from a peak of $1,038.63M to $467.69M; syrupUSDT's from $336.11M to $109.33M.
- **30-day haircut (a liquidity haircut, not a price haircut).** The rules fix two headline figures:

| Pool | Queue at the close, full ladder (cash + Aave + cash-equivalent strategies) | 25% of assets exit first, cash + Aave only |
| --- | --- | --- |
| syrupUSDC | 0% uncovered for $1M, $10M, $50M and $100M | **100% uncovered at every size** |
| syrupUSDT | 0% uncovered at every size | 0%, 0%, 32.9% and 66.4% uncovered for $1M, $10M, $50M and $100M |

The 25% case is smaller than what the pools went through in this window. Cash and Aave alone would not have covered it; loan repayments did.

**Judgment.** syrupUSDC pays about 1 point over bills for a book that is 77.61% open-term loans (collateral not read here), with no delegate cover. Its cash and Aave strategy are 6.28% of assets. In this window the pool met a 43% drawdown out of loan repayments, with no wait longer than 51.68 hours and no loss. That is one episode, not a guarantee: a treasury counting syrupUSDC as 30-day cash relies on loans running off that fast again. syrupUSDT holds 40.94% in cash and Aave and paid +84.4 bp against syrupUSDC's +99.7 bp. It is the better reserve sleeve of the two: at $10M it stays fully covered even if 25% of its assets exit first.

**Who uses this:** a network treasury, or a NAVCoin reserve manager, sizing an allocation to on-chain private credit and choosing the haircut to book against it.

## Snapshot

- Close: 4:00 PM ET, Monday, December 14, 2026 = 21:00:00 UTC. Close block 26631068 (20:59:59 UTC; block 26631069 is at 21:00:11 UTC).
- Daily blocks: the last block at or before 4:00 PM ET on each of the 90 prior days. That is 20:00 UTC before November 1, 2026 and 21:00 UTC from then on. The 90-day-back block is 25985110 (September 15, 19:59:59 UTC).
- syrupUSDC at the close: share price $1.198055679162, total assets $602,585,282.22, pool cash $23,953.22. syrupUSDT: $1.157200833053, $210,519,772.27, cash $1,186,873.03.

## Not observable, flagged and not filled in

- **Intraday queues.** One block a day can miss a queue that builds and clears within the day. The event-level exit times cover that gap for processed requests.
- **Issuer redemption terms for USTB, PYUSD and USDtb.** Counting these strategies as cash within 30 days is an assumption (tier T2). No on-chain redemption was tested.
- **Loan collateral and notice periods.** Not read. Loan balances fell by hundreds of millions of dollars within weeks; this study does not show whether loans were called, matured or were repaid early, or on what terms.
- **Rewards.** SYRUP token rewards and Drips points are excluded. The yields are share price only.

## Inputs

| Input | Source | At |
| --- | --- | --- |
| syrupUSDC pool, manager, withdrawal queue, delegate cover | [0x80ac…Cc0b](https://etherscan.io/address/0x80ac24aA929eaF5013f6436cdA2a7ba190f5Cc0b), [0x7aD5…158F](https://etherscan.io/address/0x7aD5fFa5fdF509E30186F4609c2f6269f4B6158F), [0x1bc4…cfE3](https://etherscan.io/address/0x1bc47a0Dd0FdaB96E9eF982fdf1F34DC6207cfE3), [0x9e62…AfF5](https://etherscan.io/address/0x9e62FE15d0E99cE2b30CE0D256e9Ab7b6893AfF5) | 91 daily blocks |
| syrupUSDT pool, manager, withdrawal queue, delegate cover | [0x356B…BA7D](https://etherscan.io/address/0x356B8d89c1e1239Cbbb9dE4815c39A1474d5BA7D), [0x0cdA…E21a](https://etherscan.io/address/0x0cdA32E08B48bFDDbc7eE96B44b09cf286F9E21a), [0x86eB…eB8C](https://etherscan.io/address/0x86eBDf902d800F2a82038290B6DBb2A5eE29eB8C), [0x610d…15A1](https://etherscan.io/address/0x610d99d86d48b385b2ed17a0063e53B5c98E15A1) | 91 daily blocks |
| Strategy labels | Maple's address registry, `MapleAddressRegistryETH.md` at [dcfa876](https://github.com/maple-labs/address-registry/blob/dcfa876d95a2f2dd0158f0597f2882e324b5e876/MapleAddressRegistryETH.md), archived here | Nov 9, 2026 commit |
| Aave v3 normalized income and available liquidity | [Aave v3 Pool 0x8787…A4E2](https://etherscan.io/address/0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2), aToken balances | 91 daily blocks |
| Withdrawal events | `RequestCreated` and `RequestProcessed` logs of both queues, signatures from [IMapleWithdrawalManager.sol at 998fde9](https://github.com/maple-labs/withdrawal-manager-queue/blob/998fde9fda2ae51c0ecda6e6d7faa91b33841552/contracts/interfaces/IMapleWithdrawalManager.sol) | 30 days before the window to the close block |
| Bills | [Treasury Daily Treasury Bill Rates, 2026 CSV](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv), coupon-equivalent | rows of Sep 14, Nov 13 and Dec 4 |
| Nodes | gateway.tenderly.co/public/mainnet; second node eth-pokt.nodies.app for the close and 90-day-back share prices | pulled Dec 15, from 01:18:08 UTC |

## Method

Fixed in [RULES.md](RULES.md) before the pull. In short:
- **Share price** p = `convertToAssets(1e12)` / 1e12, dollars per share. **Realized simple yield** over n days = (p_close / p_n − 1) × 365 / n.
- **Bill at matched tenor:** the coupon-equivalent yield in the latest Treasury row dated before the window's start. 4-week for 7 and 30 days (7 days is a tenor mismatch), 13-week for 90 days.
- **Aave realized supply** = the change in normalized income, on the same simple basis.
- **Loss flags:** any daily price decline, any `unrealizedLosses` above 0 on a manager or strategy, or an exit price below the share price.
- **Exit time:** for each request processed after the 90-day-back block, the time from its `RequestCreated` event to its `RequestProcessed` event. The 90th percentile was added after the rules.
- **Liquidity tiers** from the registry labels: T0 pool cash; T1 the Aave V3 strategy, capped at Aave's available liquidity; T2 USTB, PYUSD and USDtb strategies; T3 DEX LP, Basis and DeFi; T4 open-term loans. L = T0 + T1 + T2.
- **Uncovered share** for a holder of size E behind Q = 1 − min(1, max(0, (L − Q) / E)). Q is the queue at the close, the deepest queue in the 91 days, or 10% or 25% of assets exiting first.

## Results

**Yields and spreads** (`maple_yields_2026-12-14.csv`)

| Pool | Window | Pool yield | Bill (row) | Spread | Aave USDC | Aave USDT |
| --- | --- | --- | --- | --- | --- | --- |
| syrupUSDC | 7 days (tenor mismatch) | 4.868% | 4.17% (Dec 4, 4-week) | +69.8 bp | 3.259% | 2.830% |
| syrupUSDC | 30 days | 5.055% | 4.02% (Nov 13, 4-week) | +103.5 bp | 3.357% | 2.933% |
| syrupUSDC | 90 days | 5.067% | 4.07% (Sep 14, 13-week) | +99.7 bp | 3.922% | 3.643% |
| syrupUSDT | 7 days (tenor mismatch) | 4.403% | 4.17% | +23.3 bp | 3.259% | 2.830% |
| syrupUSDT | 30 days | 4.652% | 4.02% | +63.2 bp | 3.357% | 2.933% |
| syrupUSDT | 90 days | 4.914% | 4.07% | +84.4 bp | 3.922% | 3.643% |

**Size of the pools** (`maple_daily_2026-12-14.csv`)

| | syrupUSDC | syrupUSDT |
| --- | --- | --- |
| Total assets: 90 days back / peak / 30 days back / close | $952.53M / $1,061.29M (Oct 15) / $887.30M / $602.59M | $336.26M / $336.75M (Sep 16) / $255.11M / $210.52M |
| Change from peak / over 30 days / over 90 days | −43.22% / −32.09% / −36.74% | −37.49% / −17.48% / −37.39% |
| Shares outstanding: peak, close | 893,193,039.87 (Oct 15), 502,969,346.67 (−43.69%) | 294,496,279.52 (Sep 16), 181,921,552.64 (−38.23%) |
| Open-term loans: 90 days back / peak / close | $942.78M / $1,038.63M / $467.69M | $336.07M / $336.11M / $109.33M |

**Losses, cash, cover, queues**

| | syrupUSDC | syrupUSDT |
| --- | --- | --- |
| Down days / loss-flag blocks in 91 | 0 / 0 | 0 / 0 |
| Delegate first-loss cover at the close | $0.00 | $0.00 |
| Pool cash share: close, median, minimum | 0.0040%, 1.1918%, 0.0000% (Dec 7) | 0.5638%, 1.9657%, 0.0000% (Dec 2) |
| Queue at the close | $0.00 | $0.00 |
| Deepest daily-block queue | $18,578,410.98 on Nov 1 (1.996% of assets) | $34,484,336.96 on Sep 16 (10.240%) |
| Requests created / processed, 90 days (queue ids) | 2,392 / 2,392 | 1,061 / 1,064 |
| Busiest day: created / processed | 98 / 100 | 46 / 71 |
| Exit wait: median, 90th percentile, maximum | 3.4 min, 4.71 h, 51.68 h (2,326 requests) | 3.4 min, 11.74 h, 86.50 h (1,021 requests) |
| Longest wait | request 19402, created Oct 31 07:15 UTC, processed Nov 2 10:55 UTC | request 7260, created Oct 30 00:40 UTC, processed Nov 2 15:10 UTC |

**Liquidity tiers at the close**

| Tier | syrupUSDC | syrupUSDT |
| --- | --- | --- |
| T0 pool cash | $23,953 (0.00%) | $1,186,873 (0.56%) |
| T1 Aave V3 strategy | $37,831,522 (6.28%) | $85,003,105 (40.38%) |
| T2 USTB / PYUSD / USDtb | $95,037,705 (15.77%) | $15,000,003 (7.13%) |
| T3 DEX LP / Basis / DeFi | $2,000,002 (0.33%) | $3 (0.00%) |
| T4 open-term loans | $467,692,106 (77.61%) | $109,329,796 (51.93%) |
| Ladder T0+T1 / T0+T1+T2 | $37,855,476 (6.28%) / $132,893,181 (22.05%) | $86,189,978 (40.94%) / $101,189,981 (48.07%) |

Aave's available liquidity ($567,061,487 USDC; $618,068,951 USDT) did not cap either Aave strategy.

**Uncovered share, other cases** (full grid in `maple_uncovered_2026-12-14.csv`). With the full ladder, nothing is uncovered behind the deepest observed queue except syrupUSDT at $100M (33.3%). If 10% of assets exit first, $100M is 27.4% uncovered in syrupUSDC and 19.9% in syrupUSDT. If 25% exit first, syrupUSDC is 100% uncovered at every size even with the full ladder; syrupUSDT is 2.9% uncovered at $50M and 51.4% at $100M.

## Measured, then judgment

- *Measured:* yields, spreads, zero losses, zero cover, the asset and loan decline, exit times, tiers. *Assumed:* T2 is redeemable within 30 days and loans are not called. *Derived from both:* the uncovered shares.
- *Judgment:* the uncovered shares assume loans are not called, and in this window loan balances fell fast, whatever the cause. The haircut a treasury books on syrupUSDC therefore depends on whether it trusts that loan run-off to repeat. This study shows it once, over 90 days, with no loss; it does not cover a credit cycle or a run while borrowers are stressed.

## What would change the call

- A daily share-price decline, `unrealizedLosses` above 0, or an exit price below the share price.
- The Aave strategy shrinking, or loans rising as a share of assets.
- Exit waits beyond the 86.50-hour maximum, or a queue deeper than 10% of assets.
- A delegate cover deposit.

## Notes on the rules

- **Pre-registered reconciliation check: FAIL, explained.** The rules required cash plus each strategy's `assetsUnderManagement()` to equal `totalAssets()` within $1. It is over by $6.313737 (USDC) and $7.004335 (USDT). Maple's pool manager counts `assetsOf(poolManager)` for strategy managers ([MaplePoolManager.sol L544-547 at d7e04b4](https://github.com/maple-labs/pool-v2/blob/d7e04b43c7cfccd6e76a4ceec708bd84ad62b19e/contracts/MaplePoolManager.sol#L544-L547)). A diagnostic read added after the failure reconciles exactly on that rule ($0.000000). The tiers keep the pre-registered reads; the difference is under $8 against tiers of $15M or more.
- Requests created and processed by queue id (2,392) exceed processed events measured (2,326). That is consistent with a request id also advancing when a request is removed.
- Direct close-block reads of `totalAssets()`, pool cash and the Aave and loan strategies' `assetsUnderManagement()` were added after the rules so each tier figure can be cited and replayed on its own; a check confirms they equal the multicall values.

## Reproduce

```
python maple_credit.py
```
Rebuilds every number from `reads_key.jsonl` (the direct reads) and `reads_bulk.jsonl.gz` (daily multicalls, block headers, withdrawal events, the Treasury CSV), with no network. It checks SHA256SUMS, prints PASS/FAIL checks (104 PASS, 2 FAIL: the reconciliation above) and writes `maple_daily_2026-12-14.csv`, `maple_yields_2026-12-14.csv`, `maple_uncovered_2026-12-14.csv` and `results_2026-12-14.json`. Two runs give byte-identical output. To re-read the chain, move the two read files aside and run `python maple_credit.py fetch`, then `split`. Python 3.9+, standard library only.
