# BMNRC pro-forma replay: rules, committed before the replay script

This file and `replay_rules.json` fix the replay before any replay code or output exists. The script will refuse to run if either file differs from this commit. A later change goes in a separate, dated amendment commit that says what changed and why.

Disclosure: inputs were pulled before this commit, for the 2026-12-11 note in this repository and for a data check of basis and run-ups. No NAV or carry was computed.

## What is replayed

A pro-forma BMNRC unit: long BMNR common stock and short the Hyperliquid perpetual `xyz:BMNR` in isolated margin, with equal share counts. postfiatl1v2 at commit 05737c9, `docs/handoffs/2026-10-01___nazgul__navcoin_create_and_swap_build_phase0_and_bmnrc_opening.md` (lines 17 and 91), describes BMNRC as "long BMNR stock on Felix, short `xyz:BMNR` on Hyperliquid", "hedged isolated at 2x", with entry gates "basis ≤ 15 bps and liquidation distance ≥ 25%". This is not BMNRC's own book; BMNRC's accounts are not public. Every figure is pro-forma.

- **Window:** every US stock-market close from 2026-09-04, the first close with an `xyz:BMNR` hourly candle, to 2026-12-11. Closes before 2026-10-01 are labelled `pre-launch`, because BMNRC opened on 2026-10-01.
- **Two runs:** a full run from the 2026-09-04 close, and a post-launch run with a fresh unit from the 2026-10-01 close. The post-launch run decides; the full run is context.
- **Leverage cases:** 1.5x, 2x and 3x. 2x is Post Fiat's stated setting; the others are sensitivities.
- **Gate tested:** liquidation distance of at least 25%. The 15 bp basis gate is **not replayed**: it needs Hyperliquid's mark or oracle price, which has no public history. Basis is reported per close from trade prices, as information only.

## Prices and times

- **Close time:** 4:00 PM ET; 1:00 PM ET on 2026-11-27. In UTC: 20:00 through 2026-10-30, 21:00 from 2026-11-02, and 18:00 on 2026-11-27.
- **Stock price:** Nasdaq's historical close for the date (`api.nasdaq.com/api/quote/BMNR/historical`, keyless). For 2026-12-11, use the history row if it has posted, and check that it equals the $11.305 quote record archived in `2026-12-11-bmnr-hedge-carry-depth`. If the row is missing at run time, use that archived record, labelled "Nasdaq quote record close".
- **Perp price at a close:** the close of the `xyz:BMNR` 1-hour candle that ends at the close time (`candleSnapshot`, interval 1h). It is a trade price, not the mark.
- **Funding:** `fundingHistory` rows for `xyz:BMNR`. Hyperliquid stamps them a few milliseconds after the hour, so funding times are floored to the hour. A row at hour t is paid on the position held at t. Rows after one close and at or before the next accrue to that interval. A row at hour t is credited before the candle starting at t is tested, and before any reset at t. Payment = shares x perp price x rate; the short receives a positive rate. The perp price is the close of the hourly candle ending at t, since oracle history is not public.
- **Bill:** Treasury daily bill rates CSV, `13 WEEKS COUPON EQUIVALENT`, using the latest row dated on or before the close date. Rows are quoted at about 3:30 PM ET. Days the bond market is shut and stocks trade (2026-10-12, 2026-11-11) take the prior row. So does 2026-11-27, whose same-day row is quoted after the 1:00 PM close.
- **Dividends:** Nasdaq lists none for BMNR. Any that appear in the window are credited to the long.

## Unit accounting

The unit starts at NAV 1.000000. The case leverage is L; the taker fee is f = 0.090% (tier-0 base 0.045% x HIP-3 scale 2, read 2026-12-11 and applied to every trade); maintenance is l = 0.05, half the initial margin at `xyz:BMNR`'s maximum leverage of 10 (`marginTableId` 10, one tier).

- **Open, or reset at equity E:** buy Q shares at the stock price S. Short Q at the perp price P, and post isolated margin M = Q x P / L. The fee comes out of equity, so E = Q x S + Q x P / L + f x (shares traded) x P. At a reset, Q' solves Q' x (S + P / L) = E − f x |Q' − Q| x P, in closed form on the branch that is self-consistent. The stock leg trades at S with no cost.
- **Between closes:** margin M changes by the short's P&L, Q x (P at the last close − P now), plus funding. Stock value is Q x S. Margin earns no interest.
- **NAV at a close:** Q x S + M. Units stay at 1. NAV on the opening row is after the opening fee, so it is below 1.000000.
- **Order at each close:** funding; the hourly test on the candle ending at the close; distance measured and counted; then any reset. Candles run every hour, weekends included.
- **Liquidation price (Hyperliquid's isolated formula, short side):** liq = P + (M − l x Q x P) / Q / (1 + l). A fresh 2x short gives +42.857%. **Liquidation distance** = liq / P − 1.
- **Gate:** at each close, if the distance is under 25%, reset to leverage L at current equity: sell or buy stock and resize the short to the new Q. A fee applies on the perp shares traded. The reset rule is this replay's, not Post Fiat's. There is no reset when the distance widens after a fall. Margin then sits idle, which lowers carry.
- **Liquidation test, primary:** in each hour, if the candle's high reaches the liquidation price recomputed from the margin at the start of the hour, the isolated margin is lost in full (backstop liquidation keeps the maintenance margin). The stock leg stays unhedged until the next close, then the unit re-opens at L. This is an upper bound on the loss, since a liquidation through the book would return leftover margin. **Secondary:** the same test on the perp price at each close only. The trade high overstates the mark, so the primary test is conservative.
- **Not modelled, set to zero and flagged:** Felix fees, custody and spread on the stock leg; bridge transfers between the venues; gas.
- **End:** NAV is marked at the 2026-12-11 close, before and after the fee to close the short. Carry figures and the decision use the NAV after that fee.

## What is reported

- **Per close, per case:** date, `pre-launch` label, stock close, perp close, basis in bp, shares, margin, NAV per unit, funding in the interval, fees, reset flag, liquidation distance, hourly liquidation flag, and the bill.
- **Per case and run:**
  - net annualized carry (simple, x 365 / calendar days);
  - its split into funding minus fees, and basis mark-to-market (stock change minus perp change);
  - the mean bill over the same closes, and net carry minus the bill;
  - closes with distance under 25%;
  - primary and secondary liquidations;
  - **worst hourly rise:** the largest single-candle high / open − 1 in the window;
  - the largest rise from a reset price to a later hourly high, against the distance at that reset;
  - the smallest headroom to liquidation in any hour;
  - mean perp notional / NAV.
- **Decision rule, fixed now:** in the post-launch run, rank the cases with no primary liquidation by funding minus fees, annualized. Recommend the top case only if it beats the mean bill on both funding minus fees and net carry. If the two disagree, report "not decided by this window". The ranking leaves out basis marks because they carry trade-price noise of up to about 141 bp at a close.

## Checks the script must print as PASS or FAIL

1. The rules files match this commit's sha256.
2. Every close in the window has a Nasdaq close and a perp candle ending at the close time.
3. Funding rows are hourly; any gap over one hour is listed.
4. Every close has a bill row on or before its date.
5. The liquidation formula gives +42.857% for a fresh 2x short.
6. Each case's NAV recomputes from its per-close rows to within 1e-9.
7. The 2026-12-11 stock close equals the archived $11.305.
8. A rerun from the archived inputs gives byte-identical outputs.

## Inputs archived raw with fetch times

Nasdaq history and dividends, Hyperliquid hourly candles, funding history and the `xyz` meta (live read beside the 2026-12-11 archive), Treasury bill CSVs, and Hyperliquid's `margining.md`, `liquidations.md` and `fees.md`. The script can rebuild from the archive or refetch everything keyless and diff.
