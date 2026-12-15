# BMNRC two-sided margin reset bands: rules, committed before any band result is computed

This file fixes the study before any reset-band replay is run. It extends the published replay in [`2026-12-11-bmnrc-replay`](../2026-12-11-bmnrc-replay/) (rules in commit `f44f53b`, script `build_bmnrc_replay.py` in commit `dd12fbe`), and every rule not changed here is that replay's rule, unchanged.

## What was already known when these rules were written

- **The path.** The published replay ran to the December 11, 2026 close. Its post-launch 2x unit ended with margin 0.734860427 of NAV 1.0168311888 (72.3% idle) and perp notional over NAV of 0.2764943076, against 0.666 at the opening, after BMNR fell 57.7% from the October 1 close ($26.73 to $11.31; the published December 11 close is Nasdaq's history row, $11.31, against the archived quote record of $11.305).
- **The bands were chosen after seeing that path.** On the published full-run 2x rows, perp notional over NAV first moved more than 10%, 20% and 40% from 0.666 on September 21, October 14 and November 16. On the published post-launch 2x rows, the deciding run, the same first dates are October 8, October 26 and November 17 (all below; the full run's September 21 move was above). The gross estimate makes a band win on funding likely; the hurdle and cost levels were set knowing it. What is open: which band, cost drag, top-ups and gate breaches after re-levering.
- **A gross estimate.** Mean xyz:BMNR funding from October 1 to December 11 was 18.44% a year, and the full-run 2x unit's notional sat a mean 0.2348 of NAV below 0.666 over the same closes, about 433 bp a year of funding not earned before any cost.
- **Inputs through the December 14 close** were re-pulled keyless before this commit and diffed against the published archive: every published Nasdaq, candle, funding and bill row is identical in the re-pull (72, 2,357, 2,356 and 237 rows). The re-pull adds a December 14 Nasdaq row ($11.31, volume 29,244,510, a distinct row from December 11's $11.31 on volume 32,034,810), hourly candles to the one opening 2026-12-15 00:00 UTC, funding to 2026-12-14 23:00 UTC, and a Treasury December 14 row.

No reset-band NAV, carry or count had been computed.

## Window, runs and leverage

- **Closes:** every US stock-market close from 2026-09-04 to **2026-12-14**. The published replay's close times (20:00 UTC through 2026-10-30, 21:00 UTC from 2026-11-02, 18:00 UTC on 2026-11-27), labels and bill rule apply.
- **Runs:** full (from the 2026-09-04 close) and post-launch (fresh unit from the 2026-10-01 close). **The post-launch run decides.**
- **Leverage:** 2x only, Post Fiat's stated setting. The 25% liquidation-distance gate applies in every case.

## Cases

1. **One-sided (baseline):** the published rule. Reset to 2x only when liquidation distance is under 25% at a close (a "top-up"); re-open at 2x after a liquidation.
2. **Two-sided, band b = 10%, 20%, 40%:** at each close, after funding and the hourly liquidation test:
   - if the short was liquidated, re-open at 2x (as published); else if the gate fires, top-up; else compute r = Q_perp x P / (Q_stock x S + M) and r* = P / (S + P/2) at the same prices. If r < r* x (1 − b) or r > r* x (1 + b), reset to 2x at current equity (a "band reset": margin is released or added and the short re-levered).
   - At 2x the gate fires near r = 1.14 x r*, so the upper side of the 20% and 40% bands cannot fire before the gate.
   - No reset at the last close.

## Costs

- **Perp:** taker fee 0.090% on perp shares traded, as published.
- **Stock leg:** c = 0, 10 or 25 bp; c applies to stock notional traded at the opening, every reset and re-open, and on selling the stock at the last close; end NAV is after both closing costs. With c = 0 the one-sided case is the published replay. Felix's cost is not public; these levels are assumptions, flagged.
- **Reset sizing:** Q' solves Q' x (S + P/2) = E − f x |Q' − Q_perp| x P − c x |Q' − Q_stock| x S. Left minus right is strictly increasing in Q' (S + P/2 > f x P + c x S), so there is one root across the breakpoints Q_perp and Q_stock; the script asserts the residual is under 1e-12.

## What is reported, per run, case and stock cost

- Net annualized carry and net carry minus the mean 13-week bill (simple, x 365 / calendar days), after the closing costs.
- Funding, perp fees and stock costs, each annualized; funding minus perp fees minus stock costs.
- Band resets, top-ups, re-opens; closes under the 25% gate; primary (hourly) and secondary (close) liquidations; smallest hourly headroom to liquidation.
- Top-ups and closes under the gate that follow a band reset (gate breaches on rebounds), with dates.
- Margin utilization = r / r*, mean and minimum; mean perp notional / NAV and mean margin / NAV.
- **The first close of each band reset,** with r, r*, distance and shares before and after.
- Per close: the published columns plus case, stock cost, r*, reset kind and stock cost paid.
- **Limitations stated in the memo:** bands were picked after seeing one falling path; three bands on one window; bridge and transfer costs between venues are unmodelled, which favours bands.

## Decision rule, fixed now

In the post-launch run, rank the band cases with no primary liquidation by funding minus perp fees minus stock costs, annualized, at c = 10 bp. Recommend the top band only if, at both c = 10 and c = 25 bp, it beats the one-sided case on that measure by more than 100 bp a year (a fixed hurdle, an assumption) and its net carry minus the bill is also higher than the one-sided case's. Otherwise report 'not decided by this window'. Basis marks are left out of the ranking: they carry trade-price noise of up to 141 bp of price at a close, which on the extra notional a band holds is up to about 270 bp a year over this window.

## Checks the script must print as PASS or FAIL

1. `RULES.md` matches this commit's sha256 and `replay_rules.json` matches `f44f53b`'s; this file's last close 2026-12-14 overrides the JSON's.
2. The one-sided case at c = 0, run to 2026-12-11 on this folder's inputs, reproduces the published `replay_closes_full.csv` and `replay_closes_post_launch.csv` 2x rows to 1e-9 per numeric column.
3. Every close to 2026-12-14 has a Nasdaq close and a perp candle ending at the close time; funding is hourly with any gap listed.
4. Funding, candle, Nasdaq and Treasury rows overlapping the published archive are identical to it. Any difference stops the run and goes to a dated amendment commit; no silent switch to the archive.
5. Every close has a bill row on or before its date.
6. With c = 0 and a band wider than any observed move (1,000%), the two-sided case equals the one-sided case.
7. Each case's NAV recomputes from its per-close rows to within 1e-9.
8. A second run from the archived inputs gives byte-identical outputs.
9. After every reset r = r* and distance = 1.5 / 1.05 − 1 (42.857%), each to 1e-12.

## Inputs

Re-pulled keyless and archived raw with fetch times: Nasdaq BMNR history (2026-09-01 to 2026-12-15 query), Hyperliquid `xyz:BMNR` hourly candles and funding history from 2026-09-04 to 2026-12-15 00:00 UTC, and the Treasury 2026 daily bill rates CSV. The published replay's archived inputs are used for check 4. Venue parameters (fee, maintenance, liquidation formula) are the published replay's `replay_rules.json`.
