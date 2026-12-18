# Deribit BTC and ETH futures carry against Treasury bills, by tenor (close of December 11, 2026)

**Decision: hold bills.** A treasury that buys BTC or ETH on Deribit and shorts the matching dated future earns less than the Treasury bill of the same maturity at every one of the 12 tenors priced from fresh trades, after Deribit's taker fees. The best, BTC-24SEP27, nets 3.21% against a 4.668% bill: -145 bp. The front end is backwardated, so the December and January futures lose money outright. The two stale ETH trades and the maker-fee column don't change the call: 0 of 14 beat the bill either way. The hedge also loses to plain USDC lending: Aave v3 USDC's realized 30-day supply rate was 3.547%, 33 bp above the best net carry.

Stated constraints: listed futures with more than 7 days to expiry; one close, 4:00 PM ET on December 11, 2026 (21:00 UTC); simple actual/365 on every rate; Deribit's standard (non-VIP) fee tier; held to expiry.

**Who uses this:** a network treasury or reserve manager deciding where idle stablecoins sit: bills, USDC lending, or a hedged BTC/ETH cash-and-carry. The script reruns at any later close with `--date`, so the same desk can check whether the basis has moved enough to flip the call.

## Snapshot (measured, from `report_deribit_carry_2026-12-11.md`)

| Rank | Future | Age of last trade | Days | Basis | Annualized | Net of taker fees | Bill | Net - bill |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | BTC-24SEP27 | 1 min | 286.46 | +268.3 bp | 3.42% | 3.21% | 4.668% | -145 bp |
| 2 | ETH-24SEP27 | 1 min | 286.46 | +242.6 bp | 3.09% | 2.89% | 4.668% | -178 bp |
| 3 | BTC-25JUN27 | 0 min | 195.46 | +161.0 bp | 3.01% | 2.71% | 4.576% | -187 bp |
| 4 | BTC-26MAR27 | 5 min | 104.46 | +64.5 bp | 2.25% | 1.69% | 4.408% | -271 bp |
| 5 | ETH-26MAR27 | 1 min | 104.46 | +60.6 bp | 2.12% | 1.56% | 4.408% | -285 bp |
| 6 | BTC-26FEB27 | 36 min | 76.48 | +24.6 bp | 1.17% | 0.41% | 4.329% | -392 bp |
| 7 | ETH-29JAN27 | 1 min | 48.46 | +11.0 bp | 0.83% | -0.38% | 4.228% | -460 bp |
| 8 | BTC-29JAN27 | 2 min | 48.46 | +6.4 bp | 0.48% | -0.73% | 4.228% | -495 bp |
| 9 | ETH-1JAN27 | 44 min | 20.49 | -2.2 bp | -0.40% | -2.80% | 4.180% (flat) | -698 bp |
| 10 | BTC-1JAN27 | 5 min | 20.46 | -7.4 bp | -1.33% | -3.74% | 4.180% (flat) | -792 bp |
| 11 | ETH-25DEC26 | 2 min | 13.46 | -3.9 bp | -1.06% | -5.40% | 4.180% (flat) | -958 bp |
| 12 | BTC-25DEC26 | 0 min | 13.46 | -8.4 bp | -2.29% | -6.63% | 4.180% (flat) | -1081 bp |
| unranked (stale) | ETH-25JUN27 | 122 min | 195.54 | +145.6 bp | 2.72% | 2.42% | 4.576% | -216 bp |
| unranked (stale) | ETH-26FEB27 | 1130 min | 77.24 | +36.3 bp | 1.72% | 0.96% | 4.331% | -337 bp |

To match the bill after taker fees, BTC-24SEP27 needed a basis of +382.4 bp; it traded at +268.3 bp. BTC-25DEC26 needed +31.4 bp and traded at -8.4 bp.

**Liquidation of a $1M short** (coin-margined inverse; Deribit Standard Margin, Tier 4; $1M is 1.333% of the $75M Max Amount, below C3 = 3%, so L(N) = 25x, IM 4.000%, MM 2.667%). Rally from the entry futures price that takes the short to maintenance margin, by the share of the coins bought that sits in the Deribit account:

| Posted margin | 10% | 25% | 50% |
|---|---:|---:|---:|
| BTC and ETH | +8.15% | +29.78% | +94.67% |

With 100% posted the hedged short is never margin-called: its coin equity and its maintenance requirement both scale with 1/P. Posting less keeps more coin off the exchange, and the table prices that trade-off.

## Inputs not observable at the close (flagged, not backfilled)

- **Stale trades.** ETH-25JUN27's last trade was 122 minutes before the close, and ETH-26FEB27's was 1,130 minutes before. Both are listed and unranked. Deribit's public API serves no historical order book, so the script substitutes nothing for them.
- **Fee and margin pages are current-version only.** Deribit's help centre serves the live article. The script archives each one with its `updated_at`, retrieval time and SHA-256, and checks that `updated_at` falls before the close. All three pass for December 11. On the December 10 rerun the fee check fails, because Deribit edited the fee page on December 11 at 05:52 UTC; the API commissions still match the page.
- **Index exceptions: none.** Every trade's index is within 25 bp of Coinbase's 1-minute close for that minute; the largest gap is +9.2 bp (BTC-1JAN27 and BTC-26MAR27, same minute). The index at the close is +3.2 bp (BTC) and +0.6 bp (ETH) from Coinbase's hourly close.
- **Aave is floating.** The 30-day realized rate is a trailing measure, not a term rate for any tenor.

## Inputs

| Input | Source (keyless) | Pinned to |
|---|---|---|
| Futures listed, specs, commissions | [get_instruments](https://www.deribit.com/api/v2/public/get_instruments?currency=BTC&kind=future&expired=false), [get_instrument](https://www.deribit.com/api/v2/public/get_instrument?instrument_name=BTC-24SEP27) | listing pulled 2026-12-14; created before the close |
| Last trade per future | [history.deribit.com get_last_trades_by_instrument_and_time](https://history.deribit.com/api/v2/public/get_last_trades_by_instrument_and_time?instrument_name=BTC-24SEP27&start_timestamp=1796936400000&end_timestamp=1797022800000&count=1&sorting=desc) | last trade at or before 21:00 UTC |
| Fee table, delivery fees | [Deribit help centre, Fees (article 25944746248989)](https://support.deribit.com/api/v2/help_center/en-us/articles/25944746248989.json) | updated 2026-12-11T05:52:45Z |
| Margin formula and tiers | [Standard Margin (article 25944811528477)](https://support.deribit.com/api/v2/help_center/en-us/articles/25944811528477.json) | updated 2026-11-11T22:30:27Z |
| Max Amount, contract type | [Inverse Futures (article 31424938981533)](https://support.deribit.com/api/v2/help_center/en-us/articles/31424938981533.json) | updated 2026-11-14T10:09:18Z |
| Index cross-check | [Coinbase Exchange candles](https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600&start=2026-12-11T18:00:00Z&end=2026-12-11T21:00:00Z), 1h and 1m | the 20:00-21:00 hour; each trade's minute |
| Treasury bills | [Treasury daily bill rates CSV, 2026](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv) | row 12/11/2026 |
| Aave v3 USDC normalized income | [Aave v3 Pool](https://etherscan.io/address/0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2) `getReserveNormalizedIncome(USDC)` via a public node | blocks 26609525 (close) and 26394233 (30 days earlier) |

Every raw response is archived: close reads in `reads_deribit_carry.json` (36 KB), and the documents, listings, bill CSV, block headers and minute candles in `reads_deribit_carry_bulk.json`.

## Deribit's terms, word for word (retrieved 2026-12-14 05:42 UTC)

- Fees, standard tier row: `Standard None 1.5 / 3.5 3 / 3 12.5 0 / 3 2 / 5` (futures maker/taker 1.5/3.5 bp; spot maker/taker 2/5 bp).
- Delivery: `BTC/ETH Weekly Futures 0% BTC/ETH Futures 0.025%`.
- Margin: "IM = 1/L(N), MM = 2/3 · IM", tier row `Tier 4 25 4 3% 0.35`, and `Tiers Instruments (Futures) Tier 4 BTC, ETH, SOL, XRP, HYPE`.
- Inverse futures: `Max Amount (USD) 75,000,000 75,000,000`; "Cash settlement in BTC." / "Cash settlement in ETH."

## Method

1. **Futures.** Every BTC and ETH future created before the close with more than 7 days to expiry. For each, the last trade at or before 21:00 UTC (1-day lookback, widened to 7). Basis = trade price / the `index_price` in that same record - 1. Trades older than 60 minutes are flagged and unranked.
2. **Annualize** simple actual/365: basis × 365 / days, where days runs from the trade time to the 08:00 UTC expiry.
3. **Fees,** as a share of notional, taker: buy spot on Deribit (5 bp), short the future (3.5 bp), delivery (2.5 bp; 0 on weeklies), sell spot after expiry (5 bp). That's 16.0 bp in all, or 13.5 bp on a weekly, annualized over the tenor. The maker column uses 2 / 1.5 / delivery / 2 bp.
4. **The hedge locks the basis** when the short is sized at Q·F USD against Q coins bought at spot S. At settlement price P the coins held are Q + Q·F·(1/P − 1/F), worth Q·F in USD for any P, which is a return of F/S − 1. `test_inverse_short_sized_at_q_times_f_locks_the_basis` checks this.
5. **Bills.** Treasury's bank-discount rate d for each bill is converted to simple actual/365, (1/(1 − d·t/360) − 1) × 365/t, then interpolated linearly by days. Below 28 days the 4-week rate is held flat.
6. **Aave.** (I_close / I_30d − 1) × 365 / elapsed days, from `getReserveNormalizedIncome(USDC)` at the last Ethereum block at or before each close.
7. **Liquidation.** The account holds a posted fraction m of the Q coins. Coin equity = m·Q + Q·F·(1/P − 1/F), and maintenance = MM·Q·F/P. They meet at P/F = (1 − MM)/(1 − m).

## Results and judgment

- *Measured:* 0 of 12 fresh tenors beat the bill after taker fees, and 0 of 14 at maker fees. The curve's best point, September 2027, sits 145 bp short; its basis would have to rise from +268.3 bp to +382.4 bp.
- *Measured:* the front two expiries trade below the index on both coins (BTC-25DEC26 -8.4 bp, BTC-1JAN27 -7.4 bp), so a cash-and-carry there pays to hold the position.
- *Measured:* the December 10 close, rerun with the same script, gives the same call: 0 of 15 fresh tenors above the bill, best BTC-24SEP27 at -155 bp (`run_output_2026-12-10.txt`).
- *Judgment:* the hedged carry also adds exchange exposure that bills and Aave don't carry: the posted coins sit at Deribit. Posting 25% keeps 75% off the exchange but liquidates the short on a 29.78% rally.
- *Judgment:* the comparison favors the carry where it can. It charges no funding cost on the posted coins. Paying maker instead of taker fees closes only 10 bp of the 145 bp gap: the maker column reads -135 bp.

## What would change the call

- The September 2027 basis rising above about +382 bp, or bills falling about 145 bp, with the same fees.
- Holding the coins anyway (an existing BTC treasury): then the spot legs' 10 bp drop out and the comparison becomes the basis against the opportunity cost of the coins, a different question.

## Hashes and provenance

`SHA256SUMS.txt` (check with `sha256sum -c SHA256SUMS.txt`):

```
f7d8e3e5f0d96e8a09c397d4e9113a5b9766eab873645a25e7c0ed5748a604db  deribit_carry.py
8bcb5d6d51f47124370e0f90c3947ca8be8103629dab7ac237c73036c7600608  test_deribit_carry.py
d64977a0441b583cd646c8fab854daf1f0c0d4c25a045b5623111025e6fa5f3a  deribit_carry_2026-12-11.csv
a14c346958e0491aafc0c5f4e3ea56aede92d1d9c020411b31c0d814d847ae93  deribit_carry_2026-12-10.csv
297c65509b281a316a0ae9272a543d8c2469ab50b021d0d976d83425dee2a150  reads_deribit_carry.json
16e6e0c0337111798bb2d63ae695d6e3f8415a4a662628cdb2dd82a9f12d1836  reads_deribit_carry_bulk.json
cd3a8e272770b2c3f9e01c7e580eb23095c9582bb8f56bbe75d74ba7618e831a  reads_2026-12-10.json
727bf1eb0c8aa712e58809e5460c060bd62491277b9265307a8c90475e2900db  reads_2026-12-10_bulk.json
```

Deribit help-centre articles, archived raw in `reads_deribit_carry_bulk.json` (SHA-256 of the article body as served):

- 25944746248989 'Fees': updated 2026-12-11T05:52:45Z, pulled 2026-12-14T05:42:57Z, body sha256 5f1b9bbee6c1183e4e7a8872fc6e865fa80f083856ed16fbf81506ce367a53e5.
- 25944811528477 'Standard Margin': updated 2026-11-11T22:30:27Z, pulled 2026-12-14T05:42:58Z, body sha256 c82b9d71704fbbb4267e1e582f33ea16da8301d2589a0ccf3a2aa1c217f44f5a.
- 31424938981533 'Inverse Futures': updated 2026-11-14T10:09:18Z, pulled 2026-12-14T05:42:59Z, body sha256 5badd7f5e13f3a26eef715b16101aa077e1f19e7d318d730f2c7c834cf242e1e.

Every other read carries its URL (or the node and JSON-RPC body) and its pull time in the archive.

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
cd crypto-rates-notes/2026-12-11-deribit-carry
sha256sum -c SHA256SUMS.txt             # the archives, CSVs and script are the hashed bytes
python deribit_carry.py                 # replays from the archives, no network; prints the report and "N PASS, 0 FAIL"
python -m unittest -v test_deribit_carry
python deribit_carry.py --fetch         # re-reads every public source keyless and rewrites the archives
python deribit_carry.py --date 2026-12-10 --archive reads_2026-12-10.json   # the second close
```

Python 3.9+, standard library only. Outputs: `deribit_carry_2026-12-11.csv`, `report_deribit_carry_2026-12-11.md`.

Since 2026-12-18 the script reads through the shared module [`../replaykit/replaykit.py`](../replaykit/replaykit.py), so run it from a clone of this repository, not as a single downloaded file. The archives and result CSVs are unchanged: [`.github/workflows/replay-notes.yml`](../.github/workflows/replay-notes.yml) reruns them offline and checks each CSV's sha256. The script hash above is the current one; the earlier single-file script is in the git history.

AI assistance: an AI coding assistant drafted the script, tests and this memo under the author's direction. Every figure above is printed by the script from the archived public reads.
