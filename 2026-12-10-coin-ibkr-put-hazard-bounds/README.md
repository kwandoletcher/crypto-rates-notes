# Coinbase (COIN) and Interactive Brokers (IBKR) default hazard from deep puts, close of Dec 10, 2026: bounds, gate counts and BTC/ETH netting

## Decision

**A network treasury holding assets at Coinbase or Interactive Brokers should charge each venue the synthetic hazard from Post Fiat's NAVCoin counterparty-risk post, not a quoted one, as of the Dec 10, 2026 close.** The quotes give that synthetic its reference level.

- **Neither venue gets a quoted 90-day put-spread hazard, the post's estimator for listed equities.** No 90-day spread passes the open-interest and width gates at any barrier (30%, 40% or 50% of the close), in any of the 9 gate settings tested. At a single expiry, only COIN's Mar 19 $45/$50 pair passes, and only in the loosest setting. The post's rule for that case: "Quotes that fail demote the venue to synthetic grade."
- **IBKR has one put at or below any barrier** in the two expiries either side of 90 days: the Mar 19 $35. It has an ask of $0.50, no bid and 25 contracts of open interest. At most it implies 5.37%/yr over 99 days. It gives no 90-day figure, because Feb 19 has no strike that low.
- **What the COIN quotes do bound.** These come from the post's single-put formula, used here as a labelled extension.
  - The 90-day COIN hazard at a 50% barrier is 7.18-10.44%/yr, with 8.81%/yr at mid-quotes.
  - BTC deep puts on the same rule give 7.96-8.68%/yr, and these pass the gates.
  - So COIN's excess over BTC is 0.00-2.48%/yr, and over ETH 0.00-4.12%/yr.
  - Those are upper bounds for β of 1 or more. The market strikes sit deeper than COIN's $50 (50% of the close): BTC's $20,000 is 42% of the index, ETH's $600 and $500 are 41% and 34%. A deeper strike gives a lower put/K, so netting like for like would leave less excess, not more.
- **Constraint 1, the post's own test.** The post requires that "the synthetic deep put must rarely undercut the quoted ask."
  - **COIN:** the one put that passes the main gate is the Mar 19 $50, at 7.92-10.22%/yr over 99 days (9.07 at mid). A synthetic priced under its $1.35 ask, below 10.22%/yr, would undercut the quoted ask at this close.
  - **IBKR:** the $35 ask plays the same role, at 5.37%/yr over 99 days, though that quote fails the gates.
  - "Rarely" is a test across many epochs, so one close sets a reference level, not a pass or fail.
  - Net of BTC crash risk, the COIN quotes leave at most 2.48%/yr for Coinbase itself.
- **Constraint 2, the holding company.** COIN and IBKR puts price the holding company, while client assets sit segregated. The post's severity table L corrects for that, and this note does not set L. Multiply the hazard by the treasury's own L for each asset class.

## Who uses it

A network treasury with assets at Coinbase or Interactive Brokers uses it to decide whether to charge each venue the quoted hazard or the post's synthetic one, and what the synthetic must clear. Anyone building the post's Phase A reference implementation can also use it: it applies the post's formulas, gates and netting to one archived close, with the gate failures spelled out.

## Snapshot (4:00 PM ET, Dec 10, 2026 = 21:00 UTC)

| Input | Value |
|---|---|
| COIN close (Nasdaq daily history) | $100.59 (Dec 9: $107.39) |
| IBKR close (Nasdaq daily history) | $77.33 (Dec 9: $79.73) |
| BTC / ETH index at the close (Deribit) | $47,333.11 / $1,463.82 |
| 13-week bill, Dec 10 (Treasury) | 4.36% coupon-equivalent = 4.432% annual effective; DF(90 d) = 0.989364 |
| Barriers, 30% / 40% / 50% of the close | COIN $30.18 / $40.24 / $50.30; IBKR $23.20 / $30.93 / $38.66; BTC $14,199.93 / $18,933.24 / $23,666.56; ETH $439.15 / $585.53 / $731.91 |
| Expiries either side of 90 days | COIN, IBKR: Feb 19 (71.000 d), Mar 19 (98.958 d). Deribit: 26FEB27 (77.458 d), 26MAR27 (105.458 d) |

## Inputs the close can't show directly

- **Nasdaq quotes are 15 minutes delayed and live only.** So the chains were captured 20 and 40 minutes after the close: 21:20 and 21:40 UTC by the server's Date header.
  - Listed equity options stop trading at 4:00 PM ET, so these are closing quotes.
  - Three checks confirm it:
    - The two reads have identical rows: COIN 1,071, IBKR 512.
    - Put-call parity on the Dec 11 expiry brackets the stock at $100.40-$100.82 (COIN) and $76.89-$78.05 (IBKR). Each bracket holds the Dec 10 close and excludes Dec 9's.
    - Deribit rows are stamped 0.008-2.254 s after the close.
- **The chain header says "AS OF DEC 9".**
  - The first read's header is "LAST TRADE: $100.54 (AS OF DEC 9, 2026)", and the second read's says "DEC 10" at the same price.
  - $100.54 is the quote record's Dec 10 4:00 PM sale. The record's netChange of -6.85 puts the prior close at $107.39, which is Nasdaq's Dec 9 close. So the label is stale and the price is Dec 10's. IBKR shows the same pattern: $77.33, with -2.40 putting the prior close at $79.73.
- **Two Dec 10 closes for COIN.**
  - Nasdaq's daily history (Close/Last) and its summary record's previous close both give $100.59. That is the official close, and the barriers use it.
  - The 4:20 PM quote record shows $100.54. Both prices select the same strikes at every barrier (a script check).
- **Treasury publishes the bill rate after the close.** It is dated Dec 10, the close day.
- **Depth can't be tested.** Neither Nasdaq nor Deribit's book summary gives quote sizes, so the post's depth gate is not applied.

## Inputs

| Input | Source | Retrieved |
|---|---|---|
| COIN and IBKR put chains (bid, ask, last, open interest per strike) | `https://api.nasdaq.com/api/quote/<T>/option-chain?assetclass=stocks&callput=put&money=all&type=all&limit=5000&fromdate=2026-12-10&todate=2028-01-14` | Dec 10, 21:20 and 21:40 UTC, raw in `vcs_quotes_2026-12-10.json` |
| COIN and IBKR quote records (4:00 PM sale, net change, 52-week range) | `https://api.nasdaq.com/api/quote/<T>/info?assetclass=stocks` | same reads |
| BTC and ETH option book summaries | `https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=<C>&kind=option` | Dec 10, 21:00:02-21:00:04 UTC, raw in the same file |
| BTC and ETH index | `https://www.deribit.com/api/v2/public/get_index_price?index_name=<c>_usd` | same |
| Official closes | `https://api.nasdaq.com/api/quote/<T>/historical?assetclass=stocks&fromdate=2026-12-07&todate=2026-12-10&limit=10` | Dec 11, 03:25 UTC, raw in `vcs_close_2026-12-10.json` |
| 13-week bill | `https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_bill_rates&field_tdr_date_value=2026&page&_format=csv`, row 12/10/2026 | fetched by the script; the row is kept verbatim in `vcs_inputs_2026-12-10.json` |
| Method | https://postfiat.org/blog/navcoin-counterparty-risk/, section 5.2, published June 11, 2026 | read Dec 11, 2026 |

The capture script `capture_vcs_quotes.py` (sha256 `9a4c14ccc3333f8a0d397356dfb70eb47822a0329a95d38ef0a26a0d7d6cb0a0`) ran as a scheduled job at the close. The archive's sha256, `c80e72997b327721a049772e5a3ebaac3fbb7dcba358077dec56ba48d31f8180`, was recorded when the file was copied, and the build checks it. Nasdaq's API refuses Python's HTTP client but serves curl with a plain user agent, so Nasdaq reads go through curl.

## The method as the post states it

From section 5.2 of the post:
- Listed equities use the put spread: "U = [P(K₂) − P(K₁)] / (K₂ − K₁) for strikes below the registered barrier, Q ≈ U / DF(T), hazard λ = −ln(1 − Q) / T".
- Zero-recovery tokens use the single put, "Q ≈ P(K) / (K · DF(T))".
- Netting: "λ_idio = max(λ − β · λ_mkt, 0)", with the market hazard "extracted identically from BTC and ETH deep puts".
- The tenor is a "constant 90-day tenor, interpolated from listed expiries".
- The gates are "minimum open interest and depth at the relevant strikes, a maximum bid-ask width, at least one strike at or below the barrier". The post gives no thresholds, no barrier level and no β.

The post credits the spread to Carr and Wu (2011). Their abstract (Review of Financial Studies 24(2), read on IDEAS/RePEc) puts both strikes inside a default corridor [A, B]: "a spread between two co-terminal American put options struck within the corridor". So the formula needs K1 at or above A, the stock's ceiling after default. This note makes no claim about A, and treats each pair's interval as what the quotes bound.

## Method

- **Barriers.** B is 30%, 40% and 50% of each name's close (Deribit index for BTC and ETH). This is labelled: the post registers a barrier per venue but publishes none.
- **Strikes (fixed before any result was computed).**
  - Spread: the two highest listed strikes at or below B, per expiry.
  - Single put: the highest listed strike at or below B.
- **Intervals, not mids.**
  - **Spread upper bound** = (ask at K2 - bid at K1) / (K2 - K1), with a missing bid counted as zero. That is the cost of buying the spread.
  - **Spread lower bound** = (bid at K2 - ask at K1) / (K2 - K1), floored at zero.
  - **Single put:** U lies in [bid/K, ask/K].
  - Deribit prices are in coin, so USD = price x index at the close.
  - The post's mid-quote figure is shown beside each interval wherever every leg is two-sided.
- **Hazard.** Q = U / DF(T) and hazard = -ln(1 - Q) / T. Here DF(T) = 1.04432^(-T/365), and T runs in days from 4:00 PM ET on Dec 10 to the expiry: 4:00 PM ET for equity options, 08:00 UTC for Deribit.
- **90 days.**
  - Cumulative hazard (hazard x T) is linear in T between the two expiries either side of 90 days. For COIN, the weights are 0.3204 on Feb 19 and 0.6796 on Mar 19. Lower bounds interpolate with lower bounds, upper bounds with upper bounds.
  - A 90-day figure exists only when both expiries have the estimator. It counts as gated only when both pass the main gate.
- **Gates.**
  - Open interest is measured as strike notional: contracts x 100 x strike for equities, coins x strike for Deribit. This makes the two venues comparable.
  - Width is (ask - bid) / mid. A strike with no bid fails width.
  - Grid: open interest of any / $0.5M / $2.5M, by width of 25% / 50% / 100%.
  - **Main cell:** the centre of the grid, $0.5M and 50%. Every cell is in `vcs_gate_grid_2026-12-10.csv`, and each row of the bounds table counts how many of the 9 cells it passes.
  - A spread needs both legs to pass.
- **Netting.** β = 1 (labelled). Venue and market legs are paired by barrier fraction, not by strike, so their strikes can sit at different distances from spot. The bounds CSV lists each leg's strike as a share of spot. The interval subtraction uses the printed two-decimal figures:
  - idio low = max(venue low - market high, 0)
  - idio high = max(venue high - market low, 0)

  Netting runs at 90 days, at the same barrier fraction and with the same estimator. Where BTC or ETH has no such figure, the table says "undefined".

## Results

### 90-day hazard, %/yr (cells = gate settings of 9 that both expiries pass)

| Name | Barrier | Estimator | Cells | Low-high | Post mid | Excess over BTC | Excess over ETH |
|---|---|---|---|---|---|---|---|
| COIN | 50% | single put | 2 | 7.18-10.44 | 8.81 | 0.00-2.48 | 0.00-4.12 |
| COIN | 50% | spread 45/50 | 0 | 0.00-75.52 | 26.65 | 0.00-65.24 | undefined: ETH has no pair |
| COIN | 40% | single put | 0 | 1.33-8.58 | n/a | 0.00-5.12 (BTC legs: Feb $2,000, 4% of the index; Mar $15,000, 32%) | undefined: no Feb ETH strike |
| COIN | 40% | spread 35/40 | 0 | 0.00-72.65 | n/a | undefined | undefined |
| COIN | 30% | single put | 0 | 0.00-6.45 | n/a | undefined | undefined |
| COIN | 30% | spread 25/30 | 0 | 0.00-40.35 | n/a | undefined | undefined |
| IBKR | any | either | 0 | no 90-day figure: no Feb 19 strike at or below $38.66 | | | |
| BTC | 50% | single put 20,000 | 9 | 7.96-8.68 | 8.32 | | |
| BTC | 50% | spread | 1 | 10.28-14.28 | 12.27 | | |
| BTC | 40% | single put | 1 | 3.46-4.59 | 4.02 | | |
| ETH | 50% | single put | 6 | 6.32-7.43 | 6.87 | | |

### By expiry, COIN and IBKR (main gate: open interest at least $0.5M, width at most 50%)

| Name | Barrier | Expiry | Strikes | Bid / ask | Open interest | Main gate | Cells | Hazard %/yr |
|---|---|---|---|---|---|---|---|---|
| COIN | 50% | Feb 19 | single 50 | 0.48 / 1.06 | 319 ($1.6M) | fails: width 75% | 2 | 5.00-11.11 |
| COIN | 50% | Mar 19 | single 50 | 1.05 / 1.35 | 488 ($2.4M) | **qualifies** | 6 | 7.92-10.22 |
| COIN | 50% | Feb 19 | spread 45/50 | 45: 0.24 / 0.78 | 45: 60 ($0.27M) | fails: 45 open interest, widths 106% and 75% | 0 | 0.00-92.94 |
| COIN | 50% | Mar 19 | spread 45/50 | 45: 0.50 / 1.22 | 45: 29 ($0.13M) | fails: 45 open interest, width 84% | 1 | 0.00-69.62 |
| COIN | 40% | Mar 19 | single 40 | 0.19 / 0.95 | 570 ($2.3M) | fails: width 133% | 0 | 1.78-8.97 |
| COIN | 40% | Feb 19 | single 40 | -- / 0.57 | 83 ($0.33M) | fails: no bid, open interest | 0 | 0.00-7.44 |
| COIN | 30% | Feb 19, Mar 19 | 25, 30 | no bids | 1 to 123 | fails: no bid, open interest | 0 | single 0.00-9.95 / 0.00-5.26 |
| IBKR | 50% | Mar 19 | single 35 | -- / 0.50 | 25 ($87,500) | fails: no bid, open interest | 0 | 0.00-5.37 |
| IBKR | 30%, 40% | both | none | | | no strike at or below B | | |

Main-cell gate counts are strikes passing out of strikes at or below B.
- **COIN:** 0 of 6 at 30% and 0 of 8 at 40% in both expiries. At 50%, 0 of 10 on Feb 19 and 1 of 10 on Mar 19, the $50 put.
- **IBKR:** 0 of 1 at 50% on Mar 19, and no strike at 30% or 40%.

## Measured, and judgment

**Measured.**
- No 90-day COIN or IBKR put spread passes any of the 9 gate settings at any barrier.
- At the loosest setting (any open interest, width up to 100%), the Feb 19 leg still fails at every barrier: no bid on the $25 and $35 puts, and a 106% width on the $45.
- At 50%, the spread's mid-quote hazard (26.65%/yr) is three times the single put's (8.81%/yr).
- Over all 45 COIN pairs at or below $50.30 on Mar 19, the intervals don't overlap. The 30/50 pair's lower bound (U = 0.03150) sits above the 5/30 pair's upper bound (0.01680), so no single default claim fits every pair. The other five expiry-barrier combinations are consistent.

**Judgment.**
- **The 45/50 spread prices a drawdown, not a default.** Carr and Wu's corridor says the stock never trades between the barrier and the post-default level. COIN's own quote record shows a 52-week range of $90.32-$279.44: a 68% fall from the high with no default. A $45-$50 COIN is a bad quarter, not a failed exchange.
- **For COIN, the barrier has to sit lower than 50%.** At 30% and 40% the quotes are ask-only or very wide. So at this close the listed market can't separate default from drawdown.
- **That is what makes the synthetic the right charge.** The quoted ask still fences it from below.

## What would change the call

- **A Feb 19 $50 put no wider than 50% of mid.** It is 75% today. That would give a gated 90-day single-put figure, though still not the post's spread.
- **Bids on the Feb 19 $40 and $45 puts, with open interest.** A 40% spread could then qualify.
- **An epoch average instead of one snapshot.** The post specifies "a time-weighted average of mid-quotes across the epoch". Intraday quotes are usually tighter than closing quotes, so an epoch read could pass the width gate where this close doesn't.
- **β below 1.** It raises COIN's excess over BTC toward the gross 7.18-10.44%/yr, which is where β = 0 puts it.
- **An IBKR strike at or below $38.66 in Feb with a bid.** That would give IBKR a 90-day figure at 50%.

## Reproduce

See `REPRODUCE.md`. In short: `python build_vcs_hazard_bounds.py build` reads the two archives, fetches the Treasury bill and prints 21 checks. It rewrites the four outputs and `RAW_PROOF.md` byte for byte. Nothing is refetched from Nasdaq or Deribit, which serve live quotes only.
