# A666 NAVCoin hedge-book carry at epoch-8 sizes: Hyperliquid funding, NEAR staking and Aave, against the bill

**Result.** Held at its epoch-8 sizes, A666's hedge book earned these returns on its $28,396.94 NAV:

| Window | Days | Earned in the window | Per year | Bill benchmark per year | Excess over the bill per year |
|---|---:|---:|---:|---:|---:|
| Last 30 days to the epoch-8 checkpoint (Aug 2, 2026, 20:35 UTC) | 30.00 | $273.08 = 96.16 bp | 1,170.0 bp (11.70%) | 381.8 bp | 788.2 bp |
| Since the book opened (Jun 12, 01:31 UTC, first nonzero NEAR stake) | 51.79 | $525.17 = 184.94 bp | 1,303.3 bp | 379.3 bp | 924.0 bp |

Funding paid to the five short perps is most of it: 1,030.5 bp a year over the 30 days.
- XMR: 497 bp. Its short earned 16.3% a year on its notional.
- NEAR: 346 bp from funding plus 140 bp from staking.
- HYPE: 147.5 bp, from a short with no HYPE held anywhere in the reserve (unhedged).
- ETH and SOL: about 20 bp each.

Without HYPE, the reserve earned 1,022.5 bp a year over the 30 days.

**From Jun 13 the funding is realized, not only modelled.** Hyperliquid's public `userFunding` ledger for the reserve owner shows the book being built on Jun 11-12. From Jun 13 00:00 UTC, every daily entry carries the epoch-8 size on all five perps. The replay matches the ledger over the same full days:
- the 30 days' 29 full days: +0.09% ($235.07 against $234.86);
- the 50 full days since Jun 13: +0.10% ($461.97 against $461.53).

Each perp is within 0.18%. The hours before Jun 13 in the since-open window are pro forma at epoch-8 sizes.

**Who uses this:**
- an A666 holder deciding how much of NAV growth comes from Hyperliquid funding rather than staking or lending;
- Post Fiat reviewers weighing the cost of the venue exposure that the epoch-8 counterparty split put at 62.80% of gross.

**Short windows.** The book is 52 days old, so the per-year figures annualize 30 and 52 days. The bp earned in each window is shown beside them.

## Inputs and assumptions

| Input | Observed or assumed | Source (archived raw in this folder) |
|---|---|---|
| Perp sizes: ETH −0.3, SOL −14.5, NEAR −4,852.5, HYPE −71.28, XMR −23.773 | Observed at epoch 8. Constant from Jun 13 00:00 UTC per the ledger. Jun 11-12 entries show the build-up (HYPE −10.0 to −67.76, XMR −22.113), so since-open hours before Jun 13 are pro forma | Reader log in HyperEVM block 42138107 (`eth_getBlockReceipts`); `userFunding` from Jun 10 |
| Hourly funding rates, 1,243 hours a perp | Observed | Hyperliquid `fundingHistory` |
| Price for each funding hour | Assumed: the 1h candle open as a proxy for Hyperliquid's oracle price. The ledger check bounds the effect at 0.17% | Hyperliquid `candleSnapshot` |
| NEAR stake: 3 NEAR first at block 202324666 (Jun 12 01:31:45 UTC; 0 at 202324665); main deposit to 4,852.4553 NEAR at block 202327469 (Jun 12 02:00:48; 3 NEAR at 202327468); 4,885.6326 NEAR at the epoch-8 snapshot 209654573 | Observed | NEAR archival `get_account` on astro-stakers.poolv1.near |
| NEAR reward rate | 30 days: growth realized inside the window, 4.781% a year. Since open: the rate realized after the main deposit, 4.820% a year, applied over the whole window | Same reads; the two rates agree within the check's tolerance, so there was no material deposit |
| NEAR price | Assumed fixed at the epoch-8 Chainlink NEAR/USD, $1.70400910, the reserve's own valuation price | Arbitrum block 490442989 |
| Aave position | Assumed fixed at epoch 8: WETH collateral $564.66, USDC debt $200.95 | `getUserAccountData` at block 490442989 |
| Aave WETH supply and USDC borrow rates | Observed at each window start and each daily close; each rate holds until the next | `getReserveData` on the Arbitrum data provider, at the blocks in the Dec 11 note's closes CSV. Borrow APYs match that note at all 34 closes |
| Idle legs | Assumed zero yield: Hyperliquid USDC margin ($9,303.62), XMR1 spot, 14.499 SOL in stake accounts deactivated at epoch 985, wallet ETH, native XMR | Counterparty split (2026-12-14) |
| Bill | Observed: Treasury 13-week coupon equivalent, a row dated D used from D 21:00 UTC. Time-weighted 3.8177% (30 days, the 07/02 to 07/31 rows) and 3.7926% (since open) | Treasury daily bill rates CSV, archived; rows listed in the report |
| NAV | Observed: epoch-8 `verified_net_assets` 2,839,694,289,118 USD e8 = gross 2,859,789,254,961 − liabilities 20,094,965,843 | Post Fiat's `expected-results.json` at postfiatl1v2 db159c4, fetched and archived; a check asserts it |

Interest accrues linearly at the APR (the difference from compounding over 52 days is under 0.1% of the line). A positive funding rate means longs pay shorts, so a short receives size × price × rate each hour.

## Results

### Last 30 days (2026-07-03 20:35 to 2026-08-02 20:35 UTC)

| Asset | Position | Funding | Other carry | Net | bp of NAV in window | bp of NAV per year |
|---|---|---:|---:|---:|---:|---:|
| ETH | short 0.3 perp; Aave WETH collateral $564.66 | $4.24 | $0.43 | $4.68 | 1.65 | 20.0 |
| SOL | short 14.5 perp; deactivated stake | $4.93 | $0.00 | $4.93 | 1.74 | 21.1 |
| NEAR | short 4,852.5 perp; 4,885.6 NEAR staked | $80.86 | $32.72 | $113.58 | 40.00 | 486.6 |
| XMR | short 23.773 perp; XMR1 and native XMR | $116.06 | $0.00 | $116.06 | 40.87 | 497.3 |
| USDC | Aave debt $200.95; Hyperliquid margin idle | $0.00 | −$0.59 | −$0.59 | −0.21 | −2.5 |
| HYPE | short 71.28 perp; no HYPE held | $34.42 | $0.00 | $34.42 | 12.12 | 147.5 |
| **Reserve excluding HYPE** | | | | **$238.66** | **84.04** | **1,022.5** |
| **Reserve total** | | | | **$273.08** | **96.16** | **1,170.0** |
| 3-month bill on NAV | | | | $89.10 | 31.38 | 381.8 |
| **Total minus the bill** | | | | **$183.97** | **64.79** | **788.2** |

### Since the book opened (2026-06-12 01:31 to 2026-08-02 20:35 UTC, 51.79 days)

| Line | Net | bp of NAV in window | bp of NAV per year |
|---|---:|---:|---:|
| XMR | $245.85 | 86.58 | 610.1 |
| NEAR | $201.32 | 70.89 | 499.6 |
| HYPE | $66.15 | 23.29 | 164.2 |
| ETH | $6.31 | 2.22 | 15.7 |
| SOL | $6.53 | 2.30 | 16.2 |
| USDC | −$0.99 | −0.35 | −2.5 |
| **Reserve total** | **$525.17** | **184.94** | **1,303.3** |
| Minus the bill ($152.83) | $372.35 | 131.12 | 924.0 |

The funding and other-carry split for both windows is in `report_hedge_carry.md`.

### Funding against the account's own ledger

Each ledger entry is stamped at the start of a UTC day and pays that day's hourly fundings. The replay uses the same hours.

| Perp | 30 days: 29 full days, Jul 4 to Aug 1 (ledger / replay) | Since open: 50 full days, Jun 13 to Aug 1 (ledger / replay) |
|---|---:|---:|
| ETH | $4.16 / $4.16 | $5.47 / $5.47 |
| SOL | $4.84 / $4.84 | $6.57 / $6.57 |
| NEAR | $78.33 / $78.34 | $141.13 / $141.15 |
| HYPE | $33.49 / $33.49 | $64.47 / $64.49 |
| XMR | $114.04 / $114.25 | $243.89 / $244.30 |
| **All five** | **$234.86 / $235.07 (+0.09%)** | **$461.53 / $461.97 (+0.10%)** |

The seven build-up entries of Jun 11-12, verbatim, are listed in `report_hedge_carry.md`.

## What would change the call

- **Funding turning negative.** The first XMR funding hour after the book opened (Jun 12, 02:00 UTC) was −0.052%. At the epoch-8 size that would have charged the short $5.13, more than a day of its 30-day average carry of $3.87.
- **Hyperliquid itself.** A venue failure would stop the funding and leave the reserve's other legs unhedged.
- **The HYPE short.** It is about 13% of gross with no offsetting HYPE leg, so a HYPE rally costs NAV directly.

## Checks and tests

`run_output.txt` gives 31 PASS, 0 FAIL; the full list follows below. `test_output.txt` gives 13 tests, OK: hand vectors for the funding sign, step rates and accrual, plus a full replay that asserts the sizes, the ledger match, constant sizes from Jun 13, the NAV and the bill.

## Reproduce

```
python a666_hedge_carry.py                        # replay: archived reads only, no network
python -m unittest test_a666_hedge_carry -v       # 13 reference checks, including a full replay
python a666_hedge_carry.py --fetch                # re-read every public source, keyless; rewrites the archives
python bisect_near_stake.py                       # re-derive the two NEAR deposit brackets (slow: the archival node throttles)
```

Python 3.9+, standard library only, no API keys. The `--fetch` nodes:
- arbitrum-one.public.blastapi.io
- rpc.hyperliquid.xyz/evm
- api.hyperliquid.xyz/info
- archival-rpc.mainnet.fastnear.com, or archival-rpc.mainnet.near.org
- home.treasury.gov
- the Dec 11 note's closes CSV, pinned at commit ecfcc35

## Files

| File | Contents |
|---|---|
| `a666_hedge_carry.py`, `test_a666_hedge_carry.py` | the script and its tests |
| `report_hedge_carry.md`, `run_output.txt`, `test_output.txt` | the outputs |
| `reads_hedge_carry.json` | chain reads, one per line |
| `reads_hourly_and_csv.json` | Hyperliquid series, the CSVs and `expected-results.json` |
| `bisect_near_stake.py`, `bisection_log.jsonl` | the deposit search, with raw responses |
| `RAW_PROOF.md`, `clean_clone_rerun.txt` | the raw proof and the clean-clone rerun |

This analysis was built with AI assistance (Claude) and checked by hand. It is a pro-forma replay, not investment advice.
