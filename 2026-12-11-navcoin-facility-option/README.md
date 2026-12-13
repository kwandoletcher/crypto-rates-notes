# The free option in Post Fiat's NAVCoin reserve-redemption facility: price age, reservation windows and haircuts (365 days to Dec 11, 2026, 4:00 PM ET)

## Decision

**Question:** Post Fiat's reserve-redemption facility quotes NAVCoin orders off a pinned settlement-asset price, and a reservation holds that price until it expires, with no fee. What is that worth to a user who can see the live price and time the order, at the spec's own pfBTC example terms (issue 1.005, redeem 0.9995, asset factors 1.0000 / 1.0000)?

**Answer, from Coinbase 5-minute closes over the 365 days to the Dec 11, 2026 close.** With a window, the floor decides at the window's end with no foresight, and the upper bound takes the best close in hindsight.
- **BTC.** The redeem-side option is worth 2.64 bp per order when the price is 5 minutes old and the order executes at once, inside the 5 bp redeem spread. At a 1-hour age it is 13.07 bp. A 1-hour reservation window on a 5-minute-old price puts it between 13.68 bp (floor) and 22.37 bp (upper bound). The issue side stays inside its 50 bp spread except at a 24-hour price age or with 24-hour windows.
- **ETH and XRP:** higher. 3.69 and 4.31 bp at a 5-minute age, 17.24 and 19.42 bp at 1 hour.
- **USDT:** under 0.5 bp in every cell (0.44 bp upper bound at a 24-hour age with a 24-hour window). The 1.0000 factors are fine for a dollar settlement asset.
- **Who pays.** The option is paid by the reserve, so by the remaining NAVCoin holders: 2.64 bp per timed BTC order at a 5-minute age with no window, up to 22.37 bp (upper bound) with a 1-hour window. A covering haircut instead moves 37.3-169.7 bp onto every honest BTC order.
- **Haircuts are the expensive fix.** The outgoing factor that holds BTC exercise to 1% of orders at a 1-hour age is Ho = 1.0139. It costs every honest redeemer 137.3 bp to remove a 13.07 bp option. Across the grid, a covering Ho costs honest users 4.7 to 14.1 times the option it removes (10.2 to 14.1 times with no window and ages up to 1 hour).

**Bounds for an issuer, each conditional on its grid cell (table below).** The criterion: the spread one honest order pays covers the option one timed order takes.
- **BTC, ETH and XRP at the example spreads:** keep the maximum price age at 5 minutes, the only age in the grid inside both spreads, at the floor and at the upper bound alike.
- **Reservations:** give them no free window. A 5-minute window is borderline for BTC (4.35 bp floor, 5.15 bp upper bound against the 5 bp spread) and over the spread for ETH and XRP even at the floor (5.92 and 6.84 bp). Either execute within the price epoch, or charge a fee equal to the whole option. For BTC with a 1-hour window at a 5-minute age, that fee is 13.68-22.37 bp.
- **A wider redeem spread also works.** At 10 bp the BTC 15-minute option is 4.19 bp; at 25 bp the 1-hour option is 7.10 bp.
- **USDT (a pfUSD asset):** 1.0000 factors and the example spreads cover the option at every age and window in the grid, up to 24 hours.
- **Hi/Ho:** use them for depeg and bridge risk, not to price the timing option on volatile assets.

**Disclosure:** the 1-hour move quantiles were seen in a data check before the task card. Nothing here is pre-registered. The facility spec is marked "Deferred", so these are design inputs for the later pfBTC, pfETH and pfXRP facilities and the live pfUSDC route, not measurements of a live product.

## Who uses this

Post Fiat NAVCoin issuers and engineers who will register `maximum_price_age_blocks`, reservation expiry and `haircut_policy_bounds` for each settlement asset, and users weighing what a facility quote is worth.

## The spec's terms (postfiatl1v2 at db159c4, retrieved 2026-12-13)

File: [`docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md`](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md)

- [L7](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md#L7): status "Deferred".
- [L642-L644](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md#L642-L644): each settlement asset registers `maximum_price_age_blocks` and `haircut_policy_bounds`. No values are published.
- [L750](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md#L750): the only window rule is that "validity and freshness windows must be nonzero and ordered".
- [L874-L935](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md#L874-L935) (sec. 11.1-11.3): issue pays settlement_in = ceil(issue value × Dset / floor(P × Hi / BPS)); redeem gets settlement_out = floor(redeem value × Dset / ceil(P × Ho / BPS)), with Ai ≥ 1, Br ≤ 1, Hi ≤ 1 and Ho ≥ 1.
- [L958-L981](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md#L958-L981) (sec. 11.5): the pfBTC example at issue 1.005, redeem 0.9995 and factors 1.0000 / 1.0000. Issuing 100,000 NAVCoin pays 1.00500000 pfBTC; redeeming them receives 0.99950000 pfBTC.
- [L1044-L1093](https://github.com/postfiatorg/postfiatl1v2/blob/db159c4e1ab2c84f4ade3bad07a0671ba6effac1/docs/deferred-plans/NAVCOIN-RESERVE-REDEMPTION-SYSTEM-SPEC-20260730.md#L1044-L1093) (sec. 13.2-13.4): the user signs the "settlement price epoch and packet hash" and an `expires_at_height`. Execution "recompute[s] pricing from the pinned packets", and expiry only releases capacity. No reservation fee is stated.

## Data

- **Source:** Coinbase Exchange public candles, `https://api.exchange.coinbase.com/products/<PRODUCT>/candles?granularity=300`, keyless, for BTC-USD, ETH-USD, XRP-USD and USDT-USD.
- **Window:** 5-minute bars whose end time falls in 2025-12-11T21:00:00Z to 2026-12-11T21:00:00Z. Coinbase stamps bars by start, so bar end = Coinbase time + 300 s, and the last bar ends at the 4:00 PM ET close.
- **Coverage:** 105,121 closes per asset, with 0 gaps, 0 duplicate bars across overlapping pages and 0 bars outside the boundaries.
- **Closes at the pin:** BTC 46476.25, ETH 1435.64, XRP 0.7689, USDT 0.99918.
- **Archives:**
  - `candles_<asset>_2026-12-11.csv.gz`: bar_end_unix, bar_end_utc and close, with a fixed gzip header.
  - `candles_manifest_2026-12-11.json`: boundaries, row counts, gaps and sha256.
  - `candles_fetch_log_2026-12-11.txt`: the retrieval time, URL and rows returned for every request.
- BTC fell from 91808.02 (the first close in the archive) to 46476.25 over the window, so this was a high-volatility year for BTC.

## Method

1. **Payoffs per order of value V**, with the NAVCoin's NAV held fixed:
   - Redeem: the user gets V × Br / (P0 × Ho) of the asset, worth V × Br × R / Ho at the live price, where R = P / P0. They execute only if that beats keeping the NAVCoin, so the payoff is V × max(Br/Ho × R − 1, 0).
   - Issue: the payoff is V × max(1 − Ai/Hi × R, 0).
   - The option is already net of the spread, because the payoffs use Br and Ai.
2. **Price age a:** the pinned price P0 is a old when the user acts.
3. **Reservation window w:**
   - The floor decides at the window's end, with no foresight.
   - The upper bound takes the best 5-minute close in the window, in hindsight.
   - A real user lies between the two. With no window, they execute at once or not at all, and the two values are equal.
4. **Mean over every 5-minute start in the window**, so orders overlap. The exercise rate is the share of starts with a positive upper-bound payoff.
5. **Covering factors:**
   - The Ho (or Hi) that holds exercise to 1% of orders (0.1% is also in the CSV).
   - What that factor costs an honest user who trades at a fresh price: 1 − 1/Ho per redeem, 1/Hi − 1 per issue.
   - The option left over.
6. **Bounds:**
   - The longest grid price age at which both example spreads cover the option, at the floor and at the upper bound.
   - The fee that zeroes a timed order's edge, which is the whole option at that cell, at a 5-minute age.
7. **Integer rules:** the reference vectors run the sec. 11.2-11.3 integer quotes, check that rounding falls toward the reserve against exact rational values, and reproduce the sec. 11.5 example.
   - The option grid uses the closed-form payoff. Integer rounding moves an order by at most 2 atoms: negligible at the example size (100,000 NAVCoin), and 5 bp on a 1-NAVCoin order (vector row 5).

## Results

**Free option per order at the example terms** (bp of the order; floor / upper bound). Every asset, age and window is in `option_values_2026-12-11.csv`.

| Side | Price age | No window | 5 min window | 1 h window |
|---|---|---|---|---|
| BTC redeem | 5 min | 2.64 | 4.35 / 5.15 | 13.68 / 22.37 |
| BTC redeem | 1 h | 13.07 | 13.68 / 15.33 | 19.31 / 29.49 |
| BTC redeem | 4 h | 28.16 | 28.48 / 30.34 | 31.75 / 42.71 |
| BTC issue | 5 min | 0.15 | 0.43 / 0.48 | 4.46 / 7.11 |
| BTC issue | 1 h | 4.09 | 4.46 / 5.10 | 8.51 / 13.35 |
| ETH redeem | 5 min | 3.69 | 5.92 / 7.04 | 18.04 / 29.46 |
| ETH redeem | 1 h | 17.24 | 18.04 / 20.16 | 25.35 / 38.52 |
| XRP redeem | 5 min | 4.31 | 6.84 / 8.15 | 20.28 / 33.46 |
| XRP redeem | 1 h | 19.42 | 20.28 / 22.73 | 27.98 / 43.37 |
| USDT redeem | 1 h | 0.00 | 0.00 / 0.00 | 0.00 / 0.00 |

**Redeem option with no window at wider redeem spreads** (sensitivity; the spec's example is 5 bp)

| Asset | Price age | At 5 bp | At 10 bp | At 25 bp |
|---|---|---|---|---|
| BTC | 5 min | 2.64 | 1.65 | 0.55 |
| BTC | 15 min | 5.66 | 4.19 | 1.94 |
| BTC | 1 h | 13.07 | 11.14 | 7.10 |
| ETH | 1 h | 17.24 | 15.19 | 10.55 |
| XRP | 1 h | 19.42 | 17.34 | 12.46 |

**Factors that hold exercise to 1% of orders, and their cost to honest users** (BTC; every asset is in the CSV and the run output)

| Price age | Window | Ho | Honest redeem cost | Option left | Hi | Honest issue cost | Option left |
|---|---|---|---|---|---|---|---|
| 5 min | none | 1.0037 | 37.3 bp | 0.230 bp | 1.0000 | 0.0 bp | 0.147 bp |
| 1 h | none | 1.0139 | 137.3 bp | 0.683 bp | 0.9899 | 102.2 bp | 0.705 bp |
| 5 min | 1 h | 1.0173 | 169.7 bp | 0.772 bp | 0.9866 | 136.1 bp | 0.859 bp |
| 1 h | 1 h | 1.0232 | 226.7 bp | 0.943 bp | 0.9799 | 204.7 bp | 1.152 bp |

**Bounds, conditional on each row** (floor / upper bound; `parameter_bounds_2026-12-11.csv`)

| Asset | Reservation window | Longest price age inside both spreads | Fee to zero the edge at a 5 min age: redeem | Issue |
|---|---|---|---|---|
| BTC | none | 5 min / 5 min | 2.64 / 2.64 bp | 0.15 / 0.15 bp |
| BTC | 5 min | 5 min / none | 4.35 / 5.15 bp | 0.43 / 0.48 bp |
| BTC | 1 h | none / none | 13.68 / 22.37 bp | 4.46 / 7.11 bp |
| BTC | 24 h | none / none | 74.34 / 145.51 bp | 70.39 / 132.10 bp |
| ETH | none | 5 min / 5 min | 3.69 / 3.69 bp | 0.30 / 0.30 bp |
| ETH | 5 min | none / none | 5.92 / 7.04 bp | 0.82 / 0.92 bp |
| XRP | none | 5 min / 5 min | 4.31 / 4.31 bp | 0.33 / 0.33 bp |
| XRP | 5 min | none / none | 6.84 / 8.15 bp | 0.91 / 1.02 bp |
| USDT | any, up to 24 h | 24 h / 24 h | at most 0.06 / 0.23 bp | 0.00 / 0.00 bp |

**Reference vectors** (sec. 11.2-11.3 integer rules; NAVCoin 6 decimals assumed, prices USD_1E8, asset 8 decimals; `reference_vectors_2026-12-11.csv`)

| NAVCoin qty | NAV | BTC price | Ai | Br | Hi | Ho | Issue: sats in | Exact | Redeem: sats out | Exact |
|---|---|---|---|---|---|---|---|---|---|---|
| 100,000 | 1.0 | 100,000 | 10050 | 9995 | 10000 | 10000 | 100,500,000 | 100500000.000000 | 99,950,000 | 99950000.000000 |
| 100,000 | 1.0 | 101,000 | 10050 | 9995 | 10000 | 10000 | 99,504,951 | 99504950.495050 | 98,960,396 | 98960396.039604 |
| 100,000 | 1.0 | 99,000 | 10050 | 9995 | 10000 | 10000 | 101,515,152 | 101515151.515152 | 100,959,595 | 100959595.959596 |
| 250,000 | 1.0123 | 46,699.5 | 10050 | 9995 | 9900 | 10100 | 550,133,235 | 550133234.182314 | 536,288,444 | 536288444.795400 |
| 1 | 1.0 | 100,000 | 10050 | 9995 | 10000 | 10000 | 1,005 | 1005.000000 | 999 | 999.500000 |

The first row is the spec's sec. 11.5 example. In every row, the issuer receives at least and pays out at most the exact amount, within 2 atoms.

## Measured results and judgment

**Measured:**
- At the spec's example terms, a user who can time orders against the pinned price earns 2.64-4.31 bp per order on BTC, ETH and XRP at a 5-minute age, and 13.07-19.42 bp at a 1-hour age.
- A 1-hour reservation window on a 5-minute-old price raises that to 13.68-20.28 bp at the floor, and 22.37-33.46 bp at the upper bound.
- USDT's option is negligible.
- Covering the option with factors costs honest users 4.7 to 14.1 times the option.

**Judgment:**
- **The binding term is the 5 bp redeem spread.** The 50 bp issue spread absorbs the issue-side option up to a 4-hour age with no window. The redeem side breaks at 15 minutes for BTC.
- **The cheapest controls are time limits, not haircuts.** Use a short `maximum_price_age_blocks`, and reservations that either execute within the price epoch or pay a fee set from this table.
- **Phase-one pfUSDC is safe on this measure.** The pfBTC, pfETH and pfXRP families need these limits before activation.

## What would change the call

- **The redeem spread:** see the sensitivity table.
- **The NAVCoin's own NAV.** A NAV that moves with the settlement asset, or a stale NAV epoch, adds to or offsets the option. This note holds NAV fixed.
- **Moves inside the bar.** 5-minute closes miss them, so the true option is larger, most at short ages.
- **Exercise skill.** A real user with a reservation window lands between the floor and the upper bound.
- **A block interval.** Once one is set, `maximum_price_age_blocks` maps to the time grid here.
- **Volatility.** BTC halved over this window, and a calmer year lowers every option. The script reruns any 365 days with `--date`.

## Assumptions and limits

- The NAV is held fixed (a dollar NAV), isolating the settlement-asset leg.
- Value is per order and one-sided. No secondary market or round-trip arbitrage is assumed.
- Ages and windows are in time. The spec gives no block interval, so nothing is converted to blocks.
- Orders start at every 5-minute close and overlap, so the samples are not independent.
- The NAVCoin's 6 decimals in the reference vectors are an assumption; the spec binds precision per asset.

## How to reproduce

```
python build_facility_option.py             # fetches 365 days of 5-minute candles (about 1,400 requests, a few minutes)
python build_facility_option.py --offline   # rebuilds every table from the archived candles (still fetches the spec)
```

- **Requirements:** Python 3.9+, standard library only, no API keys.
- **Writes:** the four candle archives, the manifest, the fetch log, `option_values_2026-12-11.csv`, `reference_vectors_2026-12-11.csv` and `parameter_bounds_2026-12-11.csv`.
- **Prints:** every table here, the PASS/FAIL checks, and sha256 checksums of the outputs. `run_output_2026-12-11.txt` is the run behind this note.
- **Reproducibility:** two online runs produced byte-identical archives and tables; the fetch log differs only in retrieval times. The offline rebuild reproduces the tables.

Built with AI assistance and checked by hand. Not investment advice.
