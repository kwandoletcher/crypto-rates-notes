# BMNRC with two-sided margin reset bands vs the one-sided gate: carry recovered and liquidation headroom given up, Sep 4 to the Dec 14, 2026 close

Rules were committed alone, before any band result was computed: [RULES.md](RULES.md), commit [9a0c491](https://github.com/kwandoletcher/crypto-rates-notes/commit/9a0c4910624dd48a152f2911a5b005caffe3eb4a) (GitHub push 2026-12-15 06:56:00 UTC; Wayback copy of the raw file: https://web.archive.org/web/20261215065612/https://raw.githubusercontent.com/kwandoletcher/crypto-rates-notes/9a0c4910624dd48a152f2911a5b005caffe3eb4a/2026-12-15-bmnrc-reset-bands/RULES.md). Every figure below is printed by `build_reset_bands.py` or sits in its CSVs.

## Decision

**For a NAVCoin issuer setting BMNRC's margin reset band, and a network treasury judging what a subscription earns:**

- **The rule fixed in RULES.md selects the 20% band over the one-sided gate.** In the post-launch run (Oct 1 to Dec 14, 2026), a 2x unit that also re-levers when perp notional over NAV moves more than 20% from a fresh unit's ratio earned funding minus perp fees minus stock costs of 10.60% a year at 10 bp stock cost, against 7.75% for the one-sided gate: +284.4 bp a year, and +228.3 bp at 25 bp. Both clear the 100 bp hurdle, and net carry minus the bill is also higher (+167.4 bp at 10 bp, +111.7 bp at 25 bp). Its lead over the 10% band is thin (10.60% against 10.37% at 10 bp), and in the full run the 10% band is ahead on net carry minus the bill (7.16% against 6.79%). This window separates a band from no band, not 20% from 10%.
- **Net carry over the 3-month bill, post-launch, at 10 bp stock cost:** one-sided 2.39%; 10% band 3.69%; 20% band 4.06%; 40% band 3.09%.
- **The cost is liquidation headroom.** The 10% and 20% bands came within 18.46% of the liquidation price in the hour starting 2026-11-23 14:00 UTC; the one-sided unit's closest approach in the post-launch run was 35.34%. No band closed under the 25% gate, and none was liquidated.
- **Margin put to work:** mean perp notional over NAV was 0.628 for the 20% band against 0.463 one-sided; mean margin over NAV 0.372 against 0.537.

**Who uses this:** a NAVCoin issuer choosing BMNRC's reset band and stock-leg cost budget, and a network treasury judging the carry a BMNRC subscription earns.

## Snapshot

- Window: every US close from 2026-09-04 to **2026-12-14** (70 closes); the post-launch run starts at the 2026-10-01 close (52 closes, 74 days) and decides. Close times as published: 20:00 UTC through 2026-10-30, 21:00 UTC from 2026-11-02, 18:00 UTC on 2026-11-27.
- Unit: long BMNR, short Hyperliquid `xyz:BMNR` isolated at 2x, with the 25% liquidation-distance gate from Post Fiat's postfiatl1v2 handoff. Pro-forma: BMNRC's own book is not public.
- **Baseline reconciliation:** the one-sided case at 0 bp stock cost, run to 2026-12-11 on this folder's re-pulled inputs, reproduces the published `2026-12-11-bmnrc-replay` 2x rows in both runs: 120 rows x 15 numeric columns, max abs difference 4.99e-11 (check 2). Every published Nasdaq, candle, funding and bill row is identical in the re-pull (check 4).

## Not observable, flagged and not filled in

- **The bands were chosen after seeing one falling path.** On the published post-launch rows the 10%, 20% and 40% bands first fire on October 8, October 26 and November 17, and RULES.md lists these dates. Three bands on one window is a small, hindsight-informed sample.
- **Stock-leg cost on Felix is not public.** 0, 10 and 25 bp of stock notional traded are assumptions.
- **Bridge and transfer costs between the stock and perp venues are unmodelled,** which favours bands: the 20% band resets 3 times post-launch, the one-sided unit never.
- **Hyperliquid's mark price has no public history.** Liquidation is tested on hourly trade highs, which overstates the mark, so headroom is conservative.

## Inputs

| Input | Source | Pulled (UTC, Dec 15) |
| --- | --- | --- |
| BMNR closes | Nasdaq history `https://api.nasdaq.com/api/quote/BMNR/historical?assetclass=stocks&fromdate=2026-09-01&todate=2026-12-15&limit=200`, and its dividends endpoint (none) | 06:54:50 |
| Perp prices | Hyperliquid `candleSnapshot`, `xyz:BMNR`, 1h, 2026-09-04 to 2026-12-15 00:00 (2,430 candles) | 06:54:52 |
| Funding | Hyperliquid `fundingHistory`, `xyz:BMNR`, same span, 5 pages (2,428 rows) | 06:54:53-54 |
| 13-week bill | Treasury daily bill rates CSV 2026, `13 WEEKS COUPON EQUIVALENT` | 06:54:54 |
| Venue rules | `replay_rules.json`, byte-identical to the published rules commit `f44f53b` (taker fee 0.090%, maintenance 5%) | |

Each `inputs_*.json` keeps the URL, request body, fetch time, server date, sha256 and raw body. `SHA256SUMS` lists the rules, inputs and the three output CSVs; after a rerun `sha256sum -c SHA256SUMS` must pass.

## Method

Fixed in [RULES.md](RULES.md). The one-sided case is the published replay: reset to 2x only when liquidation distance falls under 25% at a close. The two-sided case also resets when r = perp notional / NAV leaves r* x (1 ± b), where r* = P / (S + P/2) is a fresh 2x unit's ratio at the same prices. A reset re-sizes both legs at current equity, paying the 0.090% perp fee and the stock cost c on shares traded; costs also apply at the opening and at the last close. Funding, the hourly liquidation test and the bill follow the published rules.

## Results

**Post-launch run, Oct 1 to Dec 14 (74 days), annualized** (`reset_bands_summary.csv` has every run and cost)

| Case | Stock cost | Net carry | Funding | Perp fees | Stock costs | Funding − fees − costs | Net − bill | Band resets | Min hourly headroom |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| one-sided | 10 bp | 6.60% | 8.64% | 0.42% | 0.47% | 7.75% | 2.39% | 0 | 35.34% |
| band 10% | 10 bp | 7.90% | 12.31% | 0.92% | 1.02% | 10.37% | 3.69% | 9 | 18.46% |
| band 20% | 10 bp | 8.27% | 12.19% | 0.76% | 0.84% | 10.60% | 4.06% | 3 | 18.46% |
| band 40% | 10 bp | 7.31% | 10.59% | 0.63% | 0.70% | 9.25% | 3.09% | 1 | 35.34% |
| one-sided | 25 bp | 5.89% | 8.63% | 0.42% | 1.17% | 7.05% | 1.68% | 0 | 35.34% |
| band 20% | 25 bp | 7.01% | 12.17% | 0.75% | 2.09% | 9.33% | 2.79% | 3 | 18.46% |

Mean 13-week bill over the closes: 4.21%. No case had a primary or secondary liquidation, a top-up after a band reset, or a close under 25% after a band reset.

**First band resets, post-launch (10 bp):** 10% band on 2026-10-08 (r 0.599335 vs r* 0.667332; margin 0.401901 to 0.333905 of the unit); 20% band on 2026-10-26 (r 0.520806 vs r* 0.667663; margin 0.482502 to 0.335227); 40% band on 2026-11-17 (r 0.390657 vs r* 0.666274; margin 0.615450 to 0.336490). Every reset is in `reset_bands_resets.csv`; every close of every case is in `reset_bands_closes.csv`.

**Full run, Sep 4 to Dec 14 (101 days), 10 bp:** net carry minus the bill is 5.60% one-sided, 7.16% for the 10% band, 6.79% for the 20% band and 6.39% for the 40% band. The 10% band's first reset (2026-09-21) fired on the upper side, at r / r* = 1.1178, before the 25% gate.

## Measured, then judgment

- *Measured:* carry, costs, resets and hourly headroom on one path, under fixed rules. *Assumed:* the stock-cost levels; no bridge, transfer or gas cost; trade prices stand in for the mark.
- *Judgment:* re-levering after a fall recovers part of the funding a one-sided gate leaves idle, and on this path the 20% band does it with three resets. The price is real: at the worst hour re-levered units sat 18.46% from liquidation against 35.34% one-sided (full run: 18.46% against 23.91%). On 2026-11-23 the 10% and 20% bands closed at a distance of 28.11%, so the gate never fired on a day the hourly high came within 18.46%. An hourly headroom alarm is the obvious pairing; this replay does not test one.

## What would change the call

- A sharp rally right after a band reset: the November 23 hour came within 18.46% of liquidation.
- Bridge and transfer costs across the 20% band's three resets that take back its lead beyond the 100 bp hurdle (it leads by 284.4 bp a year at 10 bp and 228.3 bp at 25 bp).
- A rising path, where the gate, not the band, does the work.

## Reproduce

```
git clone https://github.com/kwandoletcher/crypto-rates-notes
cd crypto-rates-notes/2026-12-15-bmnrc-reset-bands
python build_reset_bands.py
```
Rebuilds every number from `inputs_*.json` with no network, runs the nine checks in RULES.md and writes `reset_bands_closes.csv`, `reset_bands_resets.csv` and `reset_bands_summary.csv`. It reads `../2026-12-11-bmnrc-replay` for checks 2 and 4. `python build_reset_bands.py fetch` re-pulls the inputs keyless. Python 3.9+, standard library only.

Prepared with AI assistance for code and drafting; every figure is produced by the script from the archived inputs.
