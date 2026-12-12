# BMNRC pro-forma replay: carry and the 25% liquidation gate at 1.5x, 2x and 3x (Sep 4 to Dec 11, 2026 closes)

**Since BMNRC opened on Oct 1, a unit built the way Post Fiat describes it would have earned 8.52% a year at 2x, against a 4.21% bill. Funding paid nearly all of it, and the 25% liquidation gate never bound.** The rules fixed before this replay pick 3x: 9.59% net and 9.36% from funding minus fees, with no liquidation. That pick comes from a falling market and doesn't carry over to a rally. In September's rally, before launch, 3x had to reset on Sep 14, 21 and 22, and at one point the price sat 15.89% below its liquidation level.

This replay tests one of Post Fiat's two entry gates. The 15 bp basis gate needs Hyperliquid's mark or oracle price, and neither has a public history. Using trade prices instead, the gap between perp and stock at the close had a median of 14.6 bp and reached 141.3 bp. It was over 15 bp at 32 of 69 closes, so a trade-price test of the gate would measure noise.

**Who uses this:** a network treasury deciding whether to subscribe to BMNRC and at what hedge leverage. It answers whether carry after the liquidation gate and margin buffer beats bills, and what the gate costs in a rally.

## Post-launch run (decision window): Oct 1 to Dec 11, 2026, 51 closes, 71 days

| Leverage | Net / yr | Funding / yr | Fees / yr | Funding − fees | Basis / yr | Mean bill | Net − bill | Closes under 25% | Liquidations | Notional / NAV |
|---|---|---|---|---|---|---|---|---|---|---|
| 1.5x | 7.67% | 7.88% | 0.39% | 7.49% | +0.18% | 4.21% | +3.46% | 0 | 0 | 0.421 |
| 2x (Post Fiat) | 8.52% | 8.76% | 0.44% | 8.32% | +0.21% | 4.21% | +4.31% | 0 | 0 | 0.467 |
| 3x | 9.59% | 9.85% | 0.49% | 9.36% | +0.23% | 4.21% | +5.38% | 0 | 0 | 0.525 |

**Decision under the pre-registered rule:** 3x. Of the cases with no liquidation, it has the highest funding minus fees, and it beats the mean bill on both funding minus fees and net carry.

## Full run, for context: Sep 4 to Dec 11, 2026, 69 closes, 98 days (September closes are pre-launch)

| Leverage | Net / yr | Funding − fees | Basis / yr | Mean bill | Closes under 25% (resets) | Liquidations | Lowest headroom to liquidation |
|---|---|---|---|---|---|---|---|
| 1.5x | 11.28% | 12.96% | −1.68% | 4.17% | 0 | 0 | 29.24% (Sep 22, 23:00 UTC) |
| 2x | 11.25% | 13.15% | −1.90% | 4.17% | 1 (Sep 22) | 0 | 23.91% (Sep 22, 08:00 UTC) |
| 3x | 12.74% | 14.69% | −1.95% | 4.17% | 3 (Sep 14, 21, 22) | 0 | 15.89% (Sep 21, 19:00 UTC) |

The worst hourly rise in the window was 7.32% (the Nov 25, 17:00 UTC candle, high over open). The largest rise from a reset price to a later hourly high was 24.36% at 1.5x, 16.79% at 2x and 10.30% at 3x. All three came in September's rally.

## What the numbers say (measured), and what they mean (judgment)

**Measured:**
- **Funding drove the result.** After launch, funding minus fees was 7.49% to 9.36% a year, and the basis mark-to-market added only 0.18% to 0.23%. Over the full run, the basis cost 1.68% to 1.95% a year.
- **The gate never bound after launch, because BMNR fell 57.7%:** from $26.73 at the Oct 1 close to $11.31 on Dec 11. The short's gains piled up as margin. At 2x, margin was 0.735 of a 1.017 NAV by Dec 11, and the funding-earning notional had shrunk from 0.666 to 0.276 times NAV. The rules reset only when distance falls under 25%, never when it widens.
- **In the September rally it did bind.** BMNR rose from $24.97 on Sep 4 to $28.76 on Sep 22. A fresh 3x short starts 26.98% from liquidation, so a rise of 1.59% breaches the gate (14.29% at 2x, 26.98% at 1.5x, before funding).

**Judgment:**
- On this window, a BMNRC-style unit beat bills at every leverage tested, with no liquidation. xyz:BMNR's funding paid that edge; after launch, basis added only 0.18% to 0.23%.
- The rule's output is 3x. Our read is that the evidence supports Post Fiat's 2x: a fresh 3x short starts 1.98 points above the 25% gate, and it breached the gate three times in the sample's only rally.
- 3x ranks first only because the window after launch had no sustained rally. A treasury that expects rallies should weigh the September result: 3x reset on Sep 14, 21 and 22 and came within 15.89% of its liquidation price.
- The one-sided gate leaves margin idle after a fall. By December it had cut the funding-earning notional from 0.666 to 0.276 times NAV. A keeper that also re-levers after falls would earn more. Post Fiat's stated gates don't include that, and this replay doesn't test it.

## Not observable, flagged, never filled in

- **BMNRC's own book.** Its accounts are not public. This is a pro-forma unit under Post Fiat's stated structure.
- **Felix stock-leg costs:** fees, custody and spread. Also bridge transfers between Felix (Ethereum) and Hyperliquid, and gas. The replay sets all of them to zero, so every carry figure is gross of them.
- **Mark and oracle history.** Funding notional, the liquidation tests and the basis column use the hourly trade-candle close. The trade high overstates the mark, so the hourly liquidation test is conservative.
- **The fee and margin settings before Dec 11.** The replay applies the tier-0 taker fee of 0.090% and maximum leverage of 10, read on Dec 11 and again live at fetch, back to Sep 4.
- **The top-up (reset) rule** is this replay's, not Post Fiat's.

## Inputs (all keyless, archived raw with fetch times in `inputs_*.json`)

| Input | Source | Used for |
|---|---|---|
| BMNR daily close | https://api.nasdaq.com/api/quote/BMNR/historical (and `/dividends`: none) | stock leg at each close |
| xyz:BMNR 1h candles | https://api.hyperliquid.xyz/info `candleSnapshot` | perp price at each close and each hour; hourly liquidation test |
| xyz:BMNR funding | https://api.hyperliquid.xyz/info `fundingHistory` (5 pages, 2,356 rows) | hourly funding to the short |
| xyz meta, fees and margin docs | https://api.hyperliquid.xyz/info `meta` (dex xyz); https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md, margining.md, liquidations.md | taker fee, maximum leverage, maintenance, liquidation formula |
| 13-week bill | https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates | the bill comparison |
| BMNRC structure and gates | postfiatl1v2 commit 05737c9, `docs/handoffs/2026-10-01___nazgul__navcoin_create_and_swap_build_phase0_and_bmnrc_opening.md`, lines 17 and 91 | unit construction, 2x, the gates |
| Dec 11 quote record | `../2026-12-11-bmnr-hedge-carry-depth/bmnr_nasdaq_r1_2026-12-11.json` | check of the Dec 11 close |

## Terms quoted word for word (retrieved 2026-12-12)

- postfiatl1v2 handoff: "long BMNR stock on Felix, short `xyz:BMNR` on Hyperliquid"; "hedged isolated at 2x. Entry gates: basis ≤ 15 bps and liquidation distance ≥ 25%".
- Hyperliquid margining.md: "The maintenance margin is currently set to half of the initial margin at max leverage."
- Hyperliquid liquidations.md: "margin_available (isolated) = isolated_margin - maintenance_margin_required"; "During backstop liquidation, the maintenance margin is not returned to the user."

## Method

**Order of commits.** `RULES.md` and `replay_rules.json` went in alone at 2026-12-12T02:08:51Z (`f44f53b`); the script, inputs and outputs came in the next commit. The window's prices had been pulled before the rules commit for a data check (basis noise, run-ups), and the 2026-12-11 note in this repository had already published xyz:BMNR's 30- and 90-day funding averages. No replay NAV, carry or leverage result was computed before the rules commit. The inputs used here were fetched at 02:13Z, after it.

`RULES.md` gives the full method. In short:
- **Unit:** buy Q shares at the close and short Q at the perp close, posting margin Q x P / L. The 0.090% taker fee comes out of equity, and the unit starts at NAV 1.
- **Each hour:**
  - mark the short;
  - credit funding (rows floored to the hour);
  - test the next candle's high against Hyperliquid's isolated liquidation price.
- **Each close:**
  - mark the stock;
  - measure the liquidation distance;
  - if it is under 25%, reset to L at current equity, with the fee on the perp shares traded.
- **Annualizing:** simple, x 365 / calendar days, on the closing NAV after the fee to close the short.

Two interpretations, neither of which changed a number:
- At the final close the distance is measured, but there is no reset; no case was under 25% there.
- The secondary test (close prices only) would re-open at the same close. It found no liquidation.

One deviation from the rules' wording: `RULES.md` says the Dec 11 history close "equals" the archived $11.305. The history row gives $11.31, to the cent, so check 7 compares the two rounded half-up to the cent. The replay uses the history row, as the rules say. Using $11.305 instead would move the 2x post-launch net by -0.064 points.

## What would change the call

- **A sustained rally after launch:** resets at 3x would cost fees and basis, and could liquidate.
- **Funding turning negative** for weeks.
- **Felix, bridge and gas costs** above 4.31% of NAV a year at 2x (3.46% at 1.5x, 5.38% at 3x). That is the whole lead over the bill.
- **Hyperliquid changing xyz:BMNR's maximum leverage or fee scale.**

## Files

- `RULES.md`, `replay_rules.json`: the rules, committed first (`f44f53b`).
- `build_bmnrc_replay.py`: the script. `fetch` re-pulls every input keyless; `build` rebuilds every output from the archive and prints 13 PASS/FAIL checks.
- `replay_closes_full.csv`, `replay_closes_post_launch.csv`: one row per close per leverage. Columns: basis, shares, margin, NAV, funding, fees, mark-to-market, liquidation, distance (before any reset), action and bill.
- `replay_summary.csv`: one row per run and leverage.
- `run_output.txt`: the printed run.
- `RAW_PROOF.md`: raw reads behind the headline figures, with keyless replays.
- `inputs_*.json`: raw bodies with URLs, request bodies, fetch times and sha256.

## Reproduce

```
python build_bmnrc_replay.py build    # from the archived inputs; 13 PASS checks; byte-identical outputs
python build_bmnrc_replay.py fetch    # optional: re-pull every input keyless, then build again
```
Python 3 standard library only.
